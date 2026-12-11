from pathlib import PurePosixPath
from config import MAX_FILE_SIZE


# File extensions that our application can analyze.
# A set provides efficient membership checking.
SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".cs",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".h",
    ".html",
    ".css",
    ".scss",
    ".sql",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".md",
    ".txt"
}


# Directories that usually contain dependencies,
# generated files or irrelevant development artifacts.
IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    "coverage",
    "vendor",
    ".next",
    ".idea",
    "secrets"
}


# Files that should not be sent to the LLM.
IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "credentials.json",
    "secrets.json",
    "service-account.json"
}


class RepositoryExplorer:

    def __init__(self, github_client):

        # Dependency injection:
        # Instead of creating a GitHubClient internally,
        # we receive an existing client from main.py.
        #
        # This improves modularity and makes
        # unit testing easier.
        self.github = github_client

    def is_supported_file(self, item):

        # Git trees contain both files and directories.
        # We only want blobs representing file contents.
        if item.get("type") != "blob":
            return False

        # Ignore symbolic links.
        # Git uses mode 120000 to represent symlinks.
        if item.get("mode") == "120000":
            return False

        # GitHub repository paths use forward slashes.
        # PurePosixPath handles them consistently,
        # even when running Python on Windows.
        path = PurePosixPath(item["path"])

        # Check every directory component of the path.
        #
        # Example:
        # node_modules/react/index.js
        #
        # This file is rejected because node_modules
        # appears in its directory components.
        if any(
            part.lower() in IGNORED_DIRECTORIES
            for part in path.parts[:-1]
        ):
            return False

        # Convert the filename to lowercase
        # for case-insensitive filtering.
        filename = path.name.lower()

        # Exclude environment configuration files.
        if filename.startswith(".env"):
            return False

        # Exclude known irrelevant or sensitive files.
        if filename in IGNORED_FILES:
            return False

        # Exclude unsupported file extensions.
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return False

        # Exclude files exceeding the configured size.
        if item.get("size", 0) > MAX_FILE_SIZE:
            return False

        # All filtering conditions have passed.
        return True

    def explore(self, owner, repo):

        # Identify a consistent repository snapshot.
        snapshot = self.github.get_repository_snapshot(
            owner,
            repo
        )

        # Retrieve all available tree entries
        # from the pinned snapshot.
        tree = self.github.get_repository_tree(
            owner,
            repo,
            snapshot["tree_sha"]
        )

        # A truncated tree may omit relevant files.
        # Fail explicitly rather than pretending
        # that the repository inventory is complete.
        if tree.get("truncated", False):
            raise RuntimeError(
                "Repository tree is truncated. "
                "Large repository traversal is not "
                "supported by this prototype."
            )

        # List comprehension:
        # Create a list containing only supported files.
        files = [
            {
                "path": item["path"],
                "size": item.get("size", 0)
            }
            for item in tree["tree"]
            if self.is_supported_file(item)
        ]

        # Dictionary unpacking combines snapshot
        # metadata with the filtered file inventory.
        return {
            **snapshot,
            "total_entries": len(tree["tree"]),
            "files": files
        }
