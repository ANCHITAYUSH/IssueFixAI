import time

from code_chunker import CodeChunker

from config import (
    MAX_INDEX_FILES,
    MAX_INDEX_CHARS,
    MAX_FILE_SIZE
)


class RepositoryIndexer:

    def __init__(self, github_client, embedding_service):

        # Dependency injection keeps the indexer
        # independent of specific client creation.
        self.github = github_client
        self.embeddings = embedding_service

        # Initialize the code chunker using the
        # embedding model's tokenizer.
        self.chunker = CodeChunker(
            self.embeddings.tokenizer
        )

    def build_index(
        self,
        owner,
        repo,
        files,
        commit_sha
    ):

        start_time = time.perf_counter()

        # Store metadata and original code chunks.
        chunks = []

        # Store successfully downloaded source files.
        # We can reuse these during fix generation
        # instead of downloading them again.
        source_cache = {}

        total_chars = 0

        # Limit the number of GitHub requests.
        candidates = files[:MAX_INDEX_FILES]

        for position, file in enumerate(
            candidates,
            start=1
        ):

            path = file["path"]

            print(
                f"Indexing [{position}/{len(candidates)}]: "
                f"{path}"
            )

            try:

                # Retrieve source code from the
                # exact repository snapshot.
                content = self.github.get_file(
                    owner=owner,
                    repo=repo,
                    path=path,
                    ref=commit_sha
                )

            except (
                RuntimeError,
                ValueError,
                UnicodeError
            ) as error:

                print(f"Skipping {path}: {error}")
                continue

            # Verify downloaded source size.
            if len(content.encode("utf-8")) > MAX_FILE_SIZE:
                continue

            # Enforce the repository indexing budget.
            if total_chars + len(content) > MAX_INDEX_CHARS:

                print(f"Index budget exceeded: {path}")
                continue

            # Divide the source file into chunks.
            file_chunks = self.chunker.chunk(
                path,
                content
            )

            # Skip files without usable content.
            if not file_chunks:
                continue

            # Add each chunk to the repository index.
            chunks.extend(file_chunks)

            # Retain the complete source file.
            source_cache[path] = content

            total_chars += len(content)

        if not chunks:

            raise RuntimeError(
                "No source-code chunks could be indexed"
            )

        # Add file and symbol information to the
        # embedding text. This provides context
        # beyond the raw source-code fragment.
        texts = [
            (
                f"File: {chunk['path']}\n"
                f"Symbol: {chunk['symbol']}\n"
                f"Code:\n{chunk['content']}"
            )
            for chunk in chunks
        ]

        print(
            f"\nGenerating embeddings for "
            f"{len(texts)} code chunks..."
        )

        # Generate embeddings in batches.
        vectors = self.embeddings.encode_texts(texts)

        latency = time.perf_counter() - start_time

        # Return the complete in-memory index.
        return {
            "commit_sha": commit_sha,
            "chunks": chunks,
            "vectors": vectors,
            "source_cache": source_cache,
            "indexed_files": len(source_cache),
            "total_chars": total_chars,
            "latency": latency
        }
