import json

from config import (
    MAX_CANDIDATE_FILES,
    MAX_SELECTED_FILES
)

from keyword_ranker import KeywordRanker

from prompts import (
    FILE_SELECTION_SYSTEM,
    build_file_selection_prompt
)
from semantic_search import SemanticSearch

from hybrid_ranker import HybridRanker

from config import (
    RETRIEVAL_TOP_K,
    HYBRID_TOP_K
)

class FileSelector:

    def __init__(self, llm_client):

        # Inject the existing Gemini client.
        self.llm = llm_client

        # Initialize our lexical ranking algorithm.
        self.ranker = KeywordRanker()

    def validate_selection(
        self,
        response_text,
        candidates
    ):

        # Convert the LLM's JSON string into
        # a Python dictionary.
        response = json.loads(response_text)

        # Validate the top-level response type.
        if not isinstance(response, dict):
            raise ValueError(
                "Expected a JSON object"
            )

        # Extract the list of selected files.
        selected_files = response.get("selected_files")

        if not isinstance(selected_files, list):
            raise ValueError(
                "selected_files must be a list"
            )

        # Build an allowlist of candidate paths.
        #
        # The LLM is not trusted to invent paths.
        allowed_paths = {
            file["path"]
            for file in candidates
        }

        validated_files = []

        # Track already selected paths to prevent
        # duplicate source-file downloads.
        seen_paths = set()

        for file in selected_files:

            # Ignore malformed list entries.
            if not isinstance(file, dict):
                continue

            path = file.get("path")
            reason = file.get("reason", "")

            # Ensure the path is a string.
            if not isinstance(path, str):
                continue

            # Reject hallucinated or unauthorized paths.
            if path not in allowed_paths:
                continue

            # Reject duplicate selections.
            if path in seen_paths:
                continue

            # Keep only a short textual explanation.
            if not isinstance(reason, str):
                reason = ""

            validated_files.append({
                "path": path,
                "reason": reason[:500]
            })

            seen_paths.add(path)

            # Enforce the maximum file limit
            # regardless of what Gemini returns.
            if len(validated_files) >= MAX_SELECTED_FILES:
                break

        return validated_files

    def fallback_selection(self, candidates):

        # If the LLM response is malformed,
        # use positive keyword matches as a fallback.
        #
        # Do not select arbitrary zero-score files.
        return [
            {
                "path": file["path"],
                "reason": (
                    "Keyword fallback score: "
                    f"{file['keyword_score']}"
                )
            }
            for file in candidates
            if file["keyword_score"] > 0
        ][:MAX_SELECTED_FILES]

    def select(self, issue, comments, files):

        # First stage: inexpensive lexical retrieval.
        candidates = self.ranker.rank(
            issue,
            files,
            top_k=MAX_CANDIDATE_FILES
        )

        if not candidates:
            raise ValueError(
                "No eligible repository files found"
            )

        print("\nTop keyword-ranked candidates:")

        # Display the first 10 candidates for debugging.
        for file in candidates[:10]:

            print(
                file["path"],
                "- Score:",
                file["keyword_score"]
            )

        # Second stage: create a specialized
        # prompt for LLM-based file selection.
        prompt = build_file_selection_prompt(
            issue=issue,
            comments=comments,
            candidate_files=candidates,
            max_files=MAX_SELECTED_FILES
        )

        print("\nGemini is selecting relevant files...")

        # Ask Gemini for a JSON response.
        result = self.llm.generate(
            prompt=prompt,
            system_instruction=FILE_SELECTION_SYSTEM,
            temperature=0.1,
            max_output_tokens=2048,
            json_mode=True
        )

        print(
            "Selection tokens:",
            result["total_tokens"]
        )

        print(
            "Selection latency:",
            round(result["latency"], 2),
            "seconds"
        )

        try:

            # Validate the model output before
            # performing additional GitHub requests.
            selected_files = self.validate_selection(
                result["text"],
                candidates
            )

            # A valid empty response means the model
            # could not identify relevant files.
            # Preserve this abstention rather than
            # forcing a potentially incorrect selection.
            return selected_files

        except (json.JSONDecodeError, ValueError) as error:

            # Handle malformed JSON or invalid structure.
            print(
                "Invalid selection response:",
                error
            )

            print("Using keyword-based fallback.")

            return self.fallback_selection(candidates)
   
    def select_hybrid(
        self,
        issue,
        comments,
        files,
        index,
        embedding_service
    ):

        # Initialize the new retrieval components.
        semantic_search = SemanticSearch(
            embedding_service
        )

        hybrid_ranker = HybridRanker()

        # Combine the issue title and description.
        # Include bounded comment text to capture
        # additional debugging information.
        comment_text = "\n".join(
            comment["body"]
            for comment in comments
        )[:8000]

        query = (
            issue["title"]
            + "\n"
            + issue["body"][:12000]
            + "\n"
            + comment_text
        )

        # Stage 1: Retrieve lexical candidates.
        lexical_results = self.ranker.rank(
            issue,
            files,
            top_k=RETRIEVAL_TOP_K
        )

        # Stage 2: Retrieve semantic candidates.
        semantic_results = semantic_search.search_files(
            query=query,
            index=index,
            top_k=RETRIEVAL_TOP_K
        )

        # Stage 3: Combine both rankings.
        candidates = hybrid_ranker.rank(
            lexical_results=lexical_results,
            semantic_results=semantic_results,
            top_k=HYBRID_TOP_K
        )

        if not candidates:

            raise ValueError(
                "No hybrid retrieval candidates found"
            )

        print("\nHybrid-ranked candidates:")

        for item in candidates:

            print(
                item["path"],
                "- RRF:",
                round(item["rrf_score"], 5)
            )

        # Stage 4: Build the existing file-selection
        # prompt using the hybrid-ranked candidates.
        prompt = build_file_selection_prompt(
            issue=issue,
            comments=comments,
            candidate_files=candidates,
            max_files=MAX_SELECTED_FILES
        )

        print("\nGemini is selecting relevant files...")

        # Stage 5: Ask Gemini to select the final files.
        # Our existing LLM client handles retries.
        result = self.llm.generate(
            prompt=prompt,
            system_instruction=FILE_SELECTION_SYSTEM,
            temperature=0.1,
            max_output_tokens=2048,
            json_mode=True
        )

        print(
            "Selection tokens:",
            result["total_tokens"]
        )

        print(
            "Selection latency:",
            round(result["latency"], 2),
            "seconds"
        )

        try:

            # Reuse the Day 2 validation method.
            # Reject hallucinated paths and duplicates.
            return self.validate_selection(
                result["text"],
                candidates
            )

        except (json.JSONDecodeError, ValueError):

            print(
                "Invalid LLM selection. "
                "Using hybrid ranking fallback."
            )

            # Use the top hybrid-ranked files
            # when the JSON response is malformed.
            return [
                {
                    "path": item["path"],
                    "reason": (
                        "Hybrid retrieval fallback: "
                        f"{item['rrf_score']:.5f}"
                    )
                }
                for item in candidates[:MAX_SELECTED_FILES]
            ]

