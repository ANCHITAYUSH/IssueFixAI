
from config import (
    RRF_K,
    HYBRID_TOP_K
)


class HybridRanker:

    def __init__(self, k=RRF_K):

        # RRF uses a constant to control
        # how strongly top ranks are rewarded.
        if k <= 0:
            raise ValueError("RRF k must be positive")

        self.k = k

    def rank(
        self,
        lexical_results,
        semantic_results,
        top_k=HYBRID_TOP_K
    ):

        # Store the combined ranking information.
        combined = {}

        # -------------------------------------
        # Stage 1: Lexical ranking contribution
        # -------------------------------------

        # Ignore zero-score lexical matches.
        # They contain no positive keyword evidence.
        lexical_results = [
            item
            for item in lexical_results
            if item["keyword_score"] > 0
        ]

        # Rankings start at position 1.
        for rank, item in enumerate(
            lexical_results,
            start=1
        ):

            path = item["path"]

            combined[path] = {
                "path": path,
                "lexical_rank": rank,
                "keyword_score": item["keyword_score"],
                "semantic_rank": None,
                "semantic_score": None,
                "rrf_score": 1 / (self.k + rank)
            }

        # -------------------------------------
        # Stage 2: Semantic ranking contribution
        # -------------------------------------

        for rank, item in enumerate(
            semantic_results,
            start=1
        ):

            path = item["path"]

            # If the file was not found by lexical
            # search, create a new ranking entry.
            if path not in combined:

                combined[path] = {
                    "path": path,
                    "lexical_rank": None,
                    "keyword_score": 0,
                    "rrf_score": 0
                }

            # Add semantic retrieval information.
            combined[path]["semantic_rank"] = rank

            combined[path]["semantic_score"] = (
                item["semantic_score"]
            )

            combined[path]["best_symbol"] = (
                item["best_symbol"]
            )

            combined[path]["start_line"] = (
                item["start_line"]
            )

            combined[path]["end_line"] = (
                item["end_line"]
            )

            # Add the reciprocal semantic rank.
            combined[path]["rrf_score"] += (
                1 / (self.k + rank)
            )

        # -------------------------------------
        # Stage 3: Final hybrid ranking
        # -------------------------------------

        ranked_files = sorted(
            combined.values(),

            # Sort highest RRF score first.
            # Use the path as a stable tie-breaker.
            key=lambda item: (
                -item["rrf_score"],
                item["path"]
            )
        )

        return ranked_files[:top_k]
