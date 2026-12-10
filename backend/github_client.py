import base64
import re

import requests

from config import GITHUB_TOKEN


class GitHubClient:

    BASE_URL = "https://api.github.com"

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update({
            "Accept": "application/vnd.github+json"
        })

        if GITHUB_TOKEN:
            self.session.headers.update({
                "Authorization": f"Bearer {GITHUB_TOKEN}"
            })

    def parse_issue_url(self, url: str):

        pattern = (
            r"https://github\.com/"
            r"([\w.-]+)/([\w.-]+)/issues/(\d+)/?"
        )

        match = re.fullmatch(
            pattern,
            url.strip()
        )

        if not match:
            raise ValueError(
                "Invalid GitHub issue URL"
            )

        owner, repo, issue_number = match.groups()

        return owner, repo, int(issue_number)

    def get(self, endpoint: str):

        response = self.session.get(
            f"{self.BASE_URL}{endpoint}",
            timeout=30
        )

        response.raise_for_status()

        return response.json()

    def get_issue(self, issue_url: str):

        owner, repo, number = self.parse_issue_url(
            issue_url
        )

        issue = self.get(
            f"/repos/{owner}/{repo}/issues/{number}"
        )

        if "pull_request" in issue:
            raise ValueError(
                "URL refers to a pull request"
            )

        return {
            "owner": owner,
            "repository": repo,
            "number": number,
            "title": issue["title"],
            "body": issue.get("body") or "",
            "state": issue["state"],
            "url": issue["html_url"]
        }

    def get_comments(
        self,
        owner: str,
        repo: str,
        number: int
    ):

        comments = self.get(
            f"/repos/{owner}/{repo}/"
            f"issues/{number}/comments?per_page=20"
        )

        return [
            {
                "author": comment["user"]["login"],
                "body": comment["body"]
            }
            for comment in comments
        ]

    def get_file(
        self,
        owner: str,
        repo: str,
        path: str
    ):

        result = self.get(
            f"/repos/{owner}/{repo}/contents/{path}"
        )

        if not isinstance(result, dict):
            raise ValueError("Path is not a file")

        if result.get("encoding") != "base64":
            raise ValueError(
                "Unsupported file encoding"
            )

        return base64.b64decode(
            result["content"]
        ).decode("utf-8")