
import time

from github_client import GitHubClient

from repository_explorer import RepositoryExplorer

from repository_indexer import RepositoryIndexer

from embedding_service import EmbeddingService

from keyword_ranker import KeywordRanker

from file_selector import FileSelector

from llm_client import LLMClient

from fix_generator import FixGenerator

from patch_generator import PatchGenerator

from repository_tools import RepositoryTools

from tool_registry import ToolRegistry

from repository_agent import RepositoryAgent

from config import (
    MAX_CONTEXT_CHARS,
    MAX_FILE_SIZE
)

from exceptions.app_exception import AppException


class IssueService:
    """
    Orchestrate the complete IssueFix AI pipeline.

    This service can be called by synchronous APIs
    or background workers.
    """

    def retrieve_source_files(
        self,
        github,
        issue,
        selected_files,
        commit_sha,
        source_cache
    ):
        """
        Retrieve selected source files while
        enforcing context limits.
        """

        sources = []

        seen = set()

        total = 0

        for file in selected_files:

            path = file["path"]

            # Prevent duplicate file retrieval.
            if path in seen:

                continue

            seen.add(path)

            try:

                # Reuse source from the embedding index.
                if path in source_cache:

                    content = source_cache[path]

                else:

                    # Fetch the file at the pinned commit.
                    content = github.get_file(

                        issue["owner"],

                        issue["repository"],

                        path,

                        ref=commit_sha
                    )

            except (
                RuntimeError,
                ValueError,
                UnicodeError
            ):

                # Skip files that cannot be retrieved
                # or decoded.
                continue

            # Reject empty or invalid source content.
            if (
                not isinstance(content, str)
                or not content.strip()
            ):

                continue

            # Enforce the individual file-size limit.
            if (
                len(content.encode("utf-8"))
                > MAX_FILE_SIZE
            ):

                continue

            # Enforce the total LLM context limit.
            if (
                total + len(content)
                > MAX_CONTEXT_CHARS
            ):

                continue

            # Store the selected source file.
            sources.append({

                "path": path,

                "content": content,

                "reason": file.get(
                    "reason",
                    "Retrieved source"
                )
            })

            total += len(content)

        return sources

    def analyze_issue(
        self,
        issue_url,
        use_agent=True,
        progress_callback=None
    ):
        """
        Execute the complete AI analysis pipeline.

        progress_callback is optional so this
        service also supports synchronous execution.
        """

        start = time.perf_counter()

        def emit(
            stage,
            progress,
            message
        ):
            """
            Send progress information to the caller.
            """

            if progress_callback is not None:

                progress_callback(
                    stage,
                    progress,
                    message
                )

        # ======================================
        # STAGE 1: VALIDATE REPOSITORY
        # ======================================

        emit(
            "validating",
            5,
            "Validating repository"
        )

        github = GitHubClient()

        try:

            owner, repo, number = (
                github.parse_issue_url(issue_url)
            )

        except ValueError as error:

            raise AppException(
                400,
                "INVALID_ISSUE_URL",
                "Invalid GitHub URL",
                "Enter a public GitHub issue URL."
            ) from error

        # Restrict analysis to public repositories.
        repository = github.get_repository(
            owner,
            repo
        )

        if repository.get("private"):

            raise AppException(
                403,
                "PRIVATE_REPOSITORY",
                "Private repository",
                "Only public repositories are supported."
            )

        # ======================================
        # STAGE 2: FETCH ISSUE
        # ======================================

        emit(
            "fetching",
            10,
            "Fetching issue and comments"
        )

        # Retrieve GitHub issue information.
        issue = github.get_issue(issue_url)

        # Retrieve issue discussion.
        comments = github.get_comments(
            owner,
            repo,
            number
        )

        # ======================================
        # STAGE 3: EXPLORE REPOSITORY
        # ======================================

        emit(
            "exploring",
            20,
            "Exploring repository"
        )

        explorer = RepositoryExplorer(github)

        context = explorer.explore(
            owner,
            repo
        )

        # Retrieve eligible files.
        files = context["files"]

        # Pin all source retrieval to this commit.
        sha = context["commit_sha"]

        if not files:

            raise AppException(
                422,
                "NO_SOURCE",
                "No eligible source files",
                "The repository contains no "
                "supported source files."
            )

        # Initialize the shared LLM client.
        llm = LLMClient()

        # ======================================
        # STAGE 4: GENERATE EMBEDDINGS
        # ======================================

        emit(
            "indexing",
            35,
            "Generating embeddings"
        )

        # Load the local embedding model.
        embeddings = EmbeddingService()

        # Rank files before indexing.
        keyword_ranker = KeywordRanker()

        ranked = keyword_ranker.rank(
            issue,
            files,
            top_k=len(files)
        )

        # Build the repository vector index.
        indexer = RepositoryIndexer(
            github,
            embeddings
        )

        index = indexer.build_index(

            owner=owner,

            repo=repo,

            files=ranked,

            commit_sha=sha
        )

        # ======================================
        # STAGE 5: HYBRID FILE RETRIEVAL
        # ======================================

        emit(
            "retrieving",
            50,
            "Selecting relevant files"
        )

        selection_start = time.perf_counter()

        selector = FileSelector(llm)

        selected = selector.select_hybrid(

            issue=issue,

            comments=comments,

            files=files,

            index=index,

            embedding_service=embeddings
        )

        selection_latency = (
            time.perf_counter()
            - selection_start
        )

        # Build an allowlist of valid source paths.
        allowed = {
            file["path"]
            for file in files
        }

        # Reject hallucinated file paths.
        selected = [
            file
            for file in selected
            if file["path"] in allowed
        ]

        # ======================================
        # STAGE 6: READ SELECTED SOURCE
        # ======================================

        emit(
            "reading_files",
            60,
            "Reading selected source"
        )

        sources = self.retrieve_source_files(

            github=github,

            issue=issue,

            selected_files=selected,

            commit_sha=sha,

            source_cache=index["source_cache"]
        )

        if not sources:

            raise AppException(
                422,
                "INSUFFICIENT_CONTEXT",
                "Insufficient source context",
                "No relevant source could be retrieved."
            )

        initial = len(sources)

        # Default agent metrics when disabled.
        agent = {
            "summary": "",
            "termination_reason": "disabled",
            "rounds": 0,
            "tool_calls": 0,
            "tool_history": [],
            "total_tokens": 0,
            "latency": 0
        }

        # ======================================
        # STAGE 7: AGENTIC INVESTIGATION
        # ======================================

        if use_agent:

            emit(
                "investigating",
                70,
                "Investigating repository dependencies"
            )

            # Initialize read-only repository tools.
            tools = RepositoryTools(

                github_client=github,

                issue=issue,

                repository_context=context,

                source_cache=index["source_cache"],

                initial_source_files=sources
            )

            # Register available agent tools.
            registry = ToolRegistry(tools)

            # Create the repository agent.
            repository_agent = RepositoryAgent(
                registry
            )

            # Execute controlled investigation.
            agent = repository_agent.investigate(

                issue=issue,

                comments=comments,

                initial_source_files=sources,

                repository_context=context
            )

            # Retrieve all source files collected
            # during agent investigation.
            sources = tools.get_collected_files()

        # ======================================
        # STAGE 8: GENERATE STRUCTURED FIX
        # ======================================

        emit(
            "generating",
            85,
            "Generating structured fix"
        )

        fix_generator = FixGenerator(llm)

        fix = fix_generator.generate(

            issue=issue,

            comments=comments,

            source_files=sources,

            commit_sha=sha
        )

        response = fix["response"]

        # ======================================
        # STAGE 9: GENERATE GIT PATCH
        # ======================================

        emit(
            "patching",
            95,
            "Generating Git patch"
        )

        generator = PatchGenerator()

        patch = generator.generate_patch(

            response=response,

            source_files=sources
        )

        statistics = (
            generator.calculate_statistics(patch)
        )

        # ======================================
        # STAGE 10: COLLECT METRICS
        # ======================================

        metrics = {

            # Include structured fix metrics.
            **fix["metrics"],

            # Include patch statistics.
            **statistics,

            "eligible_files": len(files),

            "indexed_files": index["indexed_files"],

            "indexed_chunks": len(index["chunks"]),

            "initial_source_files": initial,

            "retrieved_files": len(sources),

            "additional_files_discovered": (
                len(sources) - initial
            ),

            "indexing_latency": index["latency"],

            "selection_latency": selection_latency,

            "agent_rounds": agent["rounds"],

            "agent_tool_calls": agent["tool_calls"],

            "agent_tokens": agent["total_tokens"],

            "agent_latency": agent["latency"],

            "session_total_tokens": (
                llm.total_tokens
                + agent["total_tokens"]
            ),

            "analysis_latency": (
                time.perf_counter() - start
            ),

            # Functional validation is not
            # implemented in this phase.
            "functional_tests_executed": False,

            "patch_compatibility_verified": False,

            "fix_verified": False
        }

        # Return the complete analysis result.
        # The JobManager marks progress as 100%.
        return {

            "status": "completed",

            "repository": f"{owner}/{repo}",

            "issue_number": number,

            "issue_url": issue_url,

            "commit_sha": sha,

            "selected_files": [
                file["path"]
                for file in sources
            ],

            "fix": response.model_dump(
                mode="json"
            ),

            "patch": patch,

            "agent": agent,

            "metrics": metrics,

            "functional_tests_executed": False,

            "fix_verified": False
        }
