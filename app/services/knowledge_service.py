"""Knowledge service: the application entrypoint for manual retrieval.

Exposes ``search_manuals(query)`` — the function the Module 4 MCP tool and
LangGraph agent will call. It wraps the retriever with configured defaults
(top-k, score threshold) and logging, and stays transport-agnostic: no MCP or
HTTP imports. The heavy retriever (model + Qdrant) is injected, so this class is
trivially testable with fakes.
"""

from __future__ import annotations

from app.core.logging import get_logger
from app.rag.retriever import ManualRetriever
from app.schemas.rag import RetrievedChunk

logger = get_logger(__name__)


class KnowledgeService:
    """Search the packaging-machine manual knowledge base."""

    def __init__(
        self,
        retriever: ManualRetriever,
        *,
        top_k: int = 4,
        score_threshold: float = 0.0,
    ) -> None:
        self._retriever = retriever
        self._top_k = top_k
        self._score_threshold = score_threshold

    def search_manuals(
        self,
        query: str,
        *,
        top_k: int | None = None,
        machine_type: str | None = None,
    ) -> list[RetrievedChunk]:
        """Return the most relevant manual chunks for a natural-language query.

        Args:
            query: The operator's question or search phrase.
            top_k: Override the default number of chunks to return.
            machine_type: Optionally restrict results to one machine family
                (e.g. 'Filler').
        """
        results = self._retriever.retrieve(
            query,
            top_k=top_k or self._top_k,
            score_threshold=self._score_threshold,
            machine_type=machine_type,
        )
        logger.info(
            "rag.search",
            query=query,
            results=len(results),
            machine_type=machine_type,
        )
        return results
