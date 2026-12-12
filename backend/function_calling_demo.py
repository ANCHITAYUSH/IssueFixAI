from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)


# This is an ordinary Python function.
# Gemini can request its execution.
def get_issue_status(issue_number: int) -> dict:
    """
    Return the status of a fictional GitHub issue.

    Args:
        issue_number: The issue number to inspect.
    """

    # Mock data for learning function calling.
    issues = {
        1: "open",
        2: "closed",
        3: "in_progress"
    }

    # Return structured information.
    return {
        "issue_number": issue_number,
        "status": issues.get(
            issue_number,
            "not_found"
        )
    }


def main():

    # Initialize the Gemini API client.
    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    # Register the Python function as an LLM tool.
    #
    # The Gemini SDK can derive the function schema
    # from its name, type hints and docstring.
    config = types.GenerateContentConfig(

        tools=[get_issue_status],

        temperature=0.1,

        # Limit automatic function-calling requests.
        automatic_function_calling=(
            types.AutomaticFunctionCallingConfig(
                maximum_remote_calls=3
            )
        )
    )

    # Gemini can request the function, receive
    # its result and generate a final answer.
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=(
            "What is the current status of issue 2? "
            "Use the available tool."
        ),
        config=config
    )

    # Display the final model response.
    print(response.text)


if __name__ == "__main__":
    main()
