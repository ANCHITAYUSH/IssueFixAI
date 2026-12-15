
from pydantic import (
    ConfigDict,
    Field
)

from jobs.job_models import AnalysisJob


class JobResponse(AnalysisJob):
    """
    Public job status response.

    Exclude the potentially large analysis result.
    """

    model_config = ConfigDict(
        from_attributes=True
    )

    # Do not expose the complete result
    # in job status or SSE responses.
    result: None = Field(
        default=None,
        exclude=True
    )

    @classmethod
    def from_job(cls, job):
        """
        Convert an internal job into a
        lightweight public response.
        """

        # Remove the complete analysis result.
        data = job.model_dump(
            exclude={"result"}
        )

        # Validate the public response.
        return cls.model_validate(data)
