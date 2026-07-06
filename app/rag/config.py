"""RAG configuration.

Centralizes every tunable of the retrieval pipeline (embedding model, chunking,
retriever parameters, Qdrant collection) so they are documented in one place and
overridable via environment variables with the ``RAG_`` prefix.

Chunking rationale (see docs/MODULE_3.md for the full discussion):
- ``chunk_size = 800`` characters keeps each chunk well under the embedding
  model's 256-token (~1000-1200 char) input limit, so no text is silently
  truncated, while still holding a coherent manual sub-section.
- ``chunk_overlap = 120`` (~15%) carries context across boundaries so a sentence
  or fault description split between two chunks is still fully retrievable.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repository root -> default manuals location.
_REPO_ROOT = Path(__file__).resolve().parents[2]


class RagSettings(BaseSettings):
    """Validated RAG configuration."""

    model_config = SettingsConfigDict(
        env_prefix="RAG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- embedding model ----
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2")
    embedding_dim: int = Field(default=384)  # all-MiniLM-L6-v2 output dimension

    # ---- chunking ----
    chunk_size: int = Field(default=800, ge=100)
    chunk_overlap: int = Field(default=120, ge=0)

    # ---- retriever ----
    top_k: int = Field(default=4, ge=1)
    score_threshold: float = Field(default=0.0, ge=0.0, le=1.0)

    # ---- vector store ----
    collection_name: str = Field(default="machine_manuals")

    # ---- corpus location ----
    manuals_dir: Path = Field(default=_REPO_ROOT / "docs" / "manuals")


def get_rag_settings() -> RagSettings:
    """Return RAG settings (not cached: cheap and lets tests override env)."""
    return RagSettings()
