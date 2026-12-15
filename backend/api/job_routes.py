
import asyncio
import time

from fastapi import APIRouter, Request

from fastapi.responses import (
    Response,
    StreamingResponse
)

from api.schemas import (
    AnalyzeIssueRequest,
    AnalyzeIssueResponse
)

from api.job_schemas import JobResponse

from jobs.job_manager import JobCapacityError

from jobs.job_models import JobStatus

from github_client import GitHubClient

from exceptions.app_exception import AppException

from config import (
    SSE_POLL_INTERVAL,
    SSE_HEARTBEAT_SECONDS
)


# Create the background jobs router.
router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["Analysis Jobs"]
)


def require_job(
    request,
    job_id
):
    """
    Retrieve a job or raise a structured 404.
    """

    # Access the application-level job manager.
    manager = request.app.state.job_manager

    job = manager.get_job(job_id)

    # Reject unknown or expired job IDs.
    if job is None:

        raise AppException(
            404,
            "JOB_NOT_FOUND",
            "Job not found",
            "The job does not exist or has expired."
        )

    return job


# ==============================================
# ENDPOINT 1: SUBMIT BACKGROUND JOB
# ==============================================

@router.post(
    "",
    status_code=202,
    response_model=JobResponse
)
def submit_job(
    payload: AnalyzeIssueRequest,
    request: Request
):
    """
    Accept an analysis request and immediately
    return its job identifier.
    """

    # Validate the GitHub issue URL.
    try:

        GitHubClient().parse_issue_url(
            payload.issue_url
        )

    except ValueError as error:

        raise AppException(
            400,
            "INVALID_ISSUE_URL",
            "Invalid GitHub URL",
            "Enter a public GitHub issue URL."
        ) from error

    try:

        # Submit the background job.
        job = request.app.state.job_manager.submit(

            payload.issue_url,

            payload.use_agent
        )

        return JobResponse.from_job(job)

    except JobCapacityError as error:

        # Reject requests when the queue is full.
        raise AppException(
            429,
            "QUEUE_FULL",
            "Analysis queue full",
            "All job slots are occupied.",
            "Try again later.",
            True,
            5
        ) from error

    except RuntimeError as error:

        # Handle executor scheduling failures.
        raise AppException(
            503,
            "SCHEDULING_UNAVAILABLE",
            "Scheduling unavailable",
            "Unable to schedule analysis.",
            "Try again later.",
            True,
            5
        ) from error


# ==============================================
# ENDPOINT 2: LIST ALL JOBS
# ==============================================

@router.get(
    "",
    response_model=list[JobResponse]
)
def list_jobs(request: Request):
    """
    Retrieve retained analysis history.
    """

    jobs = (
        request.app.state.job_manager.list_jobs()
    )

    # Exclude full analysis results.
    return [
        JobResponse.from_job(job)
        for job in jobs
    ]


# ==============================================
# ENDPOINT 3: GET JOB STATUS
# ==============================================

@router.get(
    "/{job_id}",
    response_model=JobResponse
)
def get_job(
    job_id: str,
    request: Request
):
    """
    Retrieve the current state of an analysis job.
    """

    job = require_job(
        request,
        job_id
    )

    return JobResponse.from_job(job)


def require_result(job):
    """
    Return the completed analysis result.

    Raise meaningful errors for failed or
    incomplete jobs.
    """

    # Handle failed analysis.
    if job.status == JobStatus.FAILED:

        details = job.error_details or {}

        raise AppException(

            status_code=409,

            code=details.get(
                "code",
                "JOB_FAILED"
            ),

            title=details.get(
                "title",
                "Analysis failed"
            ),

            message=(
                job.error
                or "Analysis failed."
            ),

            suggestion=details.get(
                "suggestion",
                ""
            ),

            retryable=details.get(
                "retryable",
                False
            ),

            retry_after=details.get(
                "retry_after"
            )
        )

    # Reject requests for incomplete results.
    if job.status != JobStatus.COMPLETED:

        raise AppException(
            409,
            "JOB_NOT_READY",
            "Analysis not finished",
            "Wait for the job to complete."
        )

    return job.result


# ==============================================
# ENDPOINT 4: GET COMPLETED RESULT
# ==============================================

@router.get(
    "/{job_id}/result",
    response_model=AnalyzeIssueResponse
)
def get_result(
    job_id: str,
    request: Request
):
    """
    Retrieve the complete analysis result.
    """

    job = require_job(
        request,
        job_id
    )

    return require_result(job)


# ==============================================
# ENDPOINT 5: DOWNLOAD PATCH
# ==============================================

@router.get("/{job_id}/patch")
def download_patch(
    job_id: str,
    request: Request
):
    """
    Download the generated Git patch.
    """

    job = require_job(
        request,
        job_id
    )

    result = require_result(job)

    # Retrieve the generated patch.
    patch = result.get(
        "patch",
        ""
    )

    # A completed analysis may legitimately
    # contain no proposed code changes.
    if not patch:

        raise AppException(
            404,
            "PATCH_NOT_FOUND",
            "No patch",
            "No patch was generated."
        )

    # Return the patch as a downloadable file.
    return Response(

        content=patch,

        media_type="text/plain",

        headers={
            "Content-Disposition": (
                f'attachment; '
                f'filename="issuefix-{job_id}.patch"'
            )
        }
    )


# ==============================================
# ENDPOINT 6: SERVER-SENT EVENTS
# ==============================================

@router.get("/{job_id}/events")
async def events(
    job_id: str,
    request: Request
):
    """
    Stream real-time job status updates.
    """

    manager = request.app.state.job_manager

    # Validate the job before starting the stream.
    # Run blocking store operations off the event loop.
    await asyncio.to_thread(
        require_job,
        request,
        job_id
    )

    async def stream():
        """
        Asynchronous generator that emits SSE events.
        """

        previous = None

        heartbeat = time.monotonic()

        # Continue until the client disconnects.
        while not await request.is_disconnected():

            # Retrieve the current job state.
            job = await asyncio.to_thread(
                manager.get_job,
                job_id
            )

            # Handle jobs removed from retention.
            if job is None:

                yield (
                    'event: job_error\n'
                    'data: {"code":"JOB_NOT_FOUND"}\n\n'
                )

                return

            # Convert the job into lightweight JSON.
            payload = (
                JobResponse.from_job(job)
                .model_dump_json()
            )

            # Send only when the job state changes.
            if payload != previous:

                yield (
                    f"event: progress\n"
                    f"data: {payload}\n\n"
                )

                previous = payload

                heartbeat = time.monotonic()

            # Stop streaming when processing finishes.
            if job.status in (
                JobStatus.COMPLETED,
                JobStatus.FAILED
            ):

                yield (
                    f"event: finished\n"
                    f"data: {payload}\n\n"
                )

                return

            # Send periodic heartbeats to keep
            # idle connections alive.
            if (
                time.monotonic() - heartbeat
                >= SSE_HEARTBEAT_SECONDS
            ):

                yield ": heartbeat\n\n"

                heartbeat = time.monotonic()

            # Wait without blocking the event loop.
            await asyncio.sleep(
                SSE_POLL_INTERVAL
            )

    # Return an SSE-compatible streaming response.
    return StreamingResponse(

        stream(),

        media_type="text/event-stream",

        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
