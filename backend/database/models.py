
from datetime import datetime

from typing import Any

from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    DateTime,
    CheckConstraint,
    Index
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from database.connection import Base

from jobs.job_models import utc_now


class AnalysisJobRecord(Base):
    """
    SQLAlchemy ORM representation of a
    persistent analysis job.
    """

    # PostgreSQL table name.
    __tablename__ = "analysis_jobs"

    # ======================================
    # JOB IDENTIFICATION
    # ======================================

    # Unique primary key.
    job_id: Mapped[str] = mapped_column(

        String(36),

        primary_key=True
    )

    # Original GitHub issue URL.
    issue_url: Mapped[str] = mapped_column(

        Text,

        nullable=False
    )

    # Whether agentic investigation is enabled.
    use_agent: Mapped[bool] = mapped_column(

        Boolean,

        nullable=False,

        default=True
    )

    # ======================================
    # JOB EXECUTION STATE
    # ======================================

    # Current job status.
    status: Mapped[str] = mapped_column(

        String(20),

        nullable=False,

        default="queued",

        index=True
    )

    # Current completion milestone.
    progress: Mapped[int] = mapped_column(

        Integer,

        nullable=False,

        default=0
    )

    # Current processing stage.
    stage: Mapped[str] = mapped_column(

        String(50),

        nullable=False,

        default="queued"
    )

    # Human-readable progress message.
    message: Mapped[str] = mapped_column(

        Text,

        nullable=False,

        default="Waiting for analysis"
    )

    # ======================================
    # TIMESTAMPS
    # ======================================

    # Time when the job was created.
    created_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        nullable=False,

        default=utc_now,

        index=True
    )

    # Time when the job was last modified.
    updated_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        nullable=False,

        default=utc_now,

        onupdate=utc_now
    )

    # Time when execution began.
    started_at: Mapped[datetime | None] = (
        mapped_column(
            DateTime(timezone=True),
            nullable=True
        )
    )

    # Time when execution finished.
    completed_at: Mapped[datetime | None] = (
        mapped_column(
            DateTime(timezone=True),
            nullable=True
        )
    )

    # ======================================
    # AI ANALYSIS RESULT
    # ======================================

    # Store structured AI-generated data.
    result: Mapped[dict[str, Any] | None] = (
        mapped_column(
            JSONB(none_as_null=True),
            nullable=True
        )
    )

    # ======================================
    # ERROR INFORMATION
    # ======================================

    # Human-readable failure message.
    error: Mapped[str | None] = mapped_column(

        Text,

        nullable=True
    )

    # Machine-readable error information.
    error_details: Mapped[
        dict[str, Any] | None
    ] = mapped_column(

        JSONB(none_as_null=True),

        nullable=True
    )

    # ======================================
    # DATABASE CONSTRAINTS
    # ======================================

    __table_args__ = (

        # Reject invalid progress values.
        CheckConstraint(

            "progress >= 0 AND progress <= 100",

            name="ck_analysis_progress"
        ),

        # Restrict job status values.
        CheckConstraint(

            "status IN "
            "('queued', 'running', "
            "'completed', 'failed')",

            name="ck_analysis_status"
        ),

        # Optimize history filtering by
        # status and creation time.
        Index(

            "ix_analysis_status_created",

            "status",

            "created_at"
        )
    )
