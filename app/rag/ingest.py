"""Ingestion pipeline: load -> split -> embed -> upsert into Qdrant.

Run it (after Qdrant is up) with:
    python -m app.rag.ingest            # (re)build the manuals collection

The pipeline is written as a pure function (``run_ingestion``) that takes its
collaborators as arguments, so tests can drive the exact same flow with a fake
embedder and an in-memory Qdrant client.
"""

from __future__ import annotations

from app.core.logging import configure_logging, get_logger
from app.rag.config import RagSettings, get_rag_settings
from app.rag.embeddings import Embedder
from app.rag.loader import ManualLoader
from app.rag.splitter import ManualSplitter
from app.rag.vector_store import QdrantVectorStore

logger = get_logger(__name__)


def run_ingestion(
    embedder: Embedder,
    vector_store: QdrantVectorStore,
    rag: RagSettings,
    *,
    recreate: bool = True,
) -> int:
    """Load manuals, chunk them, embed and upsert. Returns the chunk count."""
    documents = ManualLoader(rag.manuals_dir).load()
    chunks = ManualSplitter(rag.chunk_size, rag.chunk_overlap).split(documents)

    texts = [chunk.page_content for chunk in chunks]
    payloads = [{**chunk.metadata, "text": chunk.page_content} for chunk in chunks]
    vectors = embedder.embed_documents(texts)

    vector_store.ensure_collection(recreate=recreate)
    vector_store.upsert(
        ids=list(range(len(chunks))),
        vectors=vectors,
        payloads=payloads,
    )
    logger.info("rag.ingestion_complete", chunks=len(chunks), sources=len(documents))
    return len(chunks)


def main() -> None:
    """Entrypoint for `python -m app.rag.ingest` (production ingestion)."""
    # Imported here so the module imports without torch/qdrant server present.
    from app.rag.pipeline import build_embedder, build_qdrant_client, build_vector_store

    configure_logging()
    rag = get_rag_settings()
    embedder = build_embedder(rag)
    vector_store = build_vector_store(build_qdrant_client(), rag)
    count = run_ingestion(embedder, vector_store, rag, recreate=True)
    print(f"Ingested {count} chunks into '{rag.collection_name}'.")


if __name__ == "__main__":
    main()
