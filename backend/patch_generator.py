import difflib

from config import DIFF_CONTEXT_LINES


class PatchGenerator:

    def generate_file_patch(
        self,
        path,
        original_code,
        corrected_code
    ):

        # Avoid generating a patch for identical files.
        if original_code == corrected_code:
            return ""

        # Split source code into individual lines.
        #
        # keepends=True preserves line endings,
        # which are important for Git patch formatting.
        original_lines = original_code.splitlines(
            keepends=True
        )

        corrected_lines = corrected_code.splitlines(
            keepends=True
        )

        # Generate a standardized unified diff.
        diff_lines = difflib.unified_diff(
            original_lines,
            corrected_lines,

            # Git convention for original files.
            fromfile=f"a/{path}",

            # Git convention for modified files.
            tofile=f"b/{path}",

            # Number of surrounding context lines.
            n=DIFF_CONTEXT_LINES,

            lineterm="\n"
        )

        # Collect the generated diff.
        formatted_lines = []

        for line in diff_lines:

            # Git uses a special marker when a source
            # file does not end with a newline.
            if not line.endswith("\n"):

                formatted_lines.append(line + "\n")

                formatted_lines.append(
                    "\\ No newline at end of file\n"
                )

            else:

                formatted_lines.append(line)

        patch_body = "".join(formatted_lines)

        if not patch_body:
            return ""

        # Add the conventional Git diff header.
        return (
            f"diff --git a/{path} b/{path}\n"
            + patch_body
        )

    def generate_patch(self, response, source_files):

        # Abstention responses do not produce patches.
        if response.status != "proposed":
            return ""

        # Map every original source file to its content.
        original_files = {
            file["path"]: file["content"]
            for file in source_files
        }

        patches = []

        # Generate a separate diff for each modification.
        for change in response.changes:

            original_code = original_files[change.path]

            patch = self.generate_file_patch(
                path=change.path,
                original_code=original_code,
                corrected_code=change.corrected_code
            )

            if patch:

                patches.append(patch)

        # Combine all file modifications into
        # a single multi-file Git patch.
        return "".join(patches)

    def calculate_statistics(self, patch):

        # Track added and removed source-code lines.
        additions = 0
        deletions = 0
        files_changed = 0

        for line in patch.split("\n"):

            # Count file headers.
            if line.startswith("diff --git "):

                files_changed += 1

            # Ignore the file headers when counting
            # added and removed source lines.
            elif line.startswith(("+++", "---")):

                continue

            elif line.startswith("+"):

                additions += 1

            elif line.startswith("-"):

                deletions += 1

        return {
            "files_changed": files_changed,
            "additions": additions,
            "deletions": deletions
        }
