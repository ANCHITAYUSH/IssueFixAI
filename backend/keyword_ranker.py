import re

from pathlib import PurePosixPath


# Common English words that usually provide
# little information about source-file relevance.
STOP_WORDS = {
    "a", "an", "the", "is", "are",
    "was", "were", "in", "on", "at",
    "to", "of", "and", "or", "for",
    "with", "this", "that", "it",
    "be", "by", "from", "when",
    "should", "does", "not", "file",
    "py", "js", "ts", "md"
}


class KeywordRanker:

    def tokenize(self, text):

        # Separate camelCase and PascalCase words.
        #
        # Example:
        # CacheManager -> Cache Manager
        text = re.sub(
            r"([a-z0-9])([A-Z])",
            r"\1 \2",
            text
        )

        # Extract lowercase alphanumeric tokens.
        #
        # Example:
        # cache_manager.py
        #
        # becomes:
        # ["cache", "manager", "py"]
        tokens = re.findall(
            r"[a-z0-9]+",
            text.lower()
        )

        # Remove stop words and duplicate tokens.
        # Return a set for efficient intersections.
        return {
            token
            for token in tokens
            if token not in STOP_WORDS
        }

    def score_file(self, issue, file_path):

        # Extract the filename without its extension.
        #
        # Example:
        # src/services/cache_manager.py
        #
        # becomes:
        # cache_manager
        filename = PurePosixPath(file_path).stem

        # Tokenize different parts independently.
        title_tokens = self.tokenize(
            issue["title"]
        )

        body_tokens = self.tokenize(
            issue["body"]
        )

        filename_tokens = self.tokenize(filename)

        path_tokens = self.tokenize(file_path)

        # Set intersection returns common tokens.
        #
        # Example:
        # {"cache", "expired"} & {"cache", "manager"}
        #
        # Result:
        # {"cache"}
        title_matches = (
            title_tokens & filename_tokens
        )

        body_matches = (
            body_tokens & filename_tokens
        )

        path_matches = (
            (title_tokens | body_tokens) & path_tokens
        )

        # Weighted ranking formula.
        #
        # Title matches receive the highest weight
        # because issue titles are often concise.
        #
        # Body matches provide additional evidence.
        # Full-path matches capture directory context.
        score = (
            len(title_matches) * 5
            + len(body_matches) * 3
            + len(path_matches) * 2
        )

        # Give an additional score when the exact
        # filename or path is explicitly mentioned.
        issue_text = (
            issue["title"] + " " + issue["body"]
        ).lower()

        if (
            file_path.lower() in issue_text
            or PurePosixPath(file_path).name.lower()
            in issue_text
        ):
            score += 15

        # Return the heuristic relevance score.
        # This is not a probability or confidence value.
        return score

    def rank(self, issue, files, top_k=100):

        ranked_files = []

        # Calculate a relevance score for each file.
        for file in files:

            score = self.score_file(
                issue,
                file["path"]
            )

            ranked_files.append({
                **file,
                "keyword_score": score
            })

        # Sort in descending score order.
        # The filename is used as a deterministic
        # tie-breaker when two scores are equal.
        ranked_files.sort(
            key=lambda item: (
                -item["keyword_score"],
                item["path"]
            )
        )

        # Return only the top K candidate files.
        return ranked_files[:top_k]
