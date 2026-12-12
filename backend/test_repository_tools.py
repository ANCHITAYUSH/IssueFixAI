import pytest

from repository_tools import RepositoryTools
from tool_registry import ToolRegistry


class FakeGitHubClient:
    """
    Mock GitHub client for deterministic tests.

    No real GitHub API requests are made.
    """

    def __init__(self):

        # Track how often get_file is called.
        self.calls = []

    def get_file(
        self,
        owner,
        repo,
        path,
        ref
    ):

        # Record the request for assertions.
        self.calls.append({
            "owner": owner,
            "repo": repo,
            "path": path,
            "ref": ref
        })

        # Return fictional repository source.
        return "def example():\n    return True\n"


@pytest.fixture
def tools():
    """
    Create an isolated tool instance for each test.
    """

    github = FakeGitHubClient()

    issue = {
        "owner": "example",
        "repository": "demo"
    }

    repository_context = {

        "commit_sha": "abc123",

        "default_branch": "main",

        "files": [
            {"path": "calculator.py"},
            {"path": "cache_manager.py"},
            {"path": "tests/test_cache.py"}
        ]
    }

    return RepositoryTools(
        github_client=github,
        issue=issue,
        repository_context=repository_context
    )


def test_list_files(tools):

    # All three eligible files should be returned.
    result = tools.list_files()

    assert len(result["files"]) == 3


def test_directory_filter(tools):

    # Restrict results to the tests directory.
    result = tools.list_files(
        prefix="tests"
    )

    assert result["files"] == [
        "tests/test_cache.py"
    ]


def test_search_files(tools):

    # Search for cache-related paths.
    result = tools.search_files("cache")

    paths = [
        item["path"]
        for item in result["matches"]
    ]

    assert "cache_manager.py" in paths

    assert "tests/test_cache.py" in paths


def test_read_allowed_file(tools):

    # Read a permitted repository file.
    result = tools.read_file(
        "calculator.py"
    )

    assert result["status"] == "success"

    assert "def example" in result["content"]


def test_commit_pinning(tools):

    # Download source from the configured snapshot.
    tools.read_file("calculator.py")

    # Verify the exact commit was used.
    assert tools.github.calls[0]["ref"] == (
        "abc123"
    )


def test_unauthorized_file(tools):

    # The requested file is not in the allowlist.
    with pytest.raises(ValueError):

        tools.read_file(".env")

    # Unauthorized requests must never reach GitHub.
    assert len(tools.github.calls) == 0


def test_path_traversal(tools):

    # Reject paths outside the repository allowlist.
    with pytest.raises(ValueError):

        tools.read_file("../../secrets.txt")

    assert len(tools.github.calls) == 0


def test_duplicate_read(tools):

    # Retrieve the same file twice.
    tools.read_file("calculator.py")

    result = tools.read_file(
        "calculator.py"
    )

    # The second call must not download it again.
    assert result["status"] == (
        "already_available"
    )

    assert len(tools.github.calls) == 1


def test_collected_source(tools):

    # Read two different files.
    tools.read_file("calculator.py")
    tools.read_file("cache_manager.py")

    # Verify the agent state contains both files.
    collected = tools.get_collected_files()

    assert len(collected) == 2


def test_unknown_tool(tools):

    registry = ToolRegistry(tools)

    # The model requests an unauthorized function.
    result = registry.execute(
        name="execute_shell_command",
        arguments={"command": "git push"}
    )

    assert result["ok"] is False


def test_invalid_arguments(tools):

    registry = ToolRegistry(tools)

    # read_file requires a string path.
    result = registry.execute(
        name="read_file",
        arguments={"path": 123}
    )

    assert result["ok"] is False


def test_extra_arguments(tools):

    registry = ToolRegistry(tools)

    # Unexpected arguments must be rejected.
    result = registry.execute(
        name="read_file",
        arguments={
            "path": "calculator.py",
            "owner": "another-owner"
        }
    )

    assert result["ok"] is False


def test_valid_tool_execution(tools):

    registry = ToolRegistry(tools)

    # Execute a permitted function with valid input.
    result = registry.execute(
        name="read_file",
        arguments={
            "path": "calculator.py"
        }
    )

    assert result["ok"] is True


def test_context_budget(tools, monkeypatch):

    # Temporarily reduce the source context budget
    # to simulate an oversized tool result.
    monkeypatch.setattr(
        "repository_tools.MAX_CONTEXT_CHARS",
        5
    )

    with pytest.raises(ValueError):

        tools.read_file("calculator.py")

    # Rejected content must not enter agent state.
    assert tools.get_collected_files() == []
