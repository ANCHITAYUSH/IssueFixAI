
import json

from datetime import datetime, timezone

from config import OUTPUT_DIR


class OutputManager:

    def save(
        self,
        issue,
        commit_sha,
        response,
        patch,
        metrics
    ):

        # Generate a filesystem-friendly UTC timestamp.
        timestamp = datetime.now(
            timezone.utc
        ).strftime(
            "%Y%m%dT%H%M%S_%fZ"
        )

        # Use GitHub repository identity rather than
        # an untrusted issue title as the folder name.
        repository_name = (
            f"{issue['owner']}_"
            f"{issue['repository']}"
        )

        # Build the output directory.
        directory = (
            OUTPUT_DIR
            / repository_name
            / f"issue-{issue['number']}"
            / timestamp
        )

        # Create the directory and its parents.
        directory.mkdir(
            parents=True,
            exist_ok=False
        )

        # Include repository provenance in the report.
        report = {
            "repository": (
                f"{issue['owner']}/"
                f"{issue['repository']}"
            ),
            "issue_number": issue["number"],
            "issue_url": issue["url"],
            "commit_sha": commit_sha,

            # Make the verification status explicit.
            "functional_tests_executed": False,

            # Convert Pydantic object to dictionary.
            "fix": response.model_dump()
        }

        # Save the structured response.
        response_path = directory / "fix_response.json"

        response_path.write_text(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        # Save the patch only if changes exist.
        patch_path = None

        if patch:

            patch_path = directory / "fix.patch"

            # Write bytes to avoid automatic newline
            # conversion on Windows.
            patch_path.write_bytes(
                patch.encode("utf-8")
            )

        # Save token usage and patch statistics.
        metrics_path = directory / "metrics.json"

        metrics_path.write_text(
            json.dumps(
                metrics,
                indent=2
            ),
            encoding="utf-8"
        )

        # Return generated artifact locations.
        return {
            "directory": str(directory),
            "response": str(response_path),
            "patch": (
                str(patch_path)
                if patch_path
                else None
            ),
            "metrics": str(metrics_path)
        }
