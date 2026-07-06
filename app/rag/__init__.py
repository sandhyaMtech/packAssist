"""Retrieval-Augmented Generation (RAG) package for machine manuals.

Pipeline: ManualLoader -> ManualSplitter -> Embedder -> QdrantVectorStore,
queried through ManualRetriever. See docs/MODULE_3.md for the design rationale.
"""
