from config import (
    MAX_FILE_SIZE,
    MAX_CONTEXT_CHARS,
    MAX_TOOL_SEARCH_RESULTS
)


class RepositoryTools:
    """
    Read-only tools for exploring a GitHub repository.

    All file operations are restricted to the
    repository snapshot supplied by the application.
    """

    def __init__(
        self,
        github_client,
        issue,
        repository_context,
        source_cache=None,
        initial_source_files=None
    ):

        # Reuse the existing GitHub API client.
        self.github = github_client

        # Store repository identity.
        self.owner = issue["owner"]
        self.repo = issue["repository"]

        # Pin every source request to the same commit.
        self.commit_sha = (
            repository_context["commit_sha"]
        )

        self.default_branch = (
            repository_context["default_branch"]
        )

        # Create an explicit allowlist of paths.
        #
        # The agent cannot request arbitrary files
        # outside the eligible repository snapshot.
        self.allowed_files = {
            file["path"]: file
            for file in repository_context["files"]
        }

        # Reuse files downloaded during indexing.
        self.source_cache = (
            source_cache
            if source_cache is not None
            else {}
        )

        # Track source files available to the final
        # structured fix-generation pipeline.
        self.collected_files = {}

        # Track the unique source context size.
        self.total_chars = 0

        # Include files selected by Day 3 retrieval.
        for file in initial_source_files or []:

            self._collect_file(
                path=file["path"],
                content=file["content"],
                reason=file.get(
                    "reason",
                    "Initial hybrid retrieval"
                )
            )

    def _collect_file(
        self,
        path,
        content,
        reason
    ):
        """
        Internal helper that enforces source budgets.
        """

        # Reject files outside the allowlist.
        if path not in self.allowed_files:

            raise ValueError(
                f"Unauthorized source path: {path}"
            )

        # Avoid collecting the same file twice.
        if path in self.collected_files:

            return self.collected_files[path]

        # Ensure that the source is valid text.
        if not isinstance(content, str):

            raise ValueError(
                "Source content must be text"
            )

        # Validate the individual file size.
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:

            raise ValueError(
                f"File exceeds size limit: {path}"
            )

        # Enforce the total source context budget.
        if (
            self.total_chars + len(content)
            > MAX_CONTEXT_CHARS
        ):

            raise ValueError(
                "Source context budget exceeded"
            )

        # Create a standardized source record.
        record = {
            "path": path,
            "content": content,
            "reason": reason
        }

        # Store the file in investigation state.
        self.collected_files[path] = record

        # Update context usage.
        self.total_chars += len(content)

        return record

    def list_files(
        self,
        prefix="",
        limit=20
    ):
        """
        List eligible files under a path prefix.
        """

        # Restrict the result size even if the
        # function is called outside the registry.
        limit = max(1, min(limit, 50))

        # Match complete directory prefixes.
        prefix = prefix.rstrip("/")

        # Sort paths for deterministic results.
        matches = [
            path
            for path in sorted(self.allowed_files)
            if (
                not prefix
                or path == prefix
                or path.startswith(prefix + "/")
            )
        ]

        return {
            "files": matches[:limit],
            "total_matches": len(matches),
            "truncated": len(matches) > limit
        }

    def search_files(self, query):
        """
        Search repository paths using keywords.

        This searches filenames and paths,
        not the actual source-code contents.
        """

        query = query.strip().lower()

        if not query:

            raise ValueError(
                "Search query cannot be empty"
            )

        # Split the query into individual keywords.
        keywords = query.split()

        results = []

        for path in self.allowed_files:

            normalized_path = path.lower()

            # Count matching keywords.
            score = sum(
                keyword in normalized_path
                for keyword in keywords
            )

            # Keep paths containing at least
            # one matching keyword.
            if score > 0:

                results.append({
                    "path": path,
                    "score": score
                })

        # Rank by score and then alphabetically.
        results.sort(
            key=lambda item: (
                -item["score"],
                item["path"]
            )
        )

        return {
            "query": query,
            "matches": results[
                :MAX_TOOL_SEARCH_RESULTS
            ],
            "total_matches": len(results)
        }

    def read_file(self, path):
        """
        Read a permitted file at the pinned commit.
        """

        # Validate the path before any API request.
        if path not in self.allowed_files:

            raise ValueError(
                f"File is not permitted: {path}"
            )

        # The source was already provided to Gemini
        # in the initial context or a previous call.
        if path in self.collected_files:

            return {
                "path": path,
                "status": "already_available",
                "message": (
                    "This file is already present "
                    "in the investigation context."
                )
            }

        # Check the existing source cache.
        if path in self.source_cache:

            content = self.source_cache[path]

        else:

            # Download only from the pinned snapshot.
            content = self.github.get_file(
                owner=self.owner,
                repo=self.repo,
                path=path,
                ref=self.commit_sha
            )

        # Enforce the source size and context limits
        # before returning content to the LLM.
        record = self._collect_file(
            path=path,
            content=content,
            reason="Requested by repository agent"
        )

        # Cache successfully collected content.
        self.source_cache[path] = content

        return {
            "path": path,
            "status": "success",
            "content": record["content"]
        }

    def get_repository_info(self):
        """
        Return repository investigation metadata.
        """

        return {
            "repository": (
                f"{self.owner}/{self.repo}"
            ),

            "default_branch": self.default_branch,

            "commit_sha": self.commit_sha,

            "eligible_files": len(
                self.allowed_files
            ),

            "collected_files": list(
                self.collected_files.keys()
            ),

            "source_context_chars": (
                self.total_chars
            ),

            "remaining_context_chars": (
                MAX_CONTEXT_CHARS
                - self.total_chars
            )
        }

    def get_collected_files(self):
        """
        Return source files for Day 4 fix generation.

        This is an internal application method,
        not a tool exposed to Gemini.
        """

        return list(
            self.collected_files.values()
        )
