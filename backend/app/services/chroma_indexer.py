from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.observability import observe_if_configured, update_current_span
from app.services.embedder import TextEmbedder
from app.services.index_prep import build_index_documents


DEFAULT_CHROMA_COLLECTION_NAME = "enterprise-policies-chunks"
DEFAULT_CHROMA_PERSIST_DIRECTORY = str(Path(__file__).resolve().parents[2] / "chroma_db")


def _serialize_metadata_value(value: Any) -> Any:
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    return value


class ChromaIndexer:
    def __init__(
        self,
        collection_name: str = DEFAULT_CHROMA_COLLECTION_NAME,
        persist_directory: str = DEFAULT_CHROMA_PERSIST_DIRECTORY,
        client: Any | None = None,
    ) -> None:
        self.collection_name = collection_name
        self.persist_directory = persist_directory

        if client is None:
            import chromadb

            client = chromadb.PersistentClient(path=self.persist_directory)
        self._client = client
        self.collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    @staticmethod
    def _build_metadata(document: dict[str, Any]) -> dict[str, Any]:
        metadata: dict[str, Any] = {}
        fields = (
            "chunk_index",
            "document_id",
            "document_name",
            "document_family_id",
            "document_version",
            "file_hash",
            "approval_status",
            "lifecycle_status",
            "effective_from",
            "effective_to",
            "supersedes_document_id",
            "content_type",
            "source_pages",
            "page_start",
            "page_end",
            "section_hint",
            "table_classification",
            "source_element_id",
        )
        for field in fields:
            value = document.get(field)
            if value is None:
                continue
            metadata[field] = _serialize_metadata_value(value)
        return metadata

    @observe_if_configured(
        name="chroma_indexing",
        as_type="chain",
        capture_input=False,
        capture_output=False,
    )
    def index_documents(self, documents: list[dict[str, Any]]) -> dict[str, Any]:
        update_current_span(input={"collection_name": self.collection_name, "document_count": len(documents)})
        if not documents:
            result = {
                "collection_name": self.collection_name,
                "indexed_count": 0,
                "vector_dimensions": None,
                "persist_directory": self.persist_directory,
            }
            update_current_span(output={"indexed_count": 0})
            return result

        dimensions = {len(document["content_vector"]) for document in documents}
        if len(dimensions) != 1:
            raise ValueError("Embedding output contains inconsistent vector dimensions")

        self.collection.upsert(
            ids=[document["chunk_id"] for document in documents],
            embeddings=[document["content_vector"] for document in documents],
            metadatas=[self._build_metadata(document) for document in documents],
            documents=[document["content"] for document in documents],
        )
        vector_dimensions = dimensions.pop()
        result = {
            "collection_name": self.collection_name,
            "indexed_count": len(documents),
            "vector_dimensions": vector_dimensions,
            "persist_directory": self.persist_directory,
        }
        update_current_span(output=result)
        return result

    def index_chunks(self, chunks: list[dict[str, Any]], embedder: TextEmbedder) -> dict[str, Any]:
        documents = build_index_documents(chunks, embedder)
        return self.index_documents(documents)

    def close(self) -> None:
        close_client = getattr(self._client, "close", None)
        if close_client is not None:
            close_client()
