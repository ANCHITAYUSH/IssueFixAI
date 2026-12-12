import time

from google import genai
from google.genai import types
from google.genai import errors

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MAX_AGENT_ROUNDS,
    MAX_AGENT_TOOL_CALLS,
    MAX_AGENT_OUTPUT_TOKENS
)

from prompts import (
    REPOSITORY_AGENT_SYSTEM,
    build_agent_prompt
)


class RepositoryAgent:

    def __init__(self, tool_registry):

        # Initialize the Gemini API client.
        self.client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        # Store the controlled tool registry.
        self.registry = tool_registry

    def investigate(
        self,
        issue,
        comments,
        initial_source_files,
        repository_context
    ):
        """
        Investigate a GitHub issue using a bounded
        manual function-calling loop.
        """

        start_time = time.perf_counter()

        # Track investigation activity.
        rounds = 0
        tool_calls = 0
        total_tokens = 0

        # Store tool execution metadata.
        # Do not duplicate full source code in logs.
        tool_history = []

        # Track how the investigation terminated.
        termination_reason = "round_limit"

        # Default summary if the model does not
        # return a final natural-language response.
        summary = ""

        # Construct the initial user message.
        prompt = build_agent_prompt(
            issue=issue,
            comments=comments,
            initial_source_files=initial_source_files,
            repository_context=repository_context
        )

        # Maintain the complete conversation state.
        #
        # Tool calls and tool results must remain
        # available to Gemini across iterations.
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

        # Configure Gemini for manual tool calling.
        config = types.GenerateContentConfig(

            system_instruction=(
                REPOSITORY_AGENT_SYSTEM
            ),

            temperature=0.1,

            max_output_tokens=(
                MAX_AGENT_OUTPUT_TOKENS
            ),

            tools=self.registry.get_declarations(),

            # Disable SDK-managed tool execution.
            # Our registry will execute every tool.
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),

            # Allow Gemini to decide whether a tool
            # is required or a final answer is enough.
            tool_config=types.ToolConfig(
                function_calling_config=(
                    types.FunctionCallingConfig(
                        mode="AUTO"
                    )
                )
            )
        )

        # =========================================
        # BOUNDED AGENT LOOP
        # =========================================

        for round_number in range(
            1,
            MAX_AGENT_ROUNDS + 1
        ):

            # Stop if the tool budget is exhausted.
            if tool_calls >= MAX_AGENT_TOOL_CALLS:

                termination_reason = "tool_limit"

                break

            rounds = round_number

            print(
                f"\nAgent round "
                f"{round_number}/{MAX_AGENT_ROUNDS}"
            )

            try:

                # Ask Gemini to determine the next
                # action using the current history.
                response = (
                    self.client.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=history,
                        config=config
                    )
                )

            except errors.APIError as error:

                # Preserve collected evidence if
                # Gemini becomes temporarily unavailable.
                termination_reason = "api_error"

                print(
                    "Agent investigation stopped "
                    f"because of an API error: "
                    f"{getattr(error, 'code', 'unknown')}"
                )

                break

            # Record provider-reported token usage.
            usage = response.usage_metadata

            if usage:

                total_tokens += (
                    usage.total_token_count or 0
                )

            # Stop safely if no candidate was returned.
            if not response.candidates:

                termination_reason = "empty_response"

                break

            candidate = response.candidates[0]

            model_content = candidate.content

            if (
                model_content is None
                or not model_content.parts
            ):

                termination_reason = "empty_response"

                break

            # Preserve the complete model content.
            #
            # This is important for models that
            # attach thought signatures or metadata
            # to function-call response parts.
            history.append(model_content)

            # Extract requested function calls
            # from the model response.
            requested_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            # If no tools are requested, Gemini
            # has returned a final response.
            if not requested_calls:

                summary = "\n".join(
                    part.text
                    for part in model_content.parts
                    if (
                        part.text
                        and not getattr(
                            part,
                            "thought",
                            False
                        )
                    )
                )

                # Distinguish a completed response
                # from a truncated model response.
                finish_reason = str(
                    candidate.finish_reason
                )

                if "MAX_TOKENS" in finish_reason:

                    termination_reason = (
                        "output_token_limit"
                    )

                elif summary.strip():

                    termination_reason = "completed"

                else:

                    termination_reason = (
                        "empty_response"
                    )

                break

            # Gemini may request multiple functions
            # in the same model response.
            function_response_parts = []

            for call in requested_calls:

                name = call.name or ""

                arguments = dict(
                    call.args or {}
                )

                print(f"Requested tool: {name}")

                # Enforce the tool budget even when
                # multiple tools are requested together.
                if (
                    tool_calls
                    >= MAX_AGENT_TOOL_CALLS
                ):

                    result = {
                        "ok": False,
                        "error": "Tool budget exhausted"
                    }

                    termination_reason = "tool_limit"

                else:

                    # Count every attempted execution,
                    # including rejected tool requests.
                    tool_calls += 1

                    # Validate and execute the tool.
                    result = self.registry.execute(
                        name=name,
                        arguments=arguments
                    )

                    # Store minimal audit information.
                    tool_history.append({
                        "round": round_number,
                        "tool": name,
                        "success": result["ok"]
                    })

                    print(
                        "Tool status:",
                        "success"
                        if result["ok"]
                        else "failed"
                    )

                # Convert the Python result into a
                # Gemini function response.
                response_part = (
                    types.Part.from_function_response(
                        name=name,
                        response=result
                    )
                )

                # Preserve the function-call identifier
                # when the provider supplies one.
                call_id = getattr(
                    call,
                    "id",
                    None
                )

                if call_id is not None:

                    response_part.function_response.id = (
                        call_id
                    )

                function_response_parts.append(
                    response_part
                )

            # Return tool results to Gemini as a
            # new conversation message.
            history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts
                )
            )

        # If no final summary was produced, explain
        # why the investigation stopped.
        if not summary.strip():

            summary = (
                "Investigation ended with status: "
                f"{termination_reason}. "
                "Collected source files remain "
                "available for fix generation."
            )

        # Return investigation metadata.
        return {
            "summary": summary,

            "termination_reason": termination_reason,

            "rounds": rounds,

            "tool_calls": tool_calls,

            "tool_history": tool_history,

            "total_tokens": total_tokens,

            "latency": (
                time.perf_counter() - start_time
            )
        }
