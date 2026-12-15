
import logging

from fastapi import APIRouter

from api.schemas import (
    AnalyzeIssueRequest,
    AnalyzeIssueResponse
)

from services.issue_service import IssueService

from services.execution_control import analysis_slot

from exceptions.app_exception import AppException

from exceptions.error_mapper import map_exception

from github_client import GitHubClient


logger = logging.getLogger(__name__)


# Create the issue analysis router.
router = APIRouter(
    prefix="/api/v1/issues",
    tags=["Issue Analysis"]
)


# Initialize the analysis service.
issue_service = IssueService()


@router.post(
    "/analyze",
    response_model=AnalyzeIssueResponse
)
def analyze_issue(
    request: AnalyzeIssueRequest
):
    """
    Execute an analysis synchronously.

    The client waits until processing finishes.
    """

    # Validate the URL before reserving capacity.
    try:

        GitHubClient().parse_issue_url(
            request.issue_url
        )

    except ValueError as error:

        raise AppException(
            400,
            "INVALID_ISSUE_URL",
            "Invalid GitHub URL",
            "Enter a public GitHub issue URL."
        ) from error

    # Attempt to acquire an execution slot.
    acquired = analysis_slot.acquire(
        blocking=False
    )

    # Reject concurrent analysis when busy.
    if not acquired:

        raise AppException(
            429,
            "ANALYSIS_BUSY",
            "Analysis busy",
            "Another analysis is running.",
            "Try again later.",
            True,
            5
        )

    try:

        # Execute the AI pipeline.
        return issue_service.analyze_issue(

            issue_url=request.issue_url,

            use_agent=request.use_agent
        )

    except Exception as error:

        # Translate technical exceptions.
        mapped = map_exception(error)

        logger.warning(
            "Analysis failed: %s",
            mapped.code
        )

        # Avoid raising an exception from itself.
        if mapped is error:

            raise

        # Allow the global exception handler
        # to construct the HTTP response.
        raise mapped from error

    finally:

        # Always release execution capacity.
        analysis_slot.release()
