"""Vector store: a thin, intention-revealing wrapper over the Qdrant client.

Encapsulates all Qdrant specifics (collection creation, point upserts, similarity
search with optional metadata filtering) so the retriever depends on a small,
testable surface. The ``QdrantClient`` is injected, which lets tests pass an
in-memory client (``QdrantClient(":memory:")``) with no running server.

Distance is COSINE to match the L2-normalized embeddings; Qdrant returns a
similarity score in [0, 1] where higher is more similar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qdrant_client import QdrantClient, models

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class SearchHit:
    """A single search result: payload plus its similarity score."""

    score: float
    payload: dict[str, Any]


class QdrantVectorStore:
    """Manage and query a single Qdrant collection of manual chunks."""

    def __init__(self, client: QdrantClient, collection_name: str, dimension: int) -> None:
        self._client = client
        self._collection = collection_name
        self._dimension = dimension

    def ensure_collection(self, *, recreate: bool = False) -> None:
        """Create the collection if missing (or force-recreate it)."""
        exists = self._client.collection_exists(self._collection)
        if exists and recreate:
            self._client.delete_collection(self._collection)
            exists = False
        if not exists:
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=models.VectorParams(
                    size=self._dimension,
                    distance=models.Distance.COSINE,
                ),
            )
            logger.info("rag.collection_created", collection=self._collection)

    def upsert(
        self,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> None:
        """Insert or update chunk vectors with their payloads."""
        points = [
            models.PointStruct(id=id_, vector=vector, payload=payload)
            for id_, vector, payload in zip(ids, vectors, payloads, strict=True)
        ]
        self._client.upsert(collection_name=self._collection, points=points)
        logger.info("rag.upserted", collection=self._collection, count=len(points))

    def search(
        self,
        query_vector: list[float],
        top_k: int,
        *,
        score_threshold: float = 0.0,
        machine_type: str | None = None,
    ) -> list[SearchHit]:
        """Return the top-k most similar chunks, optionally filtered by machine type."""
        query_filter: models.Filter | None = None
        if machine_type:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="machine_type",
                        match=models.MatchValue(value=machine_type),
                    )
                ]
            )

        response = self._client.query_points(
            collection_name=self._collection,
            query=query_vector,
            limit=top_k,
            score_threshold=score_threshold or None,
            query_filter=query_filter,
            with_payload=True,
        )
        return [
            SearchHit(score=point.score, payload=dict(point.payload or {}))
            for point in response.points
        ]
