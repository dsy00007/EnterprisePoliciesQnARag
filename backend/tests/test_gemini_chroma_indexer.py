from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

try:
    from app.services.chroma_indexer import ChromaIndexer
    from app.services.embedder import GeminiEmbedder, GeminiEmbeddingConfig
except ModuleNotFoundError:
    BACKEND_ROOT = Path(__file__).resolve().parents[1]
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    from app.services.chroma_indexer import ChromaIndexer
    from app.services.embedder import GeminiEmbedder, GeminiEmbeddingConfig


class FakeGeminiModels:
    @staticmethod
    def embed_content(model: str, contents: list[str]):
        return SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[float(index + 1), 0.5, 0.25]) for index, _ in enumerate(contents)
            ]
        )


class FakeGeminiClient:
    models = FakeGeminiModels()


class FakeCollection:
    def __init__(self) -> None:
        self.upserts: list[dict] = []

    def upsert(self, *, ids, embeddings, metadatas, documents) -> None:
        self.upserts.append(
            {
                "ids": ids,
                "embeddings": embeddings,
                "metadatas": metadatas,
                "documents": documents,
            }
        )


class FakeChromaClient:
    def __init__(self) -> None:
        self.collection = FakeCollection()

    def get_or_create_collection(self, name: str, metadata: dict):
        return self.collection


def sample_chunks(count: int = 3) -> list[dict]:
    return [
        {
            "chunk_id": f"policy-chunk-{index}",
            "chunk_index": index,
            "document_id": "policy.pdf",
            "document_name": "policy.pdf",
            "document_family_id": "policy",
            "document_version": "1",
            "file_hash": "test-hash",
            "approval_status": "approved",
            "lifecycle_status": "active",
            "effective_from": None,
            "effective_to": None,
            "supersedes_document_id": None,
            "content": f"Policy text {index}",
            "content_type": "paragraph",
            "source_pages": [index],
            "page_start": index,
            "page_end": index,
            "section_hint": None,
            "table_classification": None,
            "source_element_id": [f"paragraph-{index}"],
        }
        for index in range(1, count + 1)
    ]


def main() -> None:
    embedder = GeminiEmbedder(
        GeminiEmbeddingConfig(api_key="test-key", batch_size=2, expected_dimension=3),
        client=FakeGeminiClient(),
    )
    chroma_client = FakeChromaClient()
    indexer = ChromaIndexer(
        collection_name="test-collection",
        persist_directory="C:\\temp\\chroma-test",
        client=chroma_client,
    )

    result = indexer.index_chunks(sample_chunks(), embedder)
    assert result == {
        "collection_name": "test-collection",
        "indexed_count": 3,
        "vector_dimensions": 3,
        "persist_directory": "C:\\temp\\chroma-test",
    }

    assert len(chroma_client.collection.upserts) == 1
    batch = chroma_client.collection.upserts[0]
    assert batch["ids"] == ["policy-chunk-1", "policy-chunk-2", "policy-chunk-3"]
    assert batch["documents"][0] == "Policy text 1"
    assert batch["metadatas"][0]["source_pages"] == "[1]"
    assert batch["metadatas"][0]["document_family_id"] == "policy"
    assert batch["metadatas"][0]["document_version"] == "1"
    assert batch["metadatas"][0]["file_hash"] == "test-hash"
    assert batch["metadatas"][0]["approval_status"] == "approved"
    assert batch["metadatas"][0]["lifecycle_status"] == "active"
    assert batch["metadatas"][0]["source_element_id"] == '["paragraph-1"]'

    print("PASS: Gemini embedding + Chroma upsert with metadata serialization")


if __name__ == "__main__":
    main()
