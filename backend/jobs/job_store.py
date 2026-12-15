
from threading import Lock

from config import MAX_STORED_JOBS

from jobs.job_models import (
    AnalysisJob,
    JobStatus,
    utc_now
)


# Jobs that have finished processing.
TERMINAL = (
    JobStatus.COMPLETED,
    JobStatus.FAILED
)


class JobStore:
    """
    Thread-safe in-memory storage for analysis jobs.
    """

    def __init__(self):

        # Store jobs using their unique IDs.
        self._jobs = {}

        # Protect shared data from concurrent access.
        self._lock = Lock()

    def create(
        self,
        issue_url,
        use_agent=True
    ):
        """
        Create and store a new analysis job.
        """

        with self._lock:

            # Prevent unlimited memory growth.
            if len(self._jobs) >= MAX_STORED_JOBS:

                # Identify completed and failed jobs.
                finished = [
                    job
                    for job in self._jobs.values()
                    if job.status in TERMINAL
                ]

                # Never delete an active job.
                if not finished:

                    raise RuntimeError(
                        "Job storage full"
                    )

                # Find the oldest finished job.
                oldest = min(
                    finished,
                    key=lambda job: job.created_at
                )

                # Remove it to free storage capacity.
                del self._jobs[oldest.job_id]

            # Create a new validated job object.
            job = AnalysisJob(
                issue_url=issue_url,
                use_agent=use_agent
            )

            # Save the job.
            self._jobs[job.job_id] = job

            # Return a copy so callers cannot directly
            # modify our internal job state.
            return job.model_copy(deep=True)

    def get(self, job_id):
        """
        Retrieve a job by its unique identifier.
        """

        with self._lock:

            job = self._jobs.get(job_id)

            if job is None:

                return None

            return job.model_copy(deep=True)

    def list_jobs(self):
        """
        Return all retained jobs, newest first.
        """

        with self._lock:

            # Sort jobs by creation time.
            ordered_jobs = sorted(
                self._jobs.values(),
                key=lambda job: job.created_at,
                reverse=True
            )

            # Return independent copies.
            return [
                job.model_copy(deep=True)
                for job in ordered_jobs
            ]

    def update(
        self,
        job_id,
        **changes
    ):
        """
        Update selected fields of an existing job.
        """

        with self._lock:

            job = self._jobs[job_id]

            # Prevent modifications after completion.
            if job.status in TERMINAL:

                raise ValueError(
                    "Job already finished"
                )

            # Merge the existing state with changes.
            updated_data = {
                **job.model_dump(),
                **changes,
                "updated_at": utc_now()
            }

            # Validate the complete updated state.
            updated_job = AnalysisJob.model_validate(
                updated_data
            )

            # Publish the new job state atomically.
            self._jobs[job_id] = updated_job

            return updated_job.model_copy(
                deep=True
            )
