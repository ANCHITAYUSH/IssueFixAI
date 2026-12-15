
import pytest

from uuid import uuid4

from sqlalchemy import delete

from database.connection import database_session

from database.models import AnalysisJobRecord

from jobs.job_store import JobStore

from jobs.job_models import (
    JobStatus,
    utc_now
)


@pytest.fixture
def stored_job():
    """
    Create a temporary test job and remove
    it after each test.
    """

    store = JobStore()

    # Generate a unique URL so tests do not
    # conflict with existing analysis history.
    marker = uuid4().hex

    url = (
        "https://github.com/"
        f"example/test-{marker}/issues/1"
    )

    job = store.create(

        issue_url=url,

        use_agent=False
    )

    try:

        yield store, job

    finally:

        # Delete only the record created
        # by this specific test.
        with database_session() as session:

            session.execute(

                delete(AnalysisJobRecord)

                .where(

                    AnalysisJobRecord.job_id
                    == job.job_id
                )
            )


def test_create_job(stored_job):
    """
    Verify new jobs are stored in PostgreSQL.
    """

    store, job = stored_job

    retrieved = store.get(job.job_id)

    assert retrieved is not None

    assert retrieved.job_id == job.job_id

    assert retrieved.status == JobStatus.QUEUED

    assert retrieved.progress == 0


def test_persistent_storage(stored_job):
    """
    Verify a different JobStore instance
    can retrieve the same persisted job.
    """

    _, job = stored_job

    # Create an independent store instance.
    new_store = JobStore()

    retrieved = new_store.get(
        job.job_id
    )

    assert retrieved is not None

    assert retrieved.job_id == job.job_id


def test_update_progress(stored_job):
    """
    Verify running job updates are persisted.
    """

    store, job = stored_job

    store.update(

        job.job_id,

        status=JobStatus.RUNNING,

        progress=35,

        stage="indexing",

        started_at=utc_now()
    )

    retrieved = store.get(
        job.job_id
    )

    assert retrieved.progress == 35

    assert retrieved.stage == "indexing"

    assert retrieved.status == JobStatus.RUNNING


def test_store_result(stored_job):
    """
    Verify JSONB analysis results are persisted.
    """

    store, job = stored_job

    # Transition the job into running state.
    store.update(

        job.job_id,

        status=JobStatus.RUNNING,

        progress=85
    )

    # Create a synthetic AI result.
    result = {

        "fix": {
            "root_cause": "Test root cause"
        },

        "metrics": {
            "total_tokens": 100
        }
    }

    # Persist the completed result.
    store.update(

        job.job_id,

        status=JobStatus.COMPLETED,

        progress=100,

        stage="completed",

        result=result,

        completed_at=utc_now()
    )

    retrieved = store.get(
        job.job_id
    )

    assert retrieved.result == result

    assert retrieved.status == JobStatus.COMPLETED


def test_store_error(stored_job):
    """
    Verify structured job errors are persisted.
    """

    store, job = stored_job

    store.update(

        job.job_id,

        status=JobStatus.FAILED,

        stage="failed",

        error="AI unavailable",

        error_details={
            "code": "LLM_UNAVAILABLE",
            "retryable": True
        },

        completed_at=utc_now()
    )

    retrieved = store.get(
        job.job_id
    )

    assert retrieved.status == JobStatus.FAILED

    assert (
        retrieved.error_details["code"]
        == "LLM_UNAVAILABLE"
    )


def test_history_search(stored_job):
    """
    Verify history search retrieves matching jobs.
    """

    store, job = stored_job

    history = store.get_history(

        page=1,

        page_size=10,

        search=job.job_id
    )

    assert history["total"] == 1

    assert (
        history["items"][0].job_id
        == job.job_id
    )


def test_history_status_filter(stored_job):
    """
    Verify filtering by job status.
    """

    store, job = stored_job

    history = store.get_history(

        status=JobStatus.QUEUED,

        search=job.job_id
    )

    assert history["total"] == 1

    assert (
        history["items"][0].status
        == JobStatus.QUEUED
    )

    # Verify an unrelated status does not match.
    history = store.get_history(

        status=JobStatus.COMPLETED,

        search=job.job_id
    )

    assert history["total"] == 0


def test_invalid_progress_transition(stored_job):
    """
    Verify progress cannot move backward.
    """

    store, job = stored_job

    store.update(

        job.job_id,

        status=JobStatus.RUNNING,

        progress=50
    )

    with pytest.raises(ValueError):

        store.update(

            job.job_id,

            progress=20
        )


def test_terminal_job_protection(stored_job):
    """
    Verify completed or failed jobs cannot
    be modified by later progress updates.
    """

    store, job = stored_job

    store.update(

        job.job_id,

        status=JobStatus.FAILED,

        stage="failed",

        error="Test failure"
    )

    with pytest.raises(ValueError):

        store.update(

            job.job_id,

            progress=90
        )
