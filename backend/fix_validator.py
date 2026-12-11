import re

from config import (
    MAX_FIX_FILES,
    MAX_FILE_SIZE
)


class FixValidator:

    def validate(self, response, source_files):

        # Create a lookup dictionary containing
        # only the files supplied to Gemini.
        #
        # This acts as an explicit file allowlist.
        allowed_files = {
            file["path"]: file["content"]
            for file in source_files
        }

        # Abstention responses must not contain
        # proposed source-code modifications.
        if response.status != "proposed":

            if response.changes:

                raise ValueError(
                    "Non-proposed response contains changes"
                )

            return response

        # A proposed fix must modify at least one file.
        if not response.changes:

            raise ValueError(
                "Proposed fix contains no changes"
            )

        # Enforce the maximum modification count.
        if len(response.changes) > MAX_FIX_FILES:

            raise ValueError(
                "Too many files modified"
            )

        # Track paths that have already appeared.
        seen_paths = set()

        for change in response.changes:

            path = change.path

            # Reject unknown or hallucinated paths.
            if path not in allowed_files:

                raise ValueError(
                    f"Unauthorized file modification: {path}"
                )

            # Reject duplicate modifications.
            if path in seen_paths:

                raise ValueError(
                    f"Duplicate file modification: {path}"
                )

            seen_paths.add(path)

            # For this prototype, support simple
            # repository paths without whitespace,
            # control characters or unusual quoting.
            if not re.fullmatch(
                r"[A-Za-z0-9_./-]+",
                path
            ):

                raise ValueError(
                    f"Unsupported patch path: {path}"
                )

            # Prevent absolute paths and traversal.
            if (
                path.startswith("/")
                or any(
                    part in {"", ".", "..", ".git"}
                    for part in path.split("/")
                )
            ):

                raise ValueError(
                    f"Unsafe repository path: {path}"
                )

            # Reject unexpectedly empty replacements.
            # File deletion is not supported today.
            if not change.corrected_code.strip():

                raise ValueError(
                    f"Empty corrected source: {path}"
                )

            # Reject unexpectedly large replacements.
            if len(
                change.corrected_code.encode("utf-8")
            ) > MAX_FILE_SIZE:

                raise ValueError(
                    f"Corrected file exceeds size limit: {path}"
                )

            # Reject Markdown-wrapped source code.
            if change.corrected_code.lstrip().startswith("```"):

                raise ValueError(
                    f"Markdown-wrapped source code: {path}"
                )

            # Reject files with no actual changes.
            if change.corrected_code == allowed_files[path]:

                raise ValueError(
                    f"No actual modification: {path}"
                )

        # Return the validated response.
        return response
