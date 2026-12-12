import time
import traceback

# GitHub integration services
from github_client import GitHubClient
from repository_explorer import RepositoryExplorer

# Repository retrieval and ranking services
from file_selector import FileSelector
from embedding_service import EmbeddingService
from repository_indexer import RepositoryIndexer
from keyword_ranker import KeywordRanker

# LLM integration
from llm_client import LLMClient

# Structured fix and patch generation
from fix_generator import FixGenerator
from patch_generator import PatchGenerator
from output_manager import OutputManager

# Autonomous repository investigation
from repository_tools import RepositoryTools
from tool_registry import ToolRegistry
from repository_agent import RepositoryAgent

# Application configuration
from config import (
    MAX_CONTEXT_CHARS,
    MAX_FILE_SIZE
)


def retrieve_source_files(
    github,
    issue,
    selected_files,
    commit_sha,
    source_cache=None
):
    """
    Retrieve the source files selected by the
    hybrid retrieval pipeline.

    Reuse previously downloaded source code
    whenever possible to reduce GitHub API calls.
    """

    # Initialize an empty cache if no cache
    # was provided by the repository indexer.
    if source_cache is None:
        source_cache = {}

    source_files = []
    total_chars = 0

    # Prevent duplicate source files from
    # consuming the available context budget.
    seen_paths = set()

    for file in selected_files:

        path = file["path"]

        # Skip files that have already been retrieved.
        if path in seen_paths:
            continue

        try:

            # Check whether repository indexing
            # has already downloaded this file.
            if path in source_cache:

                print(f"Cache hit: {path}")

                content = source_cache[path]

            else:

                # Download files that were not
                # included in the semantic index.
                print(f"Downloading: {path}")

                content = github.get_file(
                    owner=issue["owner"],
                    repo=issue["repository"],
                    path=path,

                    # Retrieve the exact repository
                    # version used during indexing.
                    ref=commit_sha
                )

                # Cache the downloaded source code.
                source_cache[path] = content

        except (
            RuntimeError,
            ValueError,
            UnicodeError
        ) as error:

            # Skip unreadable files instead of
            # terminating the entire workflow.
            print(
                f"Unable to retrieve {path}: {error}"
            )

            continue

        # Skip empty or invalid source content.
        if not isinstance(content, str) or not content.strip():

            print(f"Skipping empty or invalid file: {path}")

            continue

        # Enforce the maximum individual file size.
        file_size = len(content.encode("utf-8"))

        if file_size > MAX_FILE_SIZE:

            print(f"Skipping oversized file: {path}")

            continue

        # Enforce the combined source context budget.
        if total_chars + len(content) > MAX_CONTEXT_CHARS:

            print(
                f"Skipping {path}: "
                "Context budget exceeded"
            )

            continue

        # Store the source code and selection metadata.
        source_files.append({
            "path": path,

            # Use get() to avoid KeyError if the
            # selection reason is not available.
            "reason": file.get(
                "reason",
                "Selected by hybrid retrieval"
            ),

            "content": content
        })

        # Update the context usage.
        total_chars += len(content)

        # Mark the file as successfully retrieved.
        seen_paths.add(path)

    print(
        "\nTotal source context:",
        total_chars,
        "characters"
    )

    print(
        "Successfully retrieved files:",
        len(source_files)
    )

    return source_files


