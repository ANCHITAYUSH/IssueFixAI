import base64
import re

from urllib.parse import quote

import requests

from config import GITHUB_TOKEN


class GitHubClient:

    # Base URL for all GitHub REST API requests.
    BASE_URL = "https://api.github.com"

    def __init__(self):

        # A Session reuses HTTP connections across requests.
        # This is more efficient than creating a new
        # connection for every GitHub API call.
        self.session = requests.Session()

        # Request GitHub's standard JSON response format.
        self.session.headers.update({
            "Accept": "application/vnd.github+json"
        })

        # Authenticate only when a token is available.
        # Public repositories can also be accessed
        # without authentication, subject to rate limits.
        if GITHUB_TOKEN:

            self.session.headers.update({
                "Authorization": f"Bearer {GITHUB_TOKEN}"
            })

    def parse_issue_url(self, url: str):

        # Capture three values from a GitHub issue URL:
        # 1. Repository owner
        # 2. Repository name
        # 3. Issue number
        pattern = (
            r"https://github\.com/"
            r"([A-Za-z0-9-]+)/"
            r"([A-Za-z0-9_.-]+)/"
            r"issues/([1-9]\d*)/?"
        )

        # fullmatch ensures the complete URL matches
        # the expected GitHub issue URL format.
        match = re.fullmatch(pattern, url.strip())

        if not match:
            raise ValueError("Invalid GitHub issue URL")

        owner, repo, number = match.groups()

        # Reject special directory-like repository names.
        if repo in {".", ".."}:
            raise ValueError("Invalid repository name")

        # Convert the issue number from string to integer.
        return owner, repo, int(number)

    def get(self, endpoint: str, params=None):

        # Centralized HTTP GET method.
        # All other methods use this function so that
        # error handling remains consistent.
        try:

            response = self.session.get(
                f"{self.BASE_URL}{endpoint}",
                params=params,
                timeout=30
            )

            # Raise an exception for unsuccessful
            # HTTP status codes such as 404 or 429.
            response.raise_for_status()

            # Convert the JSON response into Python objects.
            return response.json()

        except requests.exceptions.Timeout as error:

            raise RuntimeError(
                "GitHub API request timed out."
            ) from error

        except requests.exceptions.ConnectionError as error:

            # Handles network and DNS failures,
            # including the error encountered on Day 1.
            raise RuntimeError(
                "Unable to connect to GitHub API. "
                "Check internet connectivity and DNS."
            ) from error

        except requests.exceptions.HTTPError as error:

            status = error.response.status_code

            # Map common HTTP errors to readable messages.
            messages = {
                401: "Invalid GitHub credentials.",
                403: "GitHub access denied or rate limited.",
                404: "GitHub resource not found.",
                429: "GitHub API rate limit exceeded."
            }

            raise RuntimeError(
                messages.get(
                    status,
                    f"GitHub API error: {status}"
                )
            ) from error

    def get_issue(self, issue_url: str):

        # Extract repository details from the input URL.
        owner, repo, number = self.parse_issue_url(
            issue_url
        )

        # Fetch issue information using GitHub REST API.
        issue = self.get(
            f"/repos/{owner}/{repo}/issues/{number}"
        )

        # GitHub's issues endpoint can also return
        # pull requests. Reject them for this prototype.
        if "pull_request" in issue:
            raise ValueError(
                "URL refers to a pull request"
            )

        # Return only the fields required by our application.
        return {
            "owner": owner,
            "repository": repo,
            "number": number,
            "title": issue["title"],
            "body": issue.get("body") or "",
            "state": issue["state"],
            "url": issue["html_url"]
        }

    def get_comments(self, owner, repo, number):

        # Retrieve the first 20 comments.
        # Full pagination will be implemented later.
        comments = self.get(
            f"/repos/{owner}/{repo}/"
            f"issues/{number}/comments",
            params={"per_page": 20}
        )

        # Convert GitHub's detailed response into
        # a smaller application-specific structure.
        return [
            {
                "author": (comment.get("user") or {}).get(
                    "login", "unknown"
                ),
                "body": comment.get("body") or ""
            }
            for comment in comments
        ]

    def get_repository(self, owner, repo):

        # Repository metadata includes information
        # such as its default branch and visibility.
        return self.get(
            f"/repos/{owner}/{repo}"
        )

    def get_commit(self, owner, repo, branch):

        # URL-encode the branch name because branch
        # names can contain special characters or slashes.
        encoded_branch = quote(branch, safe="")

        return self.get(
            f"/repos/{owner}/{repo}/"
            f"commits/{encoded_branch}"
        )

    def get_repository_snapshot(self, owner, repo):

        # First retrieve repository metadata.
        repository = self.get_repository(owner, repo)

        # Restrict this prototype to public repositories.
        # Source code will be sent to an external LLM.
        if repository.get("private"):
            raise ValueError(
                "Private repositories are not supported."
            )

        # Determine the default branch.
        branch = repository["default_branch"]

        # Retrieve the latest commit on that branch.
        commit = self.get_commit(
            owner,
            repo,
            branch
        )

        # Store both the commit SHA and its tree SHA.
        # These identify a consistent repository snapshot.
        return {
            "default_branch": branch,
            "commit_sha": commit["sha"],
            "tree_sha": commit["commit"]["tree"]["sha"]
        }

    def get_repository_tree(
        self,
        owner,
        repo,
        tree_sha
    ):

        # recursive=1 requests files inside nested folders.
        return self.get(
            f"/repos/{owner}/{repo}/git/trees/{tree_sha}",
            params={"recursive": "1"}
        )

    def get_file(
        self,
        owner,
        repo,
        path,
        ref=None
    ):

        # Encode special characters while preserving
        # directory separators in the file path.
        encoded_path = quote(path, safe="/")

        # ref allows us to retrieve a file from
        # a specific commit instead of the latest branch.
        result = self.get(
            f"/repos/{owner}/{repo}/contents/{encoded_path}",
            params={"ref": ref} if ref else None
        )

        # Directory requests return a list rather
        # than an individual file object.
        if not isinstance(result, dict):
            raise ValueError("Path is not a file")

        if result.get("type") != "file":
            raise ValueError("Unsupported resource type")

        # GitHub normally returns small file contents
        # encoded using Base64.
        if result.get("encoding") != "base64":
            raise ValueError("Unsupported file encoding")

        # Convert Base64 text into the original bytes.
        decoded_bytes = base64.b64decode(
            result["content"]
        )

        # Convert bytes into a readable Python string.
        return decoded_bytes.decode("utf-8")
