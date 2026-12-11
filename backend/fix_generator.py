from pydantic import ValidationError
from schemas import FixResponse
from prompts import (
    STRUCTURED_FIX_SYSTEM,
    build_structured_fix_prompt
)

from fix_validator import FixValidator

from config import MAX_FIX_OUTPUT_TOKENS


class FixGenerator:

    def __init__(self, llm_client):

        # Dependency injection allows us to use
        # the existing retry-enabled Gemini client.
        self.llm = llm_client

        # Initialize application-level validation.
        self.validator = FixValidator()

    def generate(
        self,
        issue,
        comments,
        source_files,
        commit_sha
    ):

        # Do not request a code fix without source.
        if not source_files:

            raise ValueError(
                "No source files available for fix generation"
            )

        # Construct the grounded code-fix prompt.
        prompt = build_structured_fix_prompt(
            issue=issue,
            comments=comments,
            source_files=source_files,
            commit_sha=commit_sha
        )

        print("\nGenerating structured code fix...")

        # Request schema-constrained JSON from Gemini.
        #
        # Our existing LLM client continues to
        # handle temporary API failures and retries.
        result = self.llm.generate(
            prompt=prompt,
            system_instruction=STRUCTURED_FIX_SYSTEM,
            temperature=0.2,
            max_output_tokens=MAX_FIX_OUTPUT_TOKENS,
            response_schema=FixResponse
        )

        try:

            # Convert raw JSON into a validated
            # Pydantic FixResponse object.
            response = FixResponse.model_validate_json(
                result["text"]
            )

        except ValidationError as error:

            # Fail safely instead of generating
            # a patch from malformed output.
            raise ValueError(
                f"Invalid structured LLM response: {error}"
            ) from error

        # Validate application-specific rules.
        response = self.validator.validate(
            response=response,
            source_files=source_files
        )

        # Return the validated fix and API metrics.
        return {
            "response": response,
            "metrics": {
                "input_tokens": result["input_tokens"],
                "output_tokens": result["output_tokens"],
                "total_tokens": result["total_tokens"],
                "latency": result["latency"]
            }
        }
