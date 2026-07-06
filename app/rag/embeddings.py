"""Embedding generation.

Defines the ``Embedder`` protocol (interface) and a concrete
``SentenceTransformerEmbedder`` backed by Sentence Transformers. Depending on the
protocol rather than the concrete class lets the retriever/service be tested with
a lightweight fake embedder (no torch, no model download) and keeps the heavy
``sentence_transformers`` import lazy — importing this module never pulls torch.

Model: ``all-MiniLM-L6-v2`` — a 384-dimensional, 22M-parameter model that is fast
on CPU, well suited to short technical passages, and a strong general-purpose
default for semantic search. Embeddings are L2-normalized so cosine similarity
equals a dot product, matching Qdrant's COSINE distance.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Embedder(Protocol):
    """Anything that can turn text into vectors."""

    @property
    def dimension(self) -> int:
        """Vector dimensionality produced by this embedder."""
        ...

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of documents (corpus side)."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query."""
        ...


class SentenceTransformerEmbedder:
    """Production embedder backed by Sentence Transformers."""

    def __init__(self, model_name: str, dimension: int) -> None:
        # Lazy import so this module (and the whole app) imports without torch.
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [vector.tolist() for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        vector = self._model.encode(
            text,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vector.tolist()