def main():
    """
    Main orchestration pipeline for IssueFix AI V0.4.0.

    Workflow:

    1. Retrieve GitHub issue.
    2. Retrieve issue comments.
    3. Explore repository.
    4. Index and select relevant files.
    5. Retrieve source code.
    6. Generate structured fix and Git patch.
    """

    print("=" * 60)
    print("IssueFix AI - V0.4.0")
    print("Automatic GitHub Issue Resolution Assistant")
    print("Structured Code Fix and Git Patch Generation")
    print("=" * 60)

    # The user only needs to provide an issue URL.
    issue_url = input(
        "\nEnter GitHub issue URL: "
    ).strip()

    # Validate that the input is not empty.
    if not issue_url:

        raise ValueError(
            "GitHub issue URL cannot be empty"
        )

    # Start measuring workflow latency after input
    # so that user typing time is not included.
    start_time = time.perf_counter()

    # Initialize the GitHub API client.
    github = GitHubClient()

    # Extract repository information from the URL.
    owner, repo, _ = github.parse_issue_url(issue_url)

    # Retrieve repository metadata.
    repository = github.get_repository(owner, repo)

    # Restrict this prototype to public repositories.
    # Source code will be transmitted to Gemini.
    if repository.get("private"):

        raise ValueError(
            "Only public repositories are supported"
        )

    # Initialize the LLM client after validation.
    llm = LLMClient()

    # Initialize repository exploration services.
    explorer = RepositoryExplorer(github)

    selector = FileSelector(llm)

    keyword_ranker = KeywordRanker()

    # Initialize Day 4 services.
    fix_generator = FixGenerator(llm)

    patch_generator = PatchGenerator()

    output_manager = OutputManager()

    # =============================================
    # STEP 1: FETCH GITHUB ISSUE
    # =============================================

    print("\n[1/6] Fetching issue details...")

    issue = github.get_issue(issue_url)

    print("Repository:", f"{owner}/{repo}")
    print("Issue number:", issue["number"])
    print("Issue title:", issue["title"])
    print("Issue state:", issue["state"])

    # =============================================
    # STEP 2: FETCH ISSUE COMMENTS
    # =============================================

    print("\n[2/6] Fetching issue comments...")

    # Comments may contain reproduction steps,
    # additional context and developer discussions.
    comments = github.get_comments(
        issue["owner"],
        issue["repository"],
        issue["number"]
    )

    print("Comments retrieved:", len(comments))

    # =============================================
    # STEP 3: EXPLORE REPOSITORY
    # =============================================

    print("\n[3/6] Exploring repository...")

    # Retrieve the repository snapshot and
    # filter out unsupported source files.
    repository_context = explorer.explore(
        issue["owner"],
        issue["repository"]
    )

    files = repository_context["files"]

    # Store the commit SHA once and reuse it
    # throughout the complete workflow.
    commit_sha = repository_context["commit_sha"]

    print(
        "Default branch:",
        repository_context["default_branch"]
    )

    print("Commit SHA:", commit_sha)

    print(
        "Total repository entries:",
        repository_context["total_entries"]
    )

    print("Eligible files:", len(files))

    # GitHub may truncate very large repository trees.
    # In that case, retrieval coverage is incomplete.
    if repository_context.get("truncated", False):

        print(
            "WARNING: Repository tree is truncated. "
            "Some source files may not be available."
        )

    # Stop before indexing an empty repository.
    if not files:

        print("No eligible source files found.")

        return

    # =============================================
    # STEP 4: INDEX AND SELECT RELEVANT FILES
    # =============================================

    print("\n[4/6] Indexing and selecting relevant files...")

    # Load the embedding model only after confirming
    # that the repository contains eligible files.
    print("\nInitializing embedding model...")

    embeddings = EmbeddingService()

    # Inject the GitHub client and embedding service
    # into the repository indexing service.
    indexer = RepositoryIndexer(
        github_client=github,
        embedding_service=embeddings
    )

    # Rank files using lexical relevance before
    # building the semantic index.
    ranked_candidates = keyword_ranker.rank(
        issue,
        files,
        top_k=len(files)
    )

    print("\nBuilding repository vector index...")

    # Download, chunk and embed repository source.
    # The indexer should enforce its own indexing budget.
    index = indexer.build_index(
        owner=issue["owner"],
        repo=issue["repository"],
        files=ranked_candidates,
        commit_sha=commit_sha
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

    # Avoid calling semantic retrieval when there
    # are no indexed chunks to search.
    if len(index["chunks"]) == 0:

        print(
            "No source chunks were indexed. "
            "Unable to perform hybrid retrieval."
        )

        return

    # Measure file selection latency separately.
    selection_start = time.perf_counter()

    # Use lexical and semantic retrieval together
    # to identify relevant source files.
    selected_files = selector.select_hybrid(
        issue=issue,
        comments=comments,
        files=files,
        index=index,
        embedding_service=embeddings
    )

    selection_latency = (
        time.perf_counter() - selection_start
    )

    # Do not generate an ungrounded code fix.
    if not selected_files:

        print(
            "Unable to identify relevant source files."
        )

        return

    # Create an allowlist from the repository explorer.
    # This prevents hallucinated selection paths from
    # being downloaded through the GitHub API.
    eligible_paths = {
        file["path"] for file in files
    }

    selected_files = [
        file
        for file in selected_files
        if file["path"] in eligible_paths
    ]

    if not selected_files:

        print("No valid source files were selected.")

        return

    print("\nSelected files:")

    for position, file in enumerate(
        selected_files,
        start=1
    ):

        print(f"{position}. {file['path']}")

        print(
            "   Reason:",
            file.get("reason", "Not provided")
        )

    # =============================================
    # STEP 5: RETRIEVE SOURCE CODE
    # =============================================

    print("\n[5/6] Retrieving source code...")

    retrieval_start = time.perf_counter()

    # Reuse the source cache created during indexing
    # to avoid downloading the same files again.
    source_files = retrieve_source_files(
        github=github,
        issue=issue,
        selected_files=selected_files,
        commit_sha=commit_sha,
        source_cache=index.get("source_cache", {})
    )

    retrieval_latency = (
        time.perf_counter() - retrieval_start
    )

    # Stop if no usable source code was retrieved.
    if not source_files:

        print("No source files available.")

        return

    
    # =============================================
    # STEP 6: AGENTIC REPOSITORY INVESTIGATION
    # =============================================

    print(
        "\n[6/7] Starting agentic "
        "repository investigation..."
    )

    # Record how many files were initially
    # selected by the hybrid retrieval pipeline.
    initial_file_count = len(source_files)

    # Initialize read-only repository tools.
    #
    # The tools receive the exact repository
    # snapshot and existing source cache.
    repository_tools = RepositoryTools(
        github_client=github,
        issue=issue,
        repository_context=repository_context,
        source_cache=index.get(
            "source_cache",
            {}
        ),
        initial_source_files=source_files
    )

    # Register only explicitly permitted tools.
    tool_registry = ToolRegistry(
        repository_tools
    )

    # Initialize the investigation agent.
    agent = RepositoryAgent(
        tool_registry
    )

    # Allow Gemini to investigate the repository
    # and request additional relevant files.
    agent_result = agent.investigate(
        issue=issue,
        comments=comments,
        initial_source_files=source_files,
        repository_context=repository_context
    )

    # Replace the original source context with
    # the complete context collected by the agent.
    source_files = (
        repository_tools.get_collected_files()
    )

    # Calculate how many additional files
    # were discovered during investigation.
    additional_files = (
        len(source_files) - initial_file_count
    )

    print("\n" + "=" * 60)
    print("AGENT INVESTIGATION RESULTS")
    print("=" * 60)

    print(
        "Termination reason:",
        agent_result["termination_reason"]
    )

    print(
        "Agent rounds:",
        agent_result["rounds"]
    )

    print(
        "Tool calls:",
        agent_result["tool_calls"]
    )

    print(
        "Initial source files:",
        initial_file_count
    )

    print(
        "Additional files discovered:",
        additional_files
    )

    print(
        "Final source context files:",
        len(source_files)
    )

    print(
        "Agent tokens:",
        agent_result["total_tokens"]
    )

    print(
        "Agent latency:",
        round(agent_result["latency"], 2),
        "seconds"
    )

    print("\nInvestigation summary:")
    print(agent_result["summary"])

    # Display the complete source context.
    print("\nFiles available for fix generation:")

    for file in source_files:

        print("-", file["path"])

    # Never generate a fix without source evidence.
    if not source_files:

        print("No source context available.")

        return

    # =============================================
    # STEP 7: GENERATE STRUCTURED CODE FIX
    # =============================================

    print(
        "\n[7/7] Generating structured code fix..."
    )


    # FixGenerator performs:
    #
    # 1. Prompt construction
    # 2. Gemini structured output generation
    # 3. Pydantic schema validation
    # 4. Application-level validation
    fix_result = fix_generator.generate(
        issue=issue,
        comments=comments,
        source_files=source_files,
        commit_sha=commit_sha
    )

    # Extract the validated Pydantic object.
    response = fix_result["response"]

    # =============================================
    # DISPLAY STRUCTURED ISSUE ANALYSIS
    # =============================================

    print("\n" + "=" * 60)
    print("STRUCTURED ISSUE ANALYSIS")
    print("=" * 60)

    print("\nStatus:", response.status)

    print("\nIssue summary:")
    print(response.issue_summary)

    print("\nProbable root cause:")
    print(response.root_cause)

    # Display the proposed file modifications.
    print("\nProposed modifications:")

    if response.changes:

        for position, change in enumerate(
            response.changes,
            start=1
        ):

            print(f"\n{position}. {change.path}")
            print(f"Reason: {change.explanation}")

    else:

        print("No modifications proposed.")

    # =============================================
    # GENERATE DETERMINISTIC GIT PATCH
    # =============================================

    # The patch generator compares original and
    # corrected source code using difflib.
    #
    # Gemini does not calculate the diff itself.
    patch = patch_generator.generate_patch(
        response=response,
        source_files=source_files
    )

    # Calculate additions, deletions and changed files.
    statistics = patch_generator.calculate_statistics(
        patch
    )

    if patch:

        print("\n" + "=" * 60)
        print("GENERATED GIT PATCH")
        print("=" * 60)

        print(patch)

    else:

        # Abstention and no-change responses
        # should not produce a patch.
        print("\nNo patch generated.")

    # =============================================
    # DISPLAY SUGGESTED TESTS
    # =============================================

    print("\nSuggested tests (not executed):")

    if response.suggested_tests:

        for position, test in enumerate(
            response.suggested_tests,
            start=1
        ):

            print(f"{position}. {test}")

    else:

        print("No tests suggested.")

    # =============================================
    # DISPLAY LIMITATIONS
    # =============================================

    print("\nLimitations:")

    if response.limitations:

        for limitation in response.limitations:

            print(f"- {limitation}")

    else:

        print("No additional limitations reported.")

    # =============================================
    # COLLECT EXECUTION METRICS
    # =============================================

    # Measure the analysis duration before saving
    # the generated artifacts.
    analysis_latency = (
        time.perf_counter() - start_time
    )

    # Combine LLM metrics, retrieval metrics,
    # repository metadata and patch statistics.
    metrics = {

        # Metrics returned by FixGenerator.
        **fix_result["metrics"],

        # Deterministic patch statistics.
        **statistics,

        # Repository metrics.
        "eligible_files": len(files),
        "indexed_files": index["indexed_files"],
        "indexed_chunks": len(index["chunks"]),
        "selected_files": len(selected_files),
        "retrieved_files": len(source_files),

        # Retrieval performance.
        "indexing_latency": round(
            index["latency"], 4
        ),

        "selection_latency": round(
            selection_latency, 4
        ),

        "retrieval_latency": round(
            retrieval_latency, 4
        ),

        # Total source context provided to the LLM.
        "source_context_chars": sum(
            len(file["content"])
            for file in source_files
        ),

        # The original LLM client tracks file selection
        # and structured fix generation.
        #
        # The agent uses a separate Gemini client,
        # so its token usage must be added explicitly.
        "session_total_tokens": (
            llm.total_tokens
            + agent_result["total_tokens"]
        ),

        # Analysis time excludes artifact persistence.
        "analysis_latency": round(
            analysis_latency, 4
        ),

        # Functional validation is a Day 6 feature.
        "functional_tests_executed": False,

        # Git compatibility must be checked separately.
        "patch_compatibility_verified": False,

        # =====================================
        # Agent investigation metrics
        # =====================================

        "initial_source_files": initial_file_count,

        "additional_files_discovered": (
            additional_files
        ),

        "agent_rounds": agent_result["rounds"],

        "agent_tool_calls": (
            agent_result["tool_calls"]
        ),

        "agent_tokens": (
            agent_result["total_tokens"]
        ),

        "agent_latency": round(
            agent_result["latency"],
            4
        ),

        "agent_termination_reason": (
            agent_result["termination_reason"]
        ),

        "agent_tool_history": (
            agent_result["tool_history"]
        ),
    }

    # =============================================
    # SAVE GENERATED ARTIFACTS
    # =============================================

    # Persist the structured JSON response,
    # Git patch and execution metrics.
    artifacts = output_manager.save(
        issue=issue,
        commit_sha=commit_sha,
        response=response,
        patch=patch,
        metrics=metrics
    )

    # Measure the complete execution time,
    # including artifact persistence.
    total_latency = (
        time.perf_counter() - start_time
    )

    # =============================================
    # DISPLAY EXECUTION METRICS
    # =============================================

    print("\n" + "=" * 60)
    print("EXECUTION METRICS")
    print("=" * 60)

    print(
        "Eligible files:",
        metrics["eligible_files"]
    )

    print(
        "Indexed files:",
        metrics["indexed_files"]
    )

    print(
        "Indexed chunks:",
        metrics["indexed_chunks"]
    )

    print(
        "Selected files:",
        metrics["selected_files"]
    )

    print(
        "Retrieved files:",
        metrics["retrieved_files"]
    )

    print(
        "Files changed:",
        statistics["files_changed"]
    )

    print(
        "Lines added:",
        statistics["additions"]
    )

    print(
        "Lines removed:",
        statistics["deletions"]
    )

    print("\nTOKEN USAGE")

    print(
        "Fix generation input tokens:",
        metrics["input_tokens"]
    )

    print(
        "Fix generation output tokens:",
        metrics["output_tokens"]
    )

    print(
        "Fix generation total tokens:",
        metrics["total_tokens"]
    )

    print(
        "Session total tokens:",
        metrics["session_total_tokens"]
    )

    print("\nPERFORMANCE")

    print(
        "Indexing latency:",
        round(metrics["indexing_latency"], 2),
        "seconds"
    )

    print(
        "File selection latency:",
        round(selection_latency, 2),
        "seconds"
    )

    print(
        "Source retrieval latency:",
        round(retrieval_latency, 2),
        "seconds"
    )

    print(
        "Fix generation latency:",
        round(metrics["latency"], 2),
        "seconds"
    )

    print(
        "Total execution time:",
        round(total_latency, 2),
        "seconds"
    )

    # =============================================
    # DISPLAY GENERATED ARTIFACT LOCATIONS
    # =============================================

    print("\n" + "=" * 60)
    print("GENERATED OUTPUT FILES")
    print("=" * 60)

    for name, path in artifacts.items():

        if path:

            print(f"{name}: {path}")

    # =============================================
    # FINAL APPLICATION STATUS
    # =============================================

    print("\n" + "=" * 60)

    if response.status == "proposed":

        print("Code fix successfully generated.")

        print(
            "WARNING: Patch applicability and functional "
            "correctness have not been verified."
        )

    elif response.status == "insufficient_context":

        print(
            "Analysis completed with insufficient context."
        )

    elif response.status == "no_change_needed":

        print(
            "Analysis completed. "
            "No code changes recommended."
        )

    print("IssueFix AI - V0.5.0")

    print("=" * 60)


# Python application entry point.
if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        # Gracefully handle Ctrl+C.
        print("\nApplication interrupted.")

    except Exception as error:

        # Display a readable error message.
        print("\nApplication error:", error)

        # Display the complete traceback during
        # development to identify the exact file
        # and line responsible for the error.
        traceback.print_exc()

        # Return a nonzero exit status on failure.
        raise SystemExit(1)
