
from enum import Enum

from datetime import datetime, timezone

from typing import Any

from uuid import uuid4

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    """
    Define all supported job states.
    """

    QUEUED = "queued"

    RUNNING = "running"

    COMPLETED = "completed"

    FAILED = "failed"


def utc_now():
    """
    Return the current timezone-aware UTC time.
    """

    return datetime.now(timezone.utc)


class AnalysisJob(BaseModel):
    """
    Internal representation of an analysis job.
    """

    # Generate a unique identifier for each job.
    job_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    # GitHub issue submitted by the user.
    issue_url: str

    # Enable or disable agentic investigation.
    use_agent: bool = True

    # Initial job status.
    status: JobStatus = JobStatus.QUEUED

    # Restrict progress to values between 0 and 100.
    progress: int = Field(
        default=0,
        ge=0,
        le=100
    )

    # Current processing stage.
    stage: str = "queued"

    # Human-readable progress message.
    message: str = "Waiting for analysis"

    # Job creation timestamp.
    created_at: datetime = Field(
        default_factory=utc_now
    )

    # Most recent job update timestamp.
    updated_at: datetime = Field(
        default_factory=utc_now
    )

    # Time when processing began.
    started_at: datetime | None = None

    # Time when the job completed or failed.
    completed_at: datetime | None = None

    # Store the complete AI analysis result.
    result: dict[str, Any] | None = None

    # Human-readable error message.
    error: str | None = None

    # Structured error information.
    error_details: dict[str, Any] | None = None
