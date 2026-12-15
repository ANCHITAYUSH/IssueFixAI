
import time

from google.genai import types

from config import (
    GEMINI_MODEL,
    MAX_AGENT_ROUNDS,
    MAX_AGENT_TOOL_CALLS,
    MAX_AGENT_OUTPUT_TOKENS
)

from llm_client import LLMClient

from prompts import (
    REPOSITORY_AGENT_SYSTEM,
    build_agent_prompt
)


class RepositoryAgent:

    def __init__(self, tool_registry):

        # Store the available repository tools.
        self.registry = tool_registry

        # Reuse the shared LLM implementation.
        # This provides timeout and retry handling.
        self.llm = LLMClient()

    def investigate(
        self,
        issue,
        comments,
        initial_source_files,
        repository_context
    ):
        """
        Allow Gemini to investigate repository files
        through controlled function calling.
        """

        start = time.perf_counter()

        # Build the initial investigation prompt.
        prompt = build_agent_prompt(
            issue,
            comments,
            initial_source_files,
            repository_context
        )

        # Initialize conversation history.
        history = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text=prompt
                    )
                ]
            )
        ]

        # Configure manual function calling.
        config = types.GenerateContentConfig(

            system_instruction=(
                REPOSITORY_AGENT_SYSTEM
            ),

            temperature=0.1,

            max_output_tokens=(
                MAX_AGENT_OUTPUT_TOKENS
            ),

            # Provide the registered tools.
            tools=self.registry.get_declarations(),

            # Disable automatic tool execution.
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),

            # Allow Gemini to decide whether
            # it needs to call a tool.
            tool_config=types.ToolConfig(

                function_calling_config=(
                    types.FunctionCallingConfig(
                        mode="AUTO"
                    )
                )
            )
        )

        # Initialize execution metrics.
        rounds = 0
        calls = 0
        tokens = 0

        tool_history = []
        summary = ""

        reason = "round_limit"

        # Limit the number of investigation rounds.
        for rounds in range(
            1,
            MAX_AGENT_ROUNDS + 1
        ):

            # Stop when the tool budget is exhausted.
            if calls >= MAX_AGENT_TOOL_CALLS:

                reason = "tool_limit"
                rounds -= 1

                break

            print(
                f"\nAgent round "
                f"{rounds}/{MAX_AGENT_ROUNDS}: "
                f"sending request",
                flush=True
            )

            print(
                f"History messages: {len(history)}",
                flush=True
            )

            # Execute through our shared LLM client.
            # Keep the same model throughout the
            # function-calling conversation.
            response, _ = self.llm.generate_with_retry(
                prompt=history,
                config=config,
                models=[GEMINI_MODEL]
            )

            # Collect token usage.
            usage = response.usage_metadata

            tokens += (
                (usage.total_token_count or 0)
                if usage else 0
            )

            # Check whether Gemini returned content.
            if (
                not response.candidates
                or not response.candidates[0].content
            ):

                reason = "empty_response"

                break

            candidate = response.candidates[0]

            model_content = candidate.content

            # IMPORTANT:
            # Preserve the complete model response,
            # including thought signatures.
            history.append(model_content)

            parts = model_content.parts or []

            # Extract requested function calls.
            requested_calls = [
                part.function_call
                for part in parts
                if part.function_call
            ]

            # No tool calls means the model may
            # have finished its investigation.
            if not requested_calls:

                summary = "\n".join(
                    part.text
                    for part in parts
                    if part.text and not part.thought
                )

                if str(
                    candidate.finish_reason
                ).endswith("MAX_TOKENS"):

                    reason = "output_token_limit"

                elif summary:

                    reason = "completed"

                else:

                    reason = "empty_response"

                break

            # Store responses for all requested tools.
            function_response_parts = []

            for call in requested_calls:

                name = call.name or ""

                print(
                    f"Requested tool: {name}",
                    flush=True
                )

                # Enforce the maximum tool-call budget.
                if calls >= MAX_AGENT_TOOL_CALLS:

                    result = {
                        "ok": False,
                        "error": "Tool budget exhausted"
                    }

                    reason = "tool_limit"

                else:

                    # Count attempted tool executions.
                    calls += 1

                    # Execute only registered tools.
                    result = self.registry.execute(
                        name,
                        dict(call.args or {})
                    )

                    # Record tool execution metadata.
                    tool_history.append({
                        "round": rounds,
                        "tool": name,
                        "success": bool(
                            result.get("ok")
                        )
                    })

                status = (
                    "success"
                    if result.get("ok")
                    else "failed"
                )

                print(
                    f"Tool status: {status}",
                    flush=True
                )

                # Convert the result into a Gemini
                # function-response message.
                response_part = (
                    types.Part.from_function_response(
                        name=name,
                        response=result
                    )
                )

                # Preserve the function-call ID
                # when supplied by the model.
                if call.id is not None:

                    response_part.function_response.id = (
                        call.id
                    )

                function_response_parts.append(
                    response_part
                )

            # Send tool results back to Gemini
            # during the next investigation round.
            history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts
                )
            )

            # Stop if the tool budget was reached.
            if calls >= MAX_AGENT_TOOL_CALLS:

                reason = "tool_limit"

                break

        # Provide a summary even when the agent
        # stops because of an execution limit.
        if not summary:

            summary = (
                f"Investigation ended: {reason}. "
                f"Use collected source evidence only."
            )

        latency = time.perf_counter() - start

        # Return the investigation result and metrics.
        return {
            "summary": summary,
            "termination_reason": reason,
            "rounds": rounds,
            "tool_calls": calls,
            "tool_history": tool_history,
            "total_tokens": tokens,
            "latency": latency
        }
