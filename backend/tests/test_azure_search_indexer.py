from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

try:
    from app.services.azure_search_indexer import AzureSearchIndexer, build_search_index
    from app.services.embedder import AzureOpenAIEmbedder, AzureOpenAIEmbeddingConfig
except ModuleNotFoundError:
    BACKEND_ROOT = Path(__file__).resolve().parents[1]
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    from app.services.azure_search_indexer import AzureSearchIndexer, build_search_index
    from app.services.embedder import AzureOpenAIEmbedder, AzureOpenAIEmbeddingConfig


class FakeEmbeddingClient:
    class Embeddings:
        @staticmethod
        def create(input: list[str], model: str):
            indexed_vectors = [
                SimpleNamespace(index=index, embedding=[float(index + 1), 0.5, 0.25])
                for index, _ in enumerate(input)
            ]
            return SimpleNamespace(data=list(reversed(indexed_vectors)))

    embeddings = Embeddings()


class MissingIndexClient:
    def __init__(self) -> None:
        self.created_index = None

    def get_index(self, index_name: str):
        from azure.core.exceptions import ResourceNotFoundError

        raise ResourceNotFoundError("missing index")

    def create_index(self, index):
        self.created_index = index
        return index

    def close(self) -> None:
        pass


class ExistingIndexClient:
    def __init__(self, index) -> None:
        self.index = index

    def get_index(self, index_name: str):
        return self.index

    def close(self) -> None:
        pass


class FakeSearchClient:
    def __init__(self) -> None:
        self.uploaded_documents = []

    def merge_or_upload_documents(self, documents: list[dict]):
        self.uploaded_documents.extend(documents)
        return [SimpleNamespace(succeeded=True) for _ in documents]

    def close(self) -> None:
        pass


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
    embedder = AzureOpenAIEmbedder(
        AzureOpenAIEmbeddingConfig(
            endpoint="https://example.openai.azure.com",
            api_version="test-version",
            deployment="embedding-test",
            expected_dimension=3,
            batch_size=2,
        ),
        client=FakeEmbeddingClient(),
    )
    index_client = MissingIndexClient()
    search_client = FakeSearchClient()
    indexer = AzureSearchIndexer(
        endpoint="https://example.search.windows.net",
        index_name="test-index",
        index_client=index_client,
        search_client=search_client,
        batch_size=2,
    )

    result = indexer.index_chunks(sample_chunks(), embedder)

    assert result == {
        "index_name": "test-index",
        "indexed_count": 3,
        "vector_dimensions": 3,
        "index_created": True,
    }
    assert len(search_client.uploaded_documents) == 3
    assert all("chunk_id" in doc and "id" not in doc for doc in search_client.uploaded_documents)
    assert index_client.created_index.fields[-1].vector_search_dimensions == 3

    mismatched_indexer = AzureSearchIndexer(
        endpoint="https://example.search.windows.net",
        index_name="test-index",
        index_client=ExistingIndexClient(build_search_index("test-index", 64)),
        search_client=FakeSearchClient(),
    )
    try:
        mismatched_indexer.index_chunks(sample_chunks(1), embedder)
    except ValueError as error:
        assert "dimension" in str(error)
    else:
        raise AssertionError("Expected existing index dimension mismatch to block upload")

    print("PASS: Azure embedding order, index schema, batched upsert, and dimension guard")


if __name__ == "__main__":
    main()