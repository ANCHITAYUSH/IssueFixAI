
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

            # Release the reserved queue capacity.
            self.capacity.release()

            # Record scheduling failure if the
            # database job was successfully created.
            if job is not None:

                mapped = map_exception(error)

                try:

                    self.store.update(

                        job.job_id,

                        status=JobStatus.FAILED,

                        stage="failed",

                        message="Scheduling failed",

                        error=mapped.message,

                        error_details=mapped.details,

                        completed_at=utc_now()
                    )

                except Exception as storage_error:

                    # Preserve the original scheduling error
                    # if failure persistence also fails.
                    logger.error(

                        "Could not persist scheduling failure: %s",

                        type(storage_error).__name__
                    )

            # Propagate the original exception.
            raise


    def _execute_job(self, job_id):
        """
        Execute a persistent analysis job
        inside a background worker thread.
        """

        try:

            # Retrieve the job from PostgreSQL.
            job = self.store.get(job_id)

            # Ensure the job still exists.
            if job is None:

                logger.warning(
                    "Job no longer exists: %s",
                    job_id
                )

                return

            # Acquire the shared execution slot.
            with analysis_slot:

                # Persist the running state.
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
                    Persist each AI processing milestone.
                    """

                    self.store.update(

                        job_id,

                        stage=stage,

                        progress=progress,

                        message=message
                    )

                # Execute the existing AI pipeline.
                result = self.service.analyze_issue(

                    issue_url=job.issue_url,

                    use_agent=job.use_agent,

                    progress_callback=progress_callback
                )

                # Persist the completed result.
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

            # Convert the original failure into
            # a standardized application error.
            mapped = map_exception(error)

            logger.warning(

                "Job %s failed: %s",

                job_id,

                mapped.code
            )

            try:

                # Attempt to persist the failure.
                self.store.update(

                    job_id,

                    status=JobStatus.FAILED,

                    stage="failed",

                    message=mapped.title,

                    error=mapped.message,

                    error_details=mapped.details,

                    completed_at=utc_now()
                )

            except Exception as storage_error:

                # The database itself may be unavailable.
                # Log this without hiding the original failure.
                logger.error(

                    "Could not persist failure for job %s: %s",

                    job_id,

                    type(storage_error).__name__
                )

        finally:

            # Always release the reserved queue slot.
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
