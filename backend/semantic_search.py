import numpy as np

from config import RETRIEVAL_TOP_K


class SemanticSearch:

    def __init__(self, embedding_service):

        self.embeddings = embedding_service

    def search_chunks(
        self,
        query,
        index,
        top_k=10
    ):

        # Generate a vector for the GitHub issue.
        query_vector = self.embeddings.encode_query(
            query
        )

        # Retrieve the repository embedding matrix.
        vectors = index["vectors"]

        # Calculate cosine similarity between
        # the issue and every source-code chunk.
        #
        # Because vectors are normalized,
        # dot product equals cosine similarity.
        scores = vectors @ query_vector

        # Sort indexes by descending similarity.
        ranked_indexes = np.argsort(
            -scores,
            kind="stable"
        )[:top_k]

        results = []

        for position in ranked_indexes:

            chunk = index["chunks"][position]

            results.append({
                **chunk,
                "semantic_score": float(
                    scores[position]
                )
            })

        return results

    def search_files(
        self,
        query,
        index,
        top_k=RETRIEVAL_TOP_K
    ):

        # Retrieve all ranked chunks because
        # several chunks may belong to one file.
        chunk_results = self.search_chunks(
            query=query,
            index=index,
            top_k=len(index["chunks"])
        )

        # Aggregate chunk-level results into
        # file-level results.
        file_results = {}

        for chunk in chunk_results:

            path = chunk["path"]

            # Chunks are already sorted by score.
            # The first occurrence of a file is
            # therefore its highest-scoring chunk.
            if path not in file_results:

                file_results[path] = {
                    "path": path,
                    "semantic_score": (
                        chunk["semantic_score"]
                    ),
                    "best_symbol": chunk["symbol"],
                    "start_line": chunk["start_line"],
                    "end_line": chunk["end_line"]
                }

        # Convert the dictionary into a list.
        ranked_files = list(
            file_results.values()
        )

        return ranked_files[:top_k]
