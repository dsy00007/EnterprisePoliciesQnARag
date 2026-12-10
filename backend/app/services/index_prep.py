from __future__ import annotations

from typing import Any

from .embedder import TextEmbedder


def build_index_documents(chunks: list[dict[str, Any]], embedder: TextEmbedder) -> list[dict[str, Any]]:
    texts = [chunk.get("content", "") for chunk in chunks]
    vectors = embedder.embed_texts(texts)

    index_docs: list[dict[str, Any]] = []
    for chunk, vector in zip(chunks, vectors):
        index_docs.append(
            {
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk.get("document_id"),
                "document_name": chunk.get("document_name"),
                "document_family_id": chunk.get("document_family_id"),
                "document_version": chunk.get("document_version", "1"),
                "file_hash": chunk.get("file_hash"),
                "approval_status": chunk.get("approval_status", "approved"),
                "lifecycle_status": chunk.get("lifecycle_status", "active"),
                "effective_from": chunk.get("effective_from"),
                "effective_to": chunk.get("effective_to"),
                "supersedes_document_id": chunk.get("supersedes_document_id"),
                "content": chunk.get("content", ""),
                "content_type": chunk.get("content_type"),
                "source_pages": chunk.get("source_pages", []),
                "page_start": chunk.get("page_start"),
                "page_end": chunk.get("page_end"),
                "section_hint": chunk.get("section_hint"),
                "table_classification": chunk.get("table_classification"),
                "source_element_id": chunk.get("source_element_id", []),
                "content_vector": vector,
            }
        )

    return index_docs
