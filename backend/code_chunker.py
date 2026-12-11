import ast

from pathlib import PurePosixPath

from config import (
    CHUNK_TOKENS,
    CHUNK_OVERLAP
)


class CodeChunker:

    def __init__(self, tokenizer):

        # Reuse the embedding model's tokenizer.
        # This helps us avoid generating chunks
        # that exceed the model's input capacity.
        self.tokenizer = tokenizer

        self.chunk_size = CHUNK_TOKENS
        self.overlap = CHUNK_OVERLAP

        # Ensure that the sliding window
        # always moves forward.
        if not 0 <= self.overlap < self.chunk_size:
            raise ValueError("Invalid chunk overlap")

    def split_tokens(
        self,
        path,
        content,
        symbol="module",
        start_line=1
    ):

        # Ignore empty source-code sections.
        if not content.strip():
            return []

        # Tokenize the source code and retrieve
        # character offsets for every token.
        #
        # Offsets let us preserve the original
        # code instead of reconstructing it
        # from decoded tokens.
        encoded = self.tokenizer(
            content,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False
        )

        offsets = encoded["offset_mapping"]

        chunks = []

        # Calculate how far the window moves
        # after each chunk.
        step = self.chunk_size - self.overlap

        for start in range(0, len(offsets), step):

            end = min(
                start + self.chunk_size,
                len(offsets)
            )

            # Convert token positions into
            # original character positions.
            char_start = offsets[start][0]
            char_end = offsets[end - 1][1]

            # Preserve the original source text.
            chunk_content = content[
                char_start:char_end
            ]

            # Calculate original source line numbers.
            first_line = (
                start_line
                + content[:char_start].count("\n")
            )

            last_line = (
                start_line
                + content[:char_end].count("\n")
            )

            chunks.append({
                "path": path,
                "symbol": symbol,
                "start_line": first_line,
                "end_line": last_line,
                "content": chunk_content
            })

            # Stop once the final token is included.
            if end == len(offsets):
                break

        return chunks

    def chunk_python(self, path, content):

        try:

            # Parse Python source without executing it.
            tree = ast.parse(content)

        except SyntaxError:

            # Buggy code may contain syntax errors.
            # Fall back to token-based chunking
            # instead of rejecting the entire file.
            return self.split_tokens(
                path,
                content
            )

        lines = content.splitlines(keepends=True)

        # Identify top-level functions and classes.
        # Keeping top-level nodes avoids indexing
        # nested functions multiple times.
        nodes = [
            node
            for node in tree.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef
                )
            )
        ]

        if not nodes:
            return self.split_tokens(path, content)

        chunks = []

        # Track sections already covered so that
        # imports and module-level code are retained.
        cursor = 0

        for node in nodes:

            # AST line numbers start from 1.
            # Python list indexes start from 0.
            start = node.lineno - 1

            # Include decorators when present.
            if node.decorator_list:

                start = min(
                    start,
                    min(
                        item.lineno - 1
                        for item in node.decorator_list
                    )
                )

            end = node.end_lineno

            # Capture module-level code before
            # the current function or class.
            if cursor < start:

                chunks.extend(
                    self.split_tokens(
                        path=path,
                        content="".join(
                            lines[cursor:start]
                        ),
                        symbol="module",
                        start_line=cursor + 1
                    )
                )

            # Extract the original function
            # or class source code.
            source = "".join(lines[start:end])

            # Long functions/classes are further
            # divided into overlapping token windows.
            chunks.extend(
                self.split_tokens(
                    path=path,
                    content=source,
                    symbol=node.name,
                    start_line=start + 1
                )
            )

            cursor = end

        # Preserve any remaining module-level code.
        if cursor < len(lines):

            chunks.extend(
                self.split_tokens(
                    path=path,
                    content="".join(lines[cursor:]),
                    symbol="module",
                    start_line=cursor + 1
                )
            )

        return chunks

    def chunk(self, path, content):

        # Determine the file extension.
        extension = PurePosixPath(path).suffix.lower()

        # Use syntax-aware parsing for Python.
        if extension == ".py":

            return self.chunk_python(
                path,
                content
            )

        # For JavaScript, TypeScript, Java, C#
        # and other supported files, use a
        # generic token-based sliding window.
        return self.split_tokens(path, content)
