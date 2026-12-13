
from fastapi.testclient import TestClient

from app import app
from api.routes import issue_service


# Create an in-process HTTP testing client.
# No running Uvicorn server is required.
client = TestClient(app)


def test_root():
    """
    Verify the application home endpoint.
    """

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["service"] == "IssueFix AI"


def test_health():
    """
    Verify the health-check endpoint.
    """

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_missing_issue_url():
    """
    Reject requests without the required URL.
    """

    response = client.post(
        "/api/v1/issues/analyze",
        json={}
    )

    assert response.status_code == 422


def test_invalid_issue_url():
    """
    Reject URLs that are not GitHub issue URLs.
    """

    response = client.post(
        "/api/v1/issues/analyze",
        json={
            "issue_url": "https://example.com/not-a-github-issue"
        }
    )

    assert response.status_code == 400


def test_unexpected_request_field():
    """
    Reject unsupported fields in the request.
    """

    response = client.post(
        "/api/v1/issues/analyze",
        json={
            "issue_url": (
                "https://github.com/example/"
                "calculator/issues/1"
            ),
            "unknown_field": True
        }
    )

    assert response.status_code == 422


def test_analyze_issue_success(monkeypatch):
    """
    Verify successful analysis without making
    real GitHub or Gemini API calls.
    """

    def fake_analyze_issue(
        issue_url,
        use_agent=True
    ):

        # Return a controlled mock response.
        return {
            "status": "completed",
            "repository": "example/calculator",
            "issue_number": 1,
            "issue_url": issue_url,
            "commit_sha": "a" * 40,
            "selected_files": ["calculator.py"],
            "fix": {
                "status": "proposed",
                "issue_summary": "Multiplication bug",
                "root_cause": "Incorrect operator",
                "changes": [
                    {
                        "path": "calculator.py",
                        "explanation": "Use multiplication",
                        "corrected_code": (
                            "def multiply(a, b):\n"
                            "    return a * b\n"
                        )
                    }
                ],
                "suggested_tests": [
                    "Test multiplication"
                ],
                "limitations": []
            },
            "patch": "Example patch",
            "agent": {
                "tool_calls": 0
            },
            "metrics": {
                "retrieved_files": 1
            },
            "functional_tests_executed": False,
            "fix_verified": False
        }

    # Replace the real analysis method with
    # the mock for this test only.
    monkeypatch.setattr(
        issue_service,
        "analyze_issue",
        fake_analyze_issue
    )

    response = client.post(
        "/api/v1/issues/analyze",
        json={
            "issue_url": (
                "https://github.com/example/"
                "calculator/issues/1"
            ),
            "use_agent": False
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"

    assert data["fix"]["status"] == "proposed"

    assert data["fix_verified"] is False


def test_analysis_failure(monkeypatch):
    """
    Verify safe error handling when the
    underlying AI service fails.
    """

    def fake_failure(*args, **kwargs):

        raise RuntimeError(
            "Internal upstream failure"
        )

    monkeypatch.setattr(
        issue_service,
        "analyze_issue",
        fake_failure
    )

    response = client.post(
        "/api/v1/issues/analyze",
        json={
            "issue_url": (
                "https://github.com/example/"
                "calculator/issues/1"
            )
        }
    )

    assert response.status_code == 500

    # Internal error details must not be
    # exposed to the API consumer.
    assert "Internal upstream failure" not in response.text
