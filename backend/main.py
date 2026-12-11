import time

from github_client import GitHubClient
from repository_explorer import RepositoryExplorer
from file_selector import FileSelector
from llm_client import LLMClient
from embedding_service import EmbeddingService
from repository_indexer import RepositoryIndexer
from keyword_ranker import KeywordRanker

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
    commit_sha,
    source_cache=None
):

    # Initialize the cache when none is provided.
    if source_cache is None:
        source_cache = {}

    source_files = []
    total_chars = 0

    for file in selected_files:

        path = file["path"]

        try:

            # First check whether indexing has
            # already downloaded this source file.
            if path in source_cache:

                print(f"Cache hit: {path}")

                content = source_cache[path]

            else:

                # A lexical result may refer to a
                # file outside the semantic index.
                # Download it only when necessary.
                print(f"Downloading: {path}")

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

            print(f"Unable to retrieve {path}: {error}")
            continue

        # Validate the individual source-file size.
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            continue

        # Enforce the combined source context budget.
        if total_chars + len(content) > MAX_CONTEXT_CHARS:
            continue

        source_files.append({
            "path": path,
            "reason": file["reason"],
            "content": content
        })

        total_chars += len(content)

    print(
        "Total source context:",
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

    # Initialize the local embedding model.
    embeddings = EmbeddingService()

    # Initialize the repository indexing service.
    indexer = RepositoryIndexer(
        github_client=github,
        embedding_service=embeddings
    )

    # Reuse the existing lexical ranker.
    keyword_ranker = KeywordRanker()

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

    
    # Prioritize files before indexing.
    # For small repositories, all eligible files
    # can be indexed within our configured budget.
    ranked_candidates = keyword_ranker.rank(
        issue,
        files,
        top_k=len(files)
    )

    print("\nBuilding repository vector index...")

    # Download, chunk and embed repository source.
    index = indexer.build_index(
        owner=issue["owner"],
        repo=issue["repository"],
        files=ranked_candidates,
        commit_sha=repository_context["commit_sha"]
    )

    print(
        "Indexed files:",
        index["indexed_files"]
    )

    print(
        "Indexed chunks:",
        len(index["chunks"])
    )

    print(
        "Indexing latency:",
        round(index["latency"], 2),
        "seconds"
    )

    # Use hybrid retrieval instead of
    # keyword-only candidate retrieval.
    selected_files = selector.select_hybrid(
        issue=issue,
        comments=comments,
        files=files,
        index=index,
        embedding_service=embeddings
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
        commit_sha=repository_context["commit_sha"],

        # Reuse the source code retrieved during indexing.
        source_cache=index["source_cache"]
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
