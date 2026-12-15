
from sqlalchemy import (
    select,
    update,
    func,
    or_
)

from sqlalchemy.orm import defer

from database.connection import database_session

from database.models import AnalysisJobRecord

from jobs.job_models import (
    AnalysisJob,
    JobStatus,
    utc_now
)

from exceptions.app_exception import AppException


# Job states that cannot be modified.
TERMINAL = (
    JobStatus.COMPLETED,
    JobStatus.FAILED
)


class JobStore:
    """
    PostgreSQL-backed analysis job storage.

    Preserve the Day 7 JobStore interface
    so JobManager continues to work.
    """

    @staticmethod
    def to_job(record, include_result=True):
        """
        Convert a SQLAlchemy ORM record
        into a Pydantic AnalysisJob.
        """

        return AnalysisJob(

            job_id=record.job_id,

            issue_url=record.issue_url,

            use_agent=record.use_agent,

            status=record.status,

            progress=record.progress,

            stage=record.stage,

            message=record.message,

            created_at=record.created_at,

            updated_at=record.updated_at,

            started_at=record.started_at,

            completed_at=record.completed_at,

            # Avoid loading large AI results
            # when only history is required.
            result=(
                record.result
                if include_result
                else None
            ),

            error=record.error,

            error_details=record.error_details
        )

    # ======================================
    # CREATE JOB
    # ======================================

    def create(
        self,
        issue_url,
        use_agent=True
    ):
        """
        Create and persist a new analysis job.
        """

        # Generate a validated Pydantic job.
        job = AnalysisJob(

            issue_url=issue_url,

            use_agent=use_agent
        )

        # Convert the job into an ORM record.
        record = AnalysisJobRecord(
            **job.model_dump()
        )

        # Store the record in PostgreSQL.
        with database_session() as session:

            session.add(record)

            # Send the INSERT operation
            # to PostgreSQL before committing.
            session.flush()

        # Return the original job object.
        return job

    # ======================================
    # RETRIEVE JOB
    # ======================================

    def get(self, job_id):
        """
        Retrieve a job including its full result.
        """

        with database_session() as session:

            # Query by primary key.
            record = session.get(

                AnalysisJobRecord,

                job_id
            )

            # Handle unknown job IDs.
            if record is None:

                return None

            # Convert ORM data before closing
            # the database session.
            return self.to_job(record)

    # ======================================
    # UPDATE JOB
    # ======================================

    def update(
        self,
        job_id,
        **changes
    ):
        """
        Update an existing job safely using
        a database transaction and row lock.
        """

        with database_session() as session:

            # Lock this specific job row until
            # the transaction finishes.
            statement = (

                select(AnalysisJobRecord)

                .where(
                    AnalysisJobRecord.job_id
                    == job_id
                )

                .with_for_update()
            )

            record = session.scalars(
                statement
            ).one_or_none()

            if record is None:

                raise AppException(
                    404,
                    "JOB_NOT_FOUND",
                    "Job not found",
                    "The requested job does not exist."
                )

            # Prevent changes to terminal jobs.
            if JobStatus(record.status) in TERMINAL:

                raise ValueError(
                    "Job already finished"
                )

            # Restrict which job fields
            # can be modified.
            allowed_fields = {

                "status",
                "progress",
                "stage",
                "message",
                "started_at",
                "completed_at",
                "result",
                "error",
                "error_details"
            }

            # Reject unexpected modifications.
            unknown = (
                set(changes) - allowed_fields
            )

            if unknown:

                raise ValueError(
                    "Unsupported job update fields"
                )

            # Validate the complete updated job.
            current = self.to_job(record)

            updated = AnalysisJob.model_validate({

                **current.model_dump(),

                **changes,

                "updated_at": utc_now()
            })

            # Restrict lifecycle transitions.
            allowed_transitions = {

                JobStatus.QUEUED: {
                    JobStatus.QUEUED,
                    JobStatus.RUNNING,
                    JobStatus.FAILED
                },

                JobStatus.RUNNING: {
                    JobStatus.RUNNING,
                    JobStatus.COMPLETED,
                    JobStatus.FAILED
                }
            }

            if updated.status not in (
                allowed_transitions[current.status]
            ):

                raise ValueError(
                    "Invalid job status transition"
                )

            # Prevent progress from moving backward.
            if updated.progress < current.progress:

                raise ValueError(
                    "Job progress cannot decrease"
                )

            # A completed job must have a result.
            if updated.status == JobStatus.COMPLETED:

                if (
                    updated.result is None
                    or updated.progress != 100
                ):

                    raise ValueError(
                        "Completed job requires "
                        "a result and 100% progress"
                    )

            # Apply validated changes.
            for field in changes:

                value = getattr(
                    updated,
                    field
                )

                # Store enum values as strings.
                if isinstance(value, JobStatus):

                    value = value.value

                setattr(
                    record,
                    field,
                    value
                )

            # Update the modification timestamp.
            record.updated_at = updated.updated_at

            # Send the UPDATE to PostgreSQL.
            session.flush()

            return updated

    # ======================================
    # LIST RECENT JOBS
    # ======================================

    def list_jobs(self):
        """
        Preserve compatibility with the
        existing Day 7 history endpoint.

        Return the 100 most recent jobs.
        """

        with database_session() as session:

            statement = (

                select(AnalysisJobRecord)

                # Do not retrieve the large result.
                .options(
                    defer(AnalysisJobRecord.result)
                )

                .order_by(
                    AnalysisJobRecord.created_at.desc(),
                    AnalysisJobRecord.job_id.desc()
                )

                .limit(100)
            )

            records = session.scalars(
                statement
            ).all()

            return [

                self.to_job(
                    record,
                    include_result=False
                )

                for record in records
            ]

    # ======================================
    # PAGINATED HISTORY
    # ======================================

    def get_history(
        self,
        page=1,
        page_size=20,
        status=None,
        search=None
    ):
        """
        Retrieve paginated and filtered
        analysis history.
        """

        # Validate pagination values.
        if page < 1 or not 1 <= page_size <= 100:

            raise ValueError(
                "Invalid pagination parameters"
            )

        # Calculate how many rows to skip.
        offset = (page - 1) * page_size

        filters = []

        # Filter by job status when provided.
        if status is not None:

            filters.append(

                AnalysisJobRecord.status
                == JobStatus(status).value
            )

        # Search issue URLs and job IDs.
        if search and search.strip():

            query = search.strip()

            filters.append(

                or_(

                    AnalysisJobRecord.issue_url
                    .icontains(
                        query,
                        autoescape=True
                    ),

                    AnalysisJobRecord.job_id
                    .icontains(
                        query,
                        autoescape=True
                    )
                )
            )

        with database_session() as session:

            # Count matching jobs.
            count_statement = (

                select(func.count())

                .select_from(AnalysisJobRecord)

                .where(*filters)
            )

            total = session.scalar(
                count_statement
            ) or 0

            # Retrieve the requested page.
            statement = (

                select(AnalysisJobRecord)

                .options(
                    defer(AnalysisJobRecord.result)
                )

                .where(*filters)

                .order_by(
                    AnalysisJobRecord.created_at.desc(),
                    AnalysisJobRecord.job_id.desc()
                )

                .offset(offset)

                .limit(page_size)
            )

            records = session.scalars(
                statement
            ).all()

            items = [

                self.to_job(
                    record,
                    include_result=False
                )

                for record in records
            ]

            return {

                "items": items,

                "total": total,

                "page": page,

                "page_size": page_size,

                "total_pages": (
                    total + page_size - 1
                ) // page_size
            }

    # ======================================
    # RECOVER INTERRUPTED JOBS
    # ======================================

    def recover_interrupted_jobs(self):
        """
        Mark jobs left unfinished by a previous
        server process as failed.

        This implementation assumes that only
        one application process owns the queue.
        """

        now = utc_now()

        error_details = {

            "code": "JOB_INTERRUPTED",

            "title": "Analysis interrupted",

            "message": (
                "The server stopped before "
                "the analysis completed."
            ),

            "suggestion": (
                "Submit the analysis again."
            ),

            "retryable": True,

            "retry_after": None
        }

        with database_session() as session:

            # Find queued and running jobs
            # left behind by the previous process.
            statement = (

                update(AnalysisJobRecord)

                .where(

                    AnalysisJobRecord.status.in_(
                        ["queued", "running"]
                    )
                )

                .values(

                    status="failed",

                    stage="failed",

                    message="Analysis interrupted",

                    error=error_details["message"],

                    error_details=error_details,

                    updated_at=now,

                    completed_at=now
                )
            )

            # Persist the recovery operation.
            result = session.execute(
                statement
            )

            return result.rowcount
