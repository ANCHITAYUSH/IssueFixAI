
import logging

from threading import BoundedSemaphore

from fastapi import APIRouter, HTTPException

from api.schemas import (
    AnalyzeIssueRequest,
    AnalyzeIssueResponse
)

from github_client import GitHubClient
from services.issue_service import IssueService


# Create a logger for server-side errors.
logger = logging.getLogger(__name__)

# Group all issue-related API endpoints.
router = APIRouter(
    prefix="/api/v1/issues",
    tags=["Issue Analysis"]
)

# Create the reusable AI service.
issue_service = IssueService()

# Allow only one analysis at a time per server
# process to limit local memory and API usage.
analysis_slot = BoundedSemaphore(1)


@router.post(
    "/analyze",
    response_model=AnalyzeIssueResponse
)
def analyze_issue(request: AnalyzeIssueRequest):
    """
    Analyze a public GitHub issue and generate
    a structured code fix and Git patch.
    """

    # Validate the URL before starting expensive
    # repository indexing or LLM operations.
    try:

        GitHubClient().parse_issue_url(
            request.issue_url
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    # Reject concurrent analysis requests instead
    # of exhausting memory or Gemini API quotas.
    if not analysis_slot.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail="Another analysis is running. Try again later."
        )

    try:

        # Execute the complete AI pipeline.
        result = issue_service.analyze_issue(
            issue_url=request.issue_url,
            use_agent=request.use_agent
        )

        # FastAPI validates the returned response
        # using AnalyzeIssueResponse.
        return result

    except ValueError:

        # Analysis could not be completed with
        # the available repository context.
        logger.exception("Issue analysis rejected")

        raise HTTPException(
            status_code=422,
            detail="Unable to analyze the supplied issue."
        )

    except Exception:

        # Keep internal errors in server logs.
        # Do not expose credentials or stack traces
        # to external API consumers.
        logger.exception("Issue analysis failed")

        raise HTTPException(
            status_code=500,
            detail="Issue analysis failed. Check server logs."
        )

    finally:

        # Always release the analysis slot,
        # including when an exception occurs.
        analysis_slot.release()
