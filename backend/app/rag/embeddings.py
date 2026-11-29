from functools import lru_cache
from pathlib import Path

from fastembed import SparseTextEmbedding, TextEmbedding
from qdrant_client.models import SparseVector
from tokenizers import Tokenizer

DIMENSION = 384
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
SPARSE_MODEL = "Qdrant/bm25"


class Embeddings:
    def __init__(self, dense_model: str, sparse_model: str, cache: Path, threads: int):
        if dense_model != DENSE_MODEL or sparse_model != SPARSE_MODEL:
            raise ValueError(f"This index supports {DENSE_MODEL} and {SPARSE_MODEL}.")
        self.dense = TextEmbedding(dense_model, cache_dir=str(cache), threads=threads)
        self.sparse = SparseTextEmbedding(sparse_model, cache_dir=str(cache), threads=threads)
        # Clone the model tokenizer so length checks see the entire passage.
        self.tokenizer = Tokenizer.from_str(self.dense.model.tokenizer.to_str())
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

    def encode(self, texts: list[str], batch_size: int, *, dense_only: bool = False):
        dense = self.dense.passage_embed(texts, batch_size=batch_size)
        sparse = self.sparse.passage_embed(texts, batch_size=batch_size) if not dense_only else None
        if sparse is None:
            return [{"dense": vector.tolist()} for vector in dense]
        return [
            {"dense": vector.tolist(), "sparse": _sparse_vector(lexical)}
            for vector, lexical in zip(dense, sparse, strict=True)
        ]

    def dense_query(self, query: str) -> list[float]:
        return next(self.dense.query_embed(query)).tolist()

    def sparse_query(self, query: str) -> SparseVector:
        return _sparse_vector(next(self.sparse.query_embed(query)))


def _sparse_vector(embedding) -> SparseVector:
    return SparseVector(indices=embedding.indices.tolist(), values=embedding.values.tolist())


@lru_cache(maxsize=2)
def get_embeddings(dense_model: str, sparse_model: str, cache: Path, threads: int) -> Embeddings:
    return Embeddings(dense_model, sparse_model, cache, threads)
