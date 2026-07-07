"""Composition helpers that wire the concrete RAG components together.

Kept separate from the components themselves so that constructing the heavy
production objects (the Sentence Transformers model, a live Qdrant client) is
opt-in. Tests build the same objects with fakes/in-memory clients and never call
these builders.
"""

from __future__ import annotations

from qdrant_client import QdrantClient

from app.config.settings import get_settings
from app.rag.config import RagSettings, get_rag_settings
from app.rag.embeddings import SentenceTransformerEmbedder
from app.rag.retriever import ManualRetriever
from app.rag.vector_store import QdrantVectorStore


def build_qdrant_client() -> QdrantClient:
    """Create a Qdrant client from the application settings.

    When ``QDRANT_PATH`` is set, use an embedded on-disk Qdrant (self-contained
    deploy) instead of connecting to a server.
    """
    settings = get_settings()
    if settings.qdrant_path:
        return QdrantClient(path=settings.qdrant_path)
    return QdrantClient(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
        api_key=settings.qdrant_api_key or None,
    )


def build_embedder(rag: RagSettings) -> SentenceTransformerEmbedder:
    """Load the Sentence Transformers embedding model."""
    return SentenceTransformerEmbedder(rag.embedding_model, rag.embedding_dim)


def build_vector_store(client: QdrantClient, rag: RagSettings) -> QdrantVectorStore:
    """Create the Qdrant-backed vector store for the manuals collection."""
    return QdrantVectorStore(client, rag.collection_name, rag.embedding_dim)


def build_knowledge_service():
    """Build a production KnowledgeService (loads the model + connects Qdrant)."""
    # Imported here to avoid a circular import at module load time.
    from app.services.knowledge_service import KnowledgeService

    rag = get_rag_settings()
    embedder = build_embedder(rag)
    vector_store = build_vector_store(build_qdrant_client(), rag)
    retriever = ManualRetriever(embedder, vector_store)
    return KnowledgeService(
        retriever=retriever,
        top_k=rag.top_k,
        score_threshold=rag.score_threshold,
    )
