"""End-to-end RAG tests.

Exercises the full pipeline (load -> split -> embed -> upsert -> retrieve) using:
  * an in-memory Qdrant client (no server), and
  * a deterministic lexical ``FakeEmbedder`` (no torch, no model download).

The fake embedder is a hashed bag-of-words, so it captures *lexical* overlap.
Test queries therefore use words that appear in the target chunk; the real
Sentence Transformers model additionally captures paraphrase/synonymy (that
behaviour is described in docs/MODULE_3.md, not asserted here).
"""

from __future__ import annotations

import hashlib
import math
import re

import pytest
from qdrant_client import QdrantClient

from app.rag.config import RagSettings
from app.rag.embeddings import Embedder
from app.rag.ingest import run_ingestion
from app.rag.loader import ManualLoader
from app.rag.retriever import ManualRetriever
from app.rag.splitter import ManualSplitter
from app.rag.vector_store import QdrantVectorStore
from app.schemas.rag import RetrievedChunk
from app.services import KnowledgeService


class FakeEmbedder:
    """Deterministic hashed bag-of-words embedder (lexical similarity)."""

    def __init__(self, dim: int = 512) -> None:
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self._dim
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            idx = int(hashlib.md5(token.encode()).hexdigest(), 16) % self._dim
            vec[idx] += 1.0
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


@pytest.fixture
def rag_settings() -> RagSettings:
    return RagSettings()


@pytest.fixture
def service(rag_settings: RagSettings) -> KnowledgeService:
    embedder = FakeEmbedder(dim=512)
    store = QdrantVectorStore(QdrantClient(":memory:"), "test_manuals", embedder.dimension)
    count = run_ingestion(embedder, store, rag_settings, recreate=True)
    assert count > 10  # sanity: manuals produced a reasonable number of chunks
    retriever = ManualRetriever(embedder, store)
    return KnowledgeService(retriever, top_k=rag_settings.top_k, score_threshold=0.0)


def test_embedder_satisfies_protocol() -> None:
    assert isinstance(FakeEmbedder(), Embedder)


def test_loader_parses_metadata(rag_settings: RagSettings) -> None:
    docs = ManualLoader(rag_settings.manuals_dir).load()
    assert len(docs) == 3
    types = {d.metadata["machine_type"] for d in docs}
    assert {"Cartoner", "Filler", "Palletizer"} <= types


def test_splitter_respects_size_and_metadata(rag_settings: RagSettings) -> None:
    docs = ManualLoader(rag_settings.manuals_dir).load()
    chunks = ManualSplitter(rag_settings.chunk_size, rag_settings.chunk_overlap).split(docs)
    assert chunks
    for chunk in chunks:
        assert len(chunk.page_content) <= rag_settings.chunk_size + 50
        assert "source" in chunk.metadata
        assert "chunk_index" in chunk.metadata


def test_search_returns_relevant_chunk(service: KnowledgeService) -> None:
    results = service.search_manuals("glue temperature out of range fault")
    assert results
    top = results[0]
    assert isinstance(top, RetrievedChunk)
    assert top.source == "cartoner_cx200.md"
    assert 0.0 <= top.score <= 1.0
    assert "temperature" in top.text.lower()


def test_search_underfill_matches_filler(service: KnowledgeService) -> None:
    results = service.search_manuals("underfill bottles below target volume")
    assert results[0].machine_type == "Filler"


def test_all_metadata_fields_present(service: KnowledgeService) -> None:
    results = service.search_manuals("gripper vacuum loss dropped case")
    for chunk in results:
        assert chunk.source and chunk.machine_type and chunk.model
        assert chunk.chunk_index >= 0
        assert 0.0 <= chunk.score <= 1.0


def test_scores_are_descending(service: KnowledgeService) -> None:
    results = service.search_manuals("maintenance schedule lubricate belt")
    scores = [c.score for c in results]
    assert scores == sorted(scores, reverse=True)


def test_machine_type_filter(service: KnowledgeService) -> None:
    results = service.search_manuals("vacuum case pattern", machine_type="Palletizer")
    assert results
    assert all(c.machine_type == "Palletizer" for c in results)
