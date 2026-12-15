
from datetime import datetime

from typing import Any

from pydantic import BaseModel, ConfigDict

from jobs.job_models import JobStatus


class JobResponse(BaseModel):
    """
    Lightweight public job status response.

    Exclude large AI-generated results.
    """

    model_config = ConfigDict(
        from_attributes=True
    )

    # Job identification.
    job_id: str

    issue_url: str

    use_agent: bool

    # Current execution state.
    status: JobStatus

    progress: int

    stage: str

    message: str

    # Execution timestamps.
    created_at: datetime

    updated_at: datetime

    started_at: datetime | None = None

    completed_at: datetime | None = None

    # Failure information.
    error: str | None = None

    error_details: dict[str, Any] | None = None

    @classmethod
    def from_job(cls, job):
        """
        Convert an internal AnalysisJob
        into a lightweight public response.
        """

        return cls.model_validate(job)


class HistoryResponse(BaseModel):
    """
    Paginated analysis history response.
    """

    # Jobs on the requested page.
    items: list[JobResponse]

    # Total matching records.
    total: int

    # Current page number.
    page: int

    # Number of records per page.
    page_size: int

    # Total number of available pages.
    total_pages: int
