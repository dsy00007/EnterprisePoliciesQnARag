from __future__ import annotations

from typing import Any

from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    VectorSearch,
    VectorSearchAlgorithmMetric,
    VectorSearchProfile,
)

from app.core.observability import observe_if_configured, update_current_span
from app.services.embedder import TextEmbedder
from app.services.index_prep import build_index_documents


DEFAULT_INDEX_NAME = "enterprise-policies-chunks"
DEFAULT_SEARCH_API_VERSION = "2026-10-01"
VECTOR_PROFILE_NAME = "policy-vector-profile"
VECTOR_ALGORITHM_NAME = "policy-hnsw-cosine"
BATCH_SIZE = 100


def build_search_index(index_name: str, vector_dimensions: int) -> SearchIndex:
    if vector_dimensions <= 0:
        raise ValueError("Vector dimensions must be a positive integer")

    fields = [
        SearchField(
            name="chunk_id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True,
        ),
        SearchField(
            name="chunk_index",
            type=SearchFieldDataType.Int32,
            filterable=True,
            sortable=True,
        ),
        SearchField(
            name="document_id",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SearchField(
            name="document_name",
            type=SearchFieldDataType.String,
            searchable=True,
            filterable=True,
            facetable=True,
        ),
        SearchField(name="document_family_id", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SearchField(name="document_version", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SearchField(name="file_hash", type=SearchFieldDataType.String, filterable=True),
        SearchField(name="approval_status", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SearchField(name="lifecycle_status", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SearchField(name="effective_from", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SearchField(name="effective_to", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SearchField(name="supersedes_document_id", type=SearchFieldDataType.String, filterable=True),
        SearchField(
            name="content",
            type=SearchFieldDataType.String,
            searchable=True,
        ),
        SearchField(
            name="content_type",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SearchField(
            name="source_pages",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Int32),
            filterable=True,
            facetable=True,
        ),
        SearchField(
            name="page_start",
            type=SearchFieldDataType.Int32,
            filterable=True,
            sortable=True,
        ),
        SearchField(
            name="page_end",
            type=SearchFieldDataType.Int32,
            filterable=True,
            sortable=True,
        ),
        SearchField(
            name="section_hint",
            type=SearchFieldDataType.String,
            searchable=True,
        ),
        SearchField(
            name="table_classification",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SearchField(
            name="source_element_id",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            filterable=True,
        ),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=vector_dimensions,
            vector_search_profile_name=VECTOR_PROFILE_NAME,
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name=VECTOR_ALGORITHM_NAME,
                kind="hnsw",
                parameters=HnswParameters(metric=VectorSearchAlgorithmMetric.COSINE),
            )
        ],
        profiles=[
            VectorSearchProfile(
                name=VECTOR_PROFILE_NAME,
                algorithm_configuration_name=VECTOR_ALGORITHM_NAME,
            )
        ],
    )
    return SearchIndex(name=index_name, fields=fields, vector_search=vector_search)


class AzureSearchIndexer:
    def __init__(
        self,
        endpoint: str,
        index_name: str = DEFAULT_INDEX_NAME,
        credential: Any | None = None,
        index_client: Any | None = None,
        search_client: Any | None = None,
        batch_size: int = BATCH_SIZE,
        api_version: str = DEFAULT_SEARCH_API_VERSION,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("Batch size must be a positive integer")

        self.index_name = index_name
        self.batch_size = batch_size
        self._credential = credential

        if credential is None and (index_client is None or search_client is None):
            from azure.identity import DefaultAzureCredential

            self._credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)

        self.index_client = index_client or SearchIndexClient(
            endpoint,
            self._credential,
            api_version=api_version,
        )
        self.search_client = search_client or SearchClient(
            endpoint,
            index_name,
            self._credential,
            api_version=api_version,
        )

    def ensure_index(self, vector_dimensions: int) -> bool:
        """Create a missing index, or validate an existing index without changing it."""
        try:
            existing = self.index_client.get_index(self.index_name)
        except ResourceNotFoundError:
            index_definition = build_search_index(self.index_name, vector_dimensions)
            try:
                self.index_client.create_index(index_definition)
                return True
            except ResourceExistsError:
                existing = self.index_client.get_index(self.index_name)

        self._validate_existing_index(existing, vector_dimensions)
        return False

    @staticmethod
    def _validate_existing_index(index: Any, vector_dimensions: int) -> None:
        fields = {field.name: field for field in index.fields}
        required_fields = {
            "chunk_id",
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
            "content",
            "content_type",
            "source_pages",
            "page_start",
            "page_end",
            "section_hint",
            "table_classification",
            "source_element_id",
            "content_vector",
        }
        missing_fields = required_fields - fields.keys()
        if missing_fields:
            raise ValueError("Existing index is missing fields required by this application")

        key_field = fields["chunk_id"]
        if not key_field.key:
            raise ValueError("Existing index chunk_id field is not configured as the key")

        if fields["content_vector"].vector_search_dimensions != vector_dimensions:
            raise ValueError("Existing index vector dimension does not match the embedding model output")

    def upload_documents(self, documents: list[dict[str, Any]]) -> int:
        uploaded_count = 0
        for start in range(0, len(documents), self.batch_size):
            batch = documents[start : start + self.batch_size]
            results = self.search_client.merge_or_upload_documents(documents=batch)
            failed_count = sum(not result.succeeded for result in results)
            if failed_count:
                raise RuntimeError(f"Azure AI Search rejected {failed_count} documents in an upload batch")
            uploaded_count += len(results)

        return uploaded_count

    @observe_if_configured(
        name="azure_search_indexing",
        as_type="chain",
        capture_input=False,
        capture_output=False,
    )
    def index_chunks(self, chunks: list[dict[str, Any]], embedder: TextEmbedder) -> dict[str, Any]:
        update_current_span(input={"index_name": self.index_name, "chunk_count": len(chunks)})
        documents = build_index_documents(chunks, embedder)
        if not documents:
            result = {
                "index_name": self.index_name,
                "indexed_count": 0,
                "vector_dimensions": None,
                "index_created": False,
            }
            update_current_span(output={"indexed_count": 0})
            return result

        dimensions = {len(document["content_vector"]) for document in documents}
        if len(dimensions) != 1:
            raise ValueError("Embedding output contains inconsistent vector dimensions")

        vector_dimensions = dimensions.pop()
        index_created = self.ensure_index(vector_dimensions)
        uploaded_count = self.upload_documents(documents)
        result = {
            "index_name": self.index_name,
            "indexed_count": uploaded_count,
            "vector_dimensions": vector_dimensions,
            "index_created": index_created,
        }
        update_current_span(
            output={
                "indexed_count": uploaded_count,
                "vector_dimensions": vector_dimensions,
                "index_created": index_created,
            }
        )
        return result

    def close(self) -> None:
        self.search_client.close()
        self.index_client.close()
        if self._credential is not None:
            self._credential.close()