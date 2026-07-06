"""RAG response DTOs (Pydantic v2).

``RetrievedChunk`` is the contract returned by ``search_manuals`` and, in later
modules, by the manual-search MCP tool. It bundles the retrieved text with its
provenance metadata and the similarity score so an agent can cite the source and
judge confidence.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class RetrievedChunk(BaseModel):
    """A single retrieved manual passage with metadata and similarity score."""

    text: str = Field(description="The retrieved manual passage.")
    source: str = Field(description="Manual filename the passage came from.")
    machine_type: str = Field(description="Machine type, e.g. 'Filler'.")
    model: str = Field(description="Machine model, e.g. 'RF-500'.")
    section: str = Field(default="", description="Section/subsection label.")
    chunk_index: int = Field(description="Stable index of the chunk in the corpus.")
    score: float = Field(description="Cosine similarity in [0, 1]; higher is closer.")
