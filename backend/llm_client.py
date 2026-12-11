import time

from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)


class LLMClient:

    def __init__(self):

        # Create the Gemini SDK client.
        # The API key remains inside the backend.
        self.client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        # Track cumulative token usage for this
        # application instance.
        self.total_tokens = 0

    def generate(
        self,
        prompt: str,
        system_instruction: str,
        temperature: float = 0.2,
        max_output_tokens: int = 4096,
        json_mode: bool = False
    ):

        # Validate the prompt before making an API call.
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        # Configure model generation parameters.
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,

            # JSON mode requests a JSON response.
            # Otherwise, request ordinary text.
            response_mime_type=(
                "application/json"
                if json_mode
                else "text/plain"
            )
        )

        # Start measuring API request latency.
        start_time = time.perf_counter()

        # Send an independent generation request.
        # We do not use chatbot conversation history
        # because each stage has a specialized task.
        response = self.client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config
        )

        # Calculate the elapsed request time.
        latency = time.perf_counter() - start_time

        # A model may return no text because of
        # safety filtering or other response conditions.
        if not response.text:
            raise ValueError(
                "Gemini returned no text response"
            )

        # Retrieve token usage metadata.
        usage = response.usage_metadata

        input_tokens = (
            usage.prompt_token_count or 0
            if usage else 0
        )

        output_tokens = (
            usage.candidates_token_count or 0
            if usage else 0
        )

        total_tokens = (
            usage.total_token_count or 0
            if usage else 0
        )

        # Update cumulative token consumption.
        self.total_tokens += total_tokens

        # Return generated text together with
        # operational metrics.
        return {
            "text": response.text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "latency": latency
        }
