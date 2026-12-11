import time

from github_client import GitHubClient
from repository_explorer import RepositoryExplorer
from file_selector import FileSelector
from llm_client import LLMClient

from config import (
    MAX_CONTEXT_CHARS,
    MAX_FILE_SIZE
)

from prompts import (
    CODE_FIX_SYSTEM,
    build_fix_prompt
)


def retrieve_source_files(
    github,
    issue,
    selected_files,
    commit_sha
):

    # Store the downloaded source files.
    source_files = []

    # Track the combined source-code size.
    total_chars = 0

    # Retrieve each validated file.
    for file in selected_files:

        path = file["path"]

        print(f"Retrieving: {path}")

        try:

            # Fetch the file from the same commit
            # used during repository exploration.
            content = github.get_file(
                owner=issue["owner"],
                repo=issue["repository"],
                path=path,
                ref=commit_sha
            )

        except (
            RuntimeError,
            ValueError,
            UnicodeError
        ) as error:

            # If one file cannot be retrieved,
            # continue processing the remaining files.
            print(f"Unable to retrieve {path}: {error}")
            continue

        # Verify the actual downloaded file size.
        # The earlier tree metadata is not our
        # only size validation.
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:

            print(f"Skipping oversized file: {path}")
            continue

        # Check whether adding this file would
        # exceed our total source context budget.
        if total_chars + len(content) > MAX_CONTEXT_CHARS:

            print(f"Context budget exceeded: {path}")
            continue

        # Store the path, selection explanation
        # and complete source code.
        source_files.append({
            "path": path,
            "reason": file["reason"],
            "content": content
        })

        # Update the consumed context budget.
        total_chars += len(content)

    print(
        "\nTotal source context:",
        total_chars,
        "characters"
    )

    return source_files


def main():

    # Measure the complete workflow duration.
    start_time = time.perf_counter()

    # Initialize all application services.
    github = GitHubClient()
    llm = LLMClient()

    # Inject dependencies into specialized services.
    explorer = RepositoryExplorer(github)
    selector = FileSelector(llm)

    print("=" * 55)
    print("IssueFix AI - V0.2.0")
    print("Automatic GitHub Issue Resolution Assistant")
    print("=" * 55)

    # The user now provides only one input.
    issue_url = input(
        "\nEnter GitHub issue URL: "
    ).strip()

    # STEP 1: Validate the URL and repository visibility.
    owner, repo, _ = github.parse_issue_url(issue_url)

    repository = github.get_repository(owner, repo)

    if repository.get("private"):
        raise ValueError(
            "Only public repositories are supported"
        )

    # STEP 2: Retrieve the GitHub issue.
    print("\n[1/6] Fetching issue details...")

    issue = github.get_issue(issue_url)

    print("Issue:", issue["title"])

    # STEP 3: Retrieve relevant issue discussion.
    print("\n[2/6] Fetching issue comments...")

    comments = github.get_comments(
        issue["owner"],
        issue["repository"],
        issue["number"]
    )

    print("Comments retrieved:", len(comments))

    # STEP 4: Explore the repository file tree.
    print("\n[3/6] Exploring repository...")

    repository_context = explorer.explore(
        issue["owner"],
        issue["repository"]
    )

    files = repository_context["files"]

    print(
        "Default branch:",
        repository_context["default_branch"]
    )

    print(
        "Commit SHA:",
        repository_context["commit_sha"]
    )

    print(
        "Total repository entries:",
        repository_context["total_entries"]
    )

    print("Eligible files:", len(files))

    # STEP 5: Use keyword ranking and Gemini
    # to identify relevant source files.
    print("\n[4/6] Selecting relevant files...")

    selected_files = selector.select(
        issue=issue,
        comments=comments,
        files=files
    )

    if not selected_files:

        print(
            "Unable to identify relevant source files."
        )

        # Stop rather than generate an ungrounded fix.
        return

    print("\nSelected files:")

    for file in selected_files:

        print("-", file["path"])
        print("  Reason:", file["reason"])

    # STEP 6: Download the selected source files.
    print("\n[5/6] Retrieving source code...")

    source_files = retrieve_source_files(
        github=github,
        issue=issue,
        selected_files=selected_files,
        commit_sha=repository_context["commit_sha"]
    )

    if not source_files:

        raise RuntimeError(
            "No source files could be retrieved"
        )

    # STEP 7: Construct the code-generation prompt.
    prompt = build_fix_prompt(
        issue=issue,
        comments=comments,
        source_files=source_files
    )

    # STEP 8: Make the second Gemini API call.
    print("\n[6/6] Generating proposed fix...")

    result = llm.generate(
        prompt=prompt,
        system_instruction=CODE_FIX_SYSTEM,
        temperature=0.2,
        max_output_tokens=8192
    )

    # STEP 9: Display the proposed solution.
    print("\n" + "=" * 55)
    print("PROPOSED CODE FIX")
    print("=" * 55)

    print(result["text"])

    # STEP 10: Calculate operational metrics.
    total_latency = time.perf_counter() - start_time

    print("\n" + "=" * 55)
    print("EXECUTION METRICS")
    print("=" * 55)

    print("Eligible files:", len(files))
    print("Selected files:", len(selected_files))
    print("Retrieved files:", len(source_files))
    print("Total LLM tokens:", llm.total_tokens)

    print(
        "Fix generation latency:",
        round(result["latency"], 2),
        "seconds"
    )

    print(
        "Total execution time:",
        round(total_latency, 2),
        "seconds"
    )


if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        # Allow the user to exit with Ctrl+C.
        print("\nApplication interrupted.")

    except Exception as error:

        # Prevent unhandled errors from producing
        # an unfriendly terminal traceback.
        print("\nApplication error:", error)
