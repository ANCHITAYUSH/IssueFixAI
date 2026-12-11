import pytest

from pydantic import ValidationError

from schemas import FixResponse
from fix_validator import FixValidator


# A reusable example of valid structured output.
def create_valid_response():

    return {
        "status": "proposed",

        "issue_summary": "Multiplication is incorrect",

        "root_cause": "Addition operator is used",

        "changes": [
            {
                "path": "calculator.py",
                "explanation": "Correct operator",
                "corrected_code": (
                    "def multiply(a, b):\n"
                    "    return a * b\n"
                )
            }
        ],

        "suggested_tests": [
            "multiply(3, 4) should equal 12"
        ],

        "limitations": []
    }


# Original source files supplied to the model.
SOURCE_FILES = [
    {
        "path": "calculator.py",
        "content": (
            "def multiply(a, b):\n"
            "    return a + b\n"
        )
    }
]


def test_valid_response():

    # Valid data should produce a Pydantic object.
    response = FixResponse.model_validate(
        create_valid_response()
    )

    assert response.status == "proposed"

    assert len(response.changes) == 1


def test_invalid_status():

    data = create_valid_response()

    # This value is not permitted by Literal.
    data["status"] = "unknown"

    with pytest.raises(ValidationError):

        FixResponse.model_validate(data)


def test_missing_required_field():

    data = create_valid_response()

    # Remove a required field.
    del data["root_cause"]

    with pytest.raises(ValidationError):

        FixResponse.model_validate(data)


def test_valid_file_modification():

    response = FixResponse.model_validate(
        create_valid_response()
    )

    validator = FixValidator()

    # The proposed file exists in the allowlist.
    validated = validator.validate(
        response,
        SOURCE_FILES
    )

    assert validated.changes[0].path == "calculator.py"


def test_hallucinated_file():

    data = create_valid_response()

    # Simulate a file invented by the LLM.
    data["changes"][0]["path"] = "unknown.py"

    response = FixResponse.model_validate(data)

    validator = FixValidator()

    with pytest.raises(ValueError):

        validator.validate(
            response,
            SOURCE_FILES
        )


def test_duplicate_file():

    data = create_valid_response()

    # Simulate multiple changes to the same file.
    data["changes"].append(
        data["changes"][0].copy()
    )

    response = FixResponse.model_validate(data)

    validator = FixValidator()

    with pytest.raises(ValueError):

        validator.validate(
            response,
            SOURCE_FILES
        )


def test_unchanged_file():

    data = create_valid_response()

    # Return the original source instead of a fix.
    data["changes"][0]["corrected_code"] = (
        SOURCE_FILES[0]["content"]
    )

    response = FixResponse.model_validate(data)

    with pytest.raises(ValueError):

        FixValidator().validate(
            response,
            SOURCE_FILES
        )


def test_abstention():

    data = create_valid_response()

    data["status"] = "insufficient_context"

    data["changes"] = []

    response = FixResponse.model_validate(data)

    validated = FixValidator().validate(
        response,
        SOURCE_FILES
    )

    assert validated.changes == []
