
from typing import Any, Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)

from schemas import FixResponse


class AnalyzeIssueRequest(BaseModel):
    """
    Validate incoming analysis requests.
    """

    # Reject unexpected request fields.
    model_config = ConfigDict(
        extra="forbid"
    )

    # GitHub issue URL.
    issue_url: str = Field(
        min_length=20,
        max_length=500
    )

    # Enable agentic investigation by default.
    use_agent: bool = True


class AnalyzeIssueResponse(BaseModel):
    """
    Define the complete AI analysis response.
    """

    status: Literal["completed"] = "completed"

    repository: str

    issue_number: int

    issue_url: str

    commit_sha: str

    selected_files: list[str]

    # Validated structured AI fix.
    fix: FixResponse

    # Generated unified Git diff.
    patch: str

    # Agent execution information.
    agent: dict[str, Any]

    # AI performance metrics.
    metrics: dict[str, Any]

    # Do not claim functional verification.
    functional_tests_executed: bool = False

    fix_verified: bool = False


class HealthResponse(BaseModel):
    """
    Define the application health response.
    """

    status: str

    service: str

    version: str
