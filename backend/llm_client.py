
import time
import random
import os

from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TIMEOUT_MS,
    GEMINI_RETRY_ATTEMPTS
)

from exceptions.app_exception import AppException
from exceptions.error_mapper import map_exception


class LLMClient:

    def __init__(self):

        # Initialize the Gemini client.
        self.client = genai.Client(
            api_key=GEMINI_API_KEY,

            http_options=types.HttpOptions(

                # Prevent excessively long HTTP waits.
                timeout=GEMINI_TIMEOUT_MS,

                # Disable repeated SDK-level attempts.
                # Our application controls retries.
                retry_options=types.HttpRetryOptions(
                    attempts=1
                )
            )
        )

        # Track cumulative token consumption.
        self.total_tokens = 0

        # Read optional fallback model names.
        fallback_models = os.getenv(
            "GEMINI_FALLBACK_MODELS",
            ""
        )

        # Create a prioritized list of models.
        models = [GEMINI_MODEL]

        for model in fallback_models.split(","):

            model = model.strip()

            if model:

                models.append(model)

        # Remove duplicate model names while
        # preserving their original order.
        self.models = list(
            dict.fromkeys(models)
        )

    def generate_with_retry(
        self,
        prompt,
        config,
        models=None
    ):
        """
        Execute a Gemini request with bounded retries
        and optional fallback models.

        The prompt may be plain text or a complete
        function-calling conversation history.
        """

        # Use explicitly supplied models when
        # provided by the repository agent.
        available_models = models or self.models

        last_error = None

        # Try each configured model.
        for model in available_models:

            # Limit attempts for each model.
            for attempt in range(
                GEMINI_RETRY_ATTEMPTS
            ):

                start = time.perf_counter()

                print(
                    f"Gemini {model}: "
                    f"attempt {attempt + 1}/"
                    f"{GEMINI_RETRY_ATTEMPTS}",
                    flush=True
                )

                try:

                    # Send the request to Gemini.
                    response = (
                        self.client.models.generate_content(
                            model=model,
                            contents=prompt,
                            config=config
                        )
                    )

                    # Calculate request latency.
                    latency = (
                        time.perf_counter() - start
                    )

                    print(
                        f"Gemini response in "
                        f"{latency:.2f}s",
                        flush=True
                    )

                    # Return the response and model used.
                    return response, model

                except Exception as error:

                    # Translate technical errors.
                    mapped = map_exception(error)

                    # Retry only temporary failures.
                    retryable_codes = (
                        "LLM_UNAVAILABLE",
                        "REQUEST_TIMEOUT",
                        "NETWORK_ERROR"
                    )

                    # Configuration errors and quota
                    # failures require separate action.
                    if mapped.code not in retryable_codes:

                        if mapped is error:
                            raise

                        raise mapped from error

                    last_error = mapped

                    print(
                        f"{mapped.code}: "
                        f"{mapped.message}",
                        flush=True
                    )

                    # Retry if attempts remain.
                    if (
                        attempt + 1
                        < GEMINI_RETRY_ATTEMPTS
                    ):

                        # Exponential backoff with jitter.
                        delay = (
                            2 ** (attempt + 1)
                            + random.random()
                        )

                        print(
                            f"Retrying in {delay:.2f}s",
                            flush=True
                        )

                        time.sleep(delay)

        # All configured attempts have failed.
        if last_error is not None:

            raise last_error

        # Handle an invalid retry configuration.
        raise AppException(
            500,
            "LLM_CONFIGURATION_ERROR",
            "AI configuration error",
            "No valid AI request attempts were configured."
        )

    def generate(
        self,
        prompt,
        system_instruction,
        temperature=0.2,
        max_output_tokens=4096,
        json_mode=False,
        response_schema=None
    ):
        """
        Generate text or structured JSON while
        recording token usage and latency.
        """

        # Prevent empty text prompts.
        if not isinstance(prompt, str) or not prompt.strip():

            raise ValueError(
                "Prompt cannot be empty"
            )

        start = time.perf_counter()

        # Configure generation parameters.
        options = {
            "system_instruction": system_instruction,
            "temperature": temperature,
            "max_output_tokens": max_output_tokens
        }

        # Enable schema-based structured outputs.
        if response_schema is not None:

            options.update(
                response_mime_type="application/json",
                response_schema=response_schema
            )

        # Enable ordinary JSON generation.
        elif json_mode:

            options["response_mime_type"] = (
                "application/json"
            )

        # Create the Gemini configuration.
        config = types.GenerateContentConfig(
            **options
        )

        # Execute using our shared retry mechanism.
        response, model = self.generate_with_retry(
            prompt=prompt,
            config=config
        )

        # Reject empty responses.
        if not response.text:

            raise AppException(
                502,
                "EMPTY_LLM_RESPONSE",
                "Empty AI response",
                "The AI provider returned no usable text.",
                retryable=True
            )

        # Retrieve token usage information.
        usage = response.usage_metadata

        input_tokens = (
            (usage.prompt_token_count or 0)
            if usage else 0
        )

        output_tokens = (
            (usage.candidates_token_count or 0)
            if usage else 0
        )

        total_tokens = (
            (usage.total_token_count or 0)
            if usage else 0
        )

        # Update cumulative token usage.
        self.total_tokens += total_tokens

        # Include retry time in total latency.
        latency = time.perf_counter() - start

        # Preserve the existing Day 4 interface.
        return {
            "text": response.text,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "latency": latency
        }
