"""Retriever: embed a query, run similarity search, map hits to DTOs.

This is the "retriever strategy" component. Strategy used here:

* Dense semantic retrieval (bi-encoder embeddings + cosine similarity) rather
  than keyword search, so paraphrased operator questions ("bottles aren't filling
  enough") match manual wording ("underfill detected") without shared keywords.
* Top-k = 4 by default: enough context for an LLM to synthesize an answer while
  staying within the prompt budget and avoiding low-relevance noise.
* An optional score threshold drops weak matches, and an optional
  ``machine_type`` filter scopes retrieval to one machine family (metadata
  filtering at the vector-store level).
"""

from __future__ import annotations

from app.rag.embeddings import Embedder
from app.rag.vector_store import QdrantVectorStore
from app.schemas.rag import RetrievedChunk


class ManualRetriever:
    """Retrieve relevant manual chunks for a natural-language query."""

    def __init__(self, embedder: Embedder, vector_store: QdrantVectorStore) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int,
        *,
        score_threshold: float = 0.0,
        machine_type: str | None = None,
    ) -> list[RetrievedChunk]:
        """Return the most relevant manual chunks for ``query``."""
        query_vector = self._embedder.embed_query(query)
        hits = self._vector_store.search(
            query_vector,
            top_k=top_k,
            score_threshold=score_threshold,
            machine_type=machine_type,
        )
        return [self._to_chunk(hit.payload, hit.score) for hit in hits]

    @staticmethod
    def _to_chunk(payload: dict, score: float) -> RetrievedChunk:
        return RetrievedChunk(
            text=payload.get("text", ""),
            source=payload.get("source", "unknown"),
            machine_type=payload.get("machine_type", "unknown"),
            model=payload.get("model", "unknown"),
            section=payload.get("section_label", ""),
            chunk_index=int(payload.get("chunk_index", -1)),
            score=round(float(score), 4),
        )
