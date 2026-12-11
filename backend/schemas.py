
from typing import Literal

from pydantic import BaseModel, Field


class FileChange(BaseModel):

    # Repository-relative path of the file
    # that Gemini wants to modify.
    path: str = Field(
        description="Existing repository-relative file path"
    )

    # Explanation of why the modification
    # is required to resolve the issue.
    explanation: str = Field(
        description="Explanation of the proposed modification"
    )

    # Complete corrected file content.
    # We will compare this against the original
    # source code to generate a unified diff.
    corrected_code: str = Field(
        description="Complete corrected source file content"
    )


class FixResponse(BaseModel):

    # The model must explicitly indicate whether
    # it has enough information to propose a fix.
    #
    # Literal restricts the allowed values.
    status: Literal[
        "proposed",
        "insufficient_context",
        "no_change_needed"
    ]

    # Short summary of the reported problem.
    issue_summary: str

    # Explanation of the probable root cause.
    root_cause: str

    # List of proposed file modifications.
    # Nested Pydantic models allow us to validate
    # every individual file change.
    changes: list[FileChange]

    # Tests that should be performed later.
    # These are suggestions, not executed tests.
    suggested_tests: list[str]

    # Missing context, uncertainty or assumptions.
    limitations: list[str]
