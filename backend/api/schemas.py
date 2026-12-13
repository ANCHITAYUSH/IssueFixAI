from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict

# Import our existing AI-generated fix schema.
from schemas import FixResponse


class AnalyzeIssueRequest(BaseModel):
    """
    Defines the expected input for the analysis API.
    """

    # Reject unexpected request fields.
    model_config = ConfigDict(extra="forbid")

    # The GitHub issue URL supplied by the user.
    issue_url: str = Field(
        ...,
        min_length=20,
        max_length=500,
        description="Public GitHub issue URL",
        examples=[
            "https://github.com/ANCHITAYUSH/"
            "buggy-calculator/issues/5"
        ]
    )

    # Allow users to enable or disable the
    # Day 5 repository investigation agent.
    use_agent: bool = Field(
        default=True,
        description="Enable agentic investigation"
    )


class AnalyzeIssueResponse(BaseModel):
    """
    Defines the JSON response returned after
    completing the AI analysis.
    """

    status: Literal["completed"] = "completed"

    repository: str

    issue_number: int

    issue_url: str

    commit_sha: str

    # Source files collected during investigation.
    selected_files: list[str]

    # Structured AI-generated fix.
    fix: FixResponse

    # Unified Git patch generated deterministically.
    patch: str

    # Agent investigation details.
    agent: dict[str, Any]

    # Performance and token usage metrics.
    metrics: dict[str, Any]

    # Testing is disabled in this API version.
    functional_tests_executed: bool = False

    fix_verified: bool = False


class HealthResponse(BaseModel):
    """
    Basic API health-check response.
    """

    status: str

    service: str

    version: str
