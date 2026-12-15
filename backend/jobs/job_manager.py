
import logging

from concurrent.futures import ThreadPoolExecutor

from threading import BoundedSemaphore

from config import (
    MAX_JOB_WORKERS,
    MAX_QUEUED_JOBS
)

from jobs.job_models import (
    JobStatus,
    utc_now
)

from jobs.job_store import JobStore

from services.issue_service import IssueService

from services.execution_control import analysis_slot

from exceptions.error_mapper import map_exception


logger = logging.getLogger(__name__)


class JobCapacityError(Exception):
    """
    Raised when all background job slots
    are occupied.
    """

    pass


class JobManager:
    """
    Manage background analysis execution.
    """

    def __init__(
        self,
        store=None,
        service=None
    ):

        # Allow dependency injection for testing.
        self.store = (
            store
            if store is not None
            else JobStore()
        )

        self.service = (
            service
            if service is not None
            else IssueService()
        )

        # Create a fixed-size background thread pool.
        self.executor = ThreadPoolExecutor(

            max_workers=MAX_JOB_WORKERS,

            thread_name_prefix="issuefix"
        )

        # Bound the total number of running
        # and waiting background jobs.
        self.capacity = BoundedSemaphore(

            MAX_JOB_WORKERS
            + MAX_QUEUED_JOBS
        )

    def submit(
        self,
        issue_url,
        use_agent=True
    ):
        """
        Create and schedule a background job.
        """

        # Attempt to reserve queue capacity.
        # Do not block the HTTP request.
        acquired = self.capacity.acquire(
            blocking=False
        )

        # Reject the request if capacity is exhausted.
        if not acquired:

            raise JobCapacityError(
                "Analysis queue is full"
            )

        job = None

        try:

            # Create the job in the shared store.
            job = self.store.create(
                issue_url=issue_url,
                use_agent=use_agent
            )

            # Schedule background execution.
            self.executor.submit(
                self._execute_job,
                job.job_id
            )

            # Return immediately to the client.
            return job

        except Exception as error:

            # Release capacity if scheduling failed.
            self.capacity.release()

            # Mark the job as failed if it was created.
            if job is not None:

                mapped = map_exception(error)

                self.store.update(
                    job.job_id,

                    status=JobStatus.FAILED,

                    stage="failed",

                    message="Scheduling failed",

                    error=mapped.message,

                    error_details=mapped.details,

                    completed_at=utc_now()
                )

            raise

    def _execute_job(self, job_id):
        """
        Execute an analysis inside a worker thread.
        """

        try:

            # Retrieve the submitted job.
            job = self.store.get(job_id)

            # Acquire the shared analysis slot.
            # This also coordinates with the
            # synchronous analysis endpoint.
            with analysis_slot:

                # Mark the job as running.
                self.store.update(
                    job_id,

                    status=JobStatus.RUNNING,

                    stage="starting",

                    progress=1,

                    message="Starting analysis",

                    started_at=utc_now()
                )

                def progress_callback(
                    stage,
                    progress,
                    message
                ):
                    """
                    Receive progress updates from
                    the AI analysis service.
                    """

                    self.store.update(
                        job_id,

                        stage=stage,

                        progress=progress,

                        message=message
                    )

                # Execute the complete AI pipeline.
                result = self.service.analyze_issue(

                    issue_url=job.issue_url,

                    use_agent=job.use_agent,

                    progress_callback=progress_callback
                )

                # Save the completed analysis.
                self.store.update(
                    job_id,

                    status=JobStatus.COMPLETED,

                    stage="completed",

                    progress=100,

                    message="Analysis completed",

                    result=result,

                    completed_at=utc_now()
                )

        except Exception as error:

            # Convert technical exceptions into
            # structured application errors.
            mapped = map_exception(error)

            # Log a concise failure message.
            logger.warning(
                "Job %s failed: %s",
                job_id,
                mapped.code
            )

            # Store the error for REST and SSE clients.
            self.store.update(
                job_id,

                status=JobStatus.FAILED,

                stage="failed",

                message=mapped.title,

                error=mapped.message,

                error_details=mapped.details,

                completed_at=utc_now()
            )

        finally:

            # Always release queue capacity,
            # regardless of success or failure.
            self.capacity.release()

    def get_job(self, job_id):
        """
        Retrieve an existing job.
        """

        return self.store.get(job_id)

    def list_jobs(self):
        """
        Return all retained jobs.
        """

        return self.store.list_jobs()

    def shutdown(self):
        """
        Shut down the executor gracefully.
        """

        # Wait for accepted jobs to finish.
        self.executor.shutdown(
            wait=True,
            cancel_futures=False
        )
