
import time

# GitHub integration.
from github_client import GitHubClient
from repository_explorer import RepositoryExplorer

# Semantic retrieval and hybrid search.
from embedding_service import EmbeddingService
from repository_indexer import RepositoryIndexer
from keyword_ranker import KeywordRanker
from file_selector import FileSelector

# LLM integration.
from llm_client import LLMClient

# Agentic repository investigation.
from repository_tools import RepositoryTools
from tool_registry import ToolRegistry
from repository_agent import RepositoryAgent

# Structured fix and patch generation.
from fix_generator import FixGenerator
from patch_generator import PatchGenerator

# Existing application limits.
from config import (
    MAX_CONTEXT_CHARS,
    MAX_FILE_SIZE
)


class IssueService:

    def retrieve_source_files(
        self,
        github,
        issue,
        selected_files,
        commit_sha,
        source_cache
    ):
        """
        Retrieve the selected source files from
        the exact repository commit.

        Reuse cached source code whenever possible.
        """

        source_files = []

        total_chars = 0

        visited_paths = set()

        for selected_file in selected_files:

            path = selected_file["path"]

            # Avoid retrieving the same file twice.
            if path in visited_paths:
                continue

            visited_paths.add(path)

            try:

                # Prefer previously indexed content.
                if path in source_cache:

                    content = source_cache[path]

                else:

                    # Retrieve content from the
                    # exact commit used for analysis.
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
            ):

                # Skip files that cannot be retrieved.
                continue

            # Reject empty or invalid source content.
            if not isinstance(content, str):
                continue

            if not content.strip():
                continue

            # Enforce the maximum file size.
            if len(content.encode("utf-8")) > MAX_FILE_SIZE:
                continue

            # Enforce the total LLM context budget.
            if total_chars + len(content) > MAX_CONTEXT_CHARS:
                continue

            source_files.append({
                "path": path,
                "content": content,
                "reason": selected_file.get(
                    "reason",
                    ""
                )
            })

            total_chars += len(content)

        return source_files

    def analyze_issue(
        self,
        issue_url: str,
        use_agent: bool = True
    ):
        """
        Execute the complete IssueFix AI pipeline.

        This method replaces terminal input/output
        with function parameters and return values.
        """

        start_time = time.perf_counter()

        # Create fresh request-specific clients.
        # This prevents token counters and agent
        # state from being shared between requests.
        github = GitHubClient()

        llm = LLMClient()

        explorer = RepositoryExplorer(github)

        keyword_ranker = KeywordRanker()

        selector = FileSelector(llm)

        fix_generator = FixGenerator(llm)

        patch_generator = PatchGenerator()

        # =====================================
        # STEP 1: VALIDATE THE REPOSITORY
        # =====================================

        owner, repo, issue_number = (
            github.parse_issue_url(issue_url)
        )

        repository = github.get_repository(
            owner,
            repo
        )

        # Only public repositories are supported.
        if repository.get("private"):

            raise ValueError(
                "Private repositories are not supported"
            )

        # =====================================
        # STEP 2: FETCH THE GITHUB ISSUE
        # =====================================

        issue = github.get_issue(issue_url)

        comments = github.get_comments(
            owner,
            repo,
            issue_number
        )

        # =====================================
        # STEP 3: EXPLORE THE REPOSITORY
        # =====================================

        repository_context = explorer.explore(
            owner,
            repo
        )

        files = repository_context["files"]

        commit_sha = repository_context[
            "commit_sha"
        ]

        if not files:

            raise ValueError(
                "No supported source files found"
            )

        # =====================================
        # STEP 4: BUILD THE SEMANTIC INDEX
        # =====================================

        embedding_service = EmbeddingService()

        indexer = RepositoryIndexer(
            github,
            embedding_service
        )

        # Rank candidate files using keywords.
        ranked_files = keyword_ranker.rank(
            issue,
            files,
            top_k=len(files)
        )

        # Generate embeddings for source chunks.
        index = indexer.build_index(
            owner=owner,
            repo=repo,
            files=ranked_files,
            commit_sha=commit_sha
        )

        # =====================================
        # STEP 5: HYBRID FILE SELECTION
        # =====================================

        selection_start = time.perf_counter()

        selected_files = selector.select_hybrid(
            issue=issue,
            comments=comments,
            files=files,
            index=index,
            embedding_service=embedding_service
        )

        selection_latency = (
            time.perf_counter() - selection_start
        )

        # Ensure every selected file exists in
        # the repository's approved file list.
        allowed_paths = {
            file["path"]
            for file in files
        }

        selected_files = [
            file
            for file in selected_files
            if file["path"] in allowed_paths
        ]

        if not selected_files:

            raise ValueError(
                "No relevant source files identified"
            )

        # =====================================
        # STEP 6: RETRIEVE SOURCE CODE
        # =====================================

        source_files = self.retrieve_source_files(
            github=github,
            issue=issue,
            selected_files=selected_files,
            commit_sha=commit_sha,
            source_cache=index["source_cache"]
        )

        if not source_files:

            raise ValueError(
                "Unable to retrieve relevant source code"
            )

        initial_file_count = len(source_files)

        # Default agent report when agentic
        # investigation is disabled.
        agent_result = {
            "summary": "",
            "termination_reason": "disabled",
            "rounds": 0,
            "tool_calls": 0,
            "tool_history": [],
            "total_tokens": 0,
            "latency": 0
        }

        # =====================================
        # STEP 7: AGENTIC INVESTIGATION
        # =====================================

        if use_agent:

            repository_tools = RepositoryTools(
                github_client=github,
                issue=issue,
                repository_context=repository_context,
                source_cache=index["source_cache"],
                initial_source_files=source_files
            )

            tool_registry = ToolRegistry(
                repository_tools
            )

            agent = RepositoryAgent(
                tool_registry
            )

            # Allow the agent to discover additional
            # files using controlled read-only tools.
            agent_result = agent.investigate(
                issue=issue,
                comments=comments,
                initial_source_files=source_files,
                repository_context=repository_context
            )

            # Include all source files collected
            # during the investigation.
            source_files = (
                repository_tools.get_collected_files()
            )

        # =====================================
        # STEP 8: GENERATE STRUCTURED FIX
        # =====================================

        fix_result = fix_generator.generate(
            issue=issue,
            comments=comments,
            source_files=source_files,
            commit_sha=commit_sha
        )

        response = fix_result["response"]

        # =====================================
        # STEP 9: GENERATE GIT PATCH
        # =====================================

        patch = patch_generator.generate_patch(
            response=response,
            source_files=source_files
        )

        statistics = (
            patch_generator.calculate_statistics(
                patch
            )
        )

        # =====================================
        # STEP 10: BUILD PERFORMANCE METRICS
        # =====================================

        metrics = {
            **fix_result["metrics"],
            **statistics,

            "eligible_files": len(files),

            "indexed_files": index["indexed_files"],

            "indexed_chunks": len(index["chunks"]),

            "initial_source_files": initial_file_count,

            "retrieved_files": len(source_files),

            "additional_files_discovered": (
                len(source_files) - initial_file_count
            ),

            "indexing_latency": round(
                index["latency"],
                4
            ),

            "selection_latency": round(
                selection_latency,
                4
            ),

            "agent_tool_calls": (
                agent_result["tool_calls"]
            ),

            "agent_rounds": agent_result["rounds"],

            "agent_tokens": agent_result["total_tokens"],

            "agent_latency": round(
                agent_result["latency"],
                4
            ),

            "session_total_tokens": (
                llm.total_tokens
                + agent_result["total_tokens"]
            ),

            "analysis_latency": round(
                time.perf_counter() - start_time,
                4
            ),

            # Do not claim functional verification
            # because no tests are executed.
            "functional_tests_executed": False,

            "patch_compatibility_verified": False,

            "fix_verified": False
        }

        # =====================================
        # STEP 11: RETURN STRUCTURED API DATA
        # =====================================

        return {
            "status": "completed",

            "repository": f"{owner}/{repo}",

            "issue_number": issue_number,

            "issue_url": issue_url,

            "commit_sha": commit_sha,

            "selected_files": [
                file["path"]
                for file in source_files
            ],

            # Convert the Pydantic response into
            # a JSON-compatible dictionary.
            "fix": response.model_dump(mode="json"),

            "patch": patch,

            "agent": agent_result,

            "metrics": metrics,

            "functional_tests_executed": False,

            "fix_verified": False
        }
