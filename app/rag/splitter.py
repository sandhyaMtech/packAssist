"""Text splitter (chunking).

Two-stage, section-aware chunking:

1. ``MarkdownHeaderTextSplitter`` first splits each manual on its Markdown
   headers. This keeps semantically meaningful sections together (e.g. a whole
   "Fault E-101" block) and records the header hierarchy as metadata.
2. ``RecursiveCharacterTextSplitter`` then enforces the character budget
   (``chunk_size`` / ``chunk_overlap``) on any section that is still too long,
   splitting on paragraph and sentence boundaries first.

The result is chunks that respect document structure yet fit the embedding
model's input window, each carrying the parent manual's metadata plus its
section label.
"""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

_HEADERS_TO_SPLIT_ON = [
    ("#", "title"),
    ("##", "section"),
    ("###", "subsection"),
]


class ManualSplitter:
    """Chunk manuals into section-aware, size-bounded pieces."""

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self._header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=_HEADERS_TO_SPLIT_ON,
            strip_headers=False,  # keep header text in the chunk for context
        )
        self._size_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def split(self, documents: list[Document]) -> list[Document]:
        """Split loaded manuals into chunks with enriched metadata."""
        chunks: list[Document] = []
        for doc in documents:
            sections = self._header_splitter.split_text(doc.page_content)
            for section in sections:
                # Merge parent (source/machine_type/model) with header metadata.
                section.metadata = {**doc.metadata, **section.metadata}
                section.metadata["section_label"] = self._section_label(section.metadata)

            sized = self._size_splitter.split_documents(sections)
            chunks.extend(sized)

        # Attach a stable, global chunk index for traceability in results.
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
        return chunks

    @staticmethod
    def _section_label(metadata: dict[str, str]) -> str:
        """Build a readable 'Section > Subsection' label from header metadata."""
        parts = [metadata.get("section"), metadata.get("subsection")]
        return " > ".join(p for p in parts if p)
