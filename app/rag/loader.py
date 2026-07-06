"""Document loader.

Reads packaging-machine manuals from disk and returns LangChain ``Document``
objects with source metadata attached. Machine type and model are parsed from the
manual header lines so they can later be used as retrieval filters (e.g. only
search Filler manuals).
"""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.documents import Document

from app.core.logging import get_logger

logger = get_logger(__name__)

_TYPE_RE = re.compile(r"^Machine type:\s*(.+)$", re.MULTILINE)
_MODEL_RE = re.compile(r"^Model:\s*(.+)$", re.MULTILINE)


class ManualLoader:
    """Load machine manuals (Markdown) into LangChain Documents."""

    def __init__(self, manuals_dir: Path) -> None:
        self._manuals_dir = manuals_dir

    def load(self) -> list[Document]:
        """Load every ``*.md`` manual in the configured directory."""
        if not self._manuals_dir.exists():
            raise FileNotFoundError(f"Manuals directory not found: {self._manuals_dir}")

        documents: list[Document] = []
        for path in sorted(self._manuals_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": path.name,
                        "machine_type": self._extract(_TYPE_RE, text),
                        "model": self._extract(_MODEL_RE, text),
                    },
                )
            )
        logger.info("rag.manuals_loaded", count=len(documents), dir=str(self._manuals_dir))
        return documents

    @staticmethod
    def _extract(pattern: re.Pattern[str], text: str) -> str:
        match = pattern.search(text)
        return match.group(1).strip() if match else "unknown"
