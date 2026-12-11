from functools import lru_cache

import numpy as np

from sentence_transformers import SentenceTransformer

from config import (
    EMBEDDING_MODEL,
    EMBEDDING_DEVICE
)


# Cache the loaded model within this Python process.
# Loading it repeatedly would increase latency
# and consume unnecessary memory.
@lru_cache(maxsize=1)
def load_embedding_model():

    print("Loading local embedding model...")

    return SentenceTransformer(
        EMBEDDING_MODEL,
        device=EMBEDDING_DEVICE
    )


class EmbeddingService:

    def __init__(self):

        # Retrieve the cached model instance.
        self.model = load_embedding_model()

        # Expose the tokenizer so that our
        # chunker can use the same tokenization.
        self.tokenizer = self.model.tokenizer

    def encode_texts(self, texts):

        # Validate the input before embedding.
        if not texts:
            raise ValueError("No texts to embed")

        # Convert multiple texts into a matrix
        # of numerical embedding vectors.
        embeddings = self.model.encode(
            texts,

            # Process multiple inputs together.
            batch_size=32,

            # Return a NumPy array.
            convert_to_numpy=True,

            # Normalize each vector to unit length.
            # This allows us to calculate cosine
            # similarity using a simple dot product.
            normalize_embeddings=True,

            show_progress_bar=False
        )

        return embeddings.astype(np.float32)

    def encode_query(self, query):

        if not query.strip():
            raise ValueError("Query cannot be empty")

        # encode_texts returns a 2D matrix.
        # [0] extracts the single query vector.
        return self.encode_texts([query])[0]
