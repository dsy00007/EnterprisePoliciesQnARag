# Azure AI Search Indexing

This project uses a classic Azure AI Search index because it needs a custom chunk schema and ingestion pipeline. The index name defaults to `enterprise-policies-chunks`, as defined in `architecture/index-schema.md`.

## Authentication

The indexing script uses `DefaultAzureCredential` for both Azure OpenAI embeddings and Azure AI Search. For local development, sign in with `az login`; do not add API keys to application code or logs.

The signed-in identity needs permission to invoke the embedding deployment and permissions to create the Search index and upload documents. Assign only the required roles at the narrowest applicable scope. The expected settings are:

```dotenv
AZURE_OPENAI_ENDPOINT=https://<resource>.openai.azure.com
AZURE_OPENAI_API_VERSION=<supported-api-version>
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=<deployment-name>
AZURE_SEARCH_ENDPOINT=https://<service>.search.windows.net
AZURE_SEARCH_INDEX_NAME=enterprise-policies-chunks
AZURE_SEARCH_API_VERSION=2026-10-01
AZURE_OPENAI_EMBEDDING_DIMENSIONS=<optional-expected-dimension>
```

The Search SDK is pinned to the documented GA data-plane API `2026-10-01` for index creation and document indexing. Azure OpenAI's API version and deployment name must match the actual embedding resource. Use an identity with `Cognitive Services OpenAI User` for the embedding deployment, `Search Service Contributor` to manage the index, and `Search Index Data Contributor` to upload documents, scoped as narrowly as supported. Embedding dimension is detected from the model response; the optional dimension setting adds an explicit validation check.

## Run

From the repository root, after adding the settings to the ignored `.env` and confirming the selected sample corpus is approved for Azure processing:

```powershell
az login
python backend/scripts/index_chunks_to_azure_search.py --confirm-upload
```

The explicit flag confirms the selected chunks may be sent to Azure OpenAI for embedding and stored in Azure AI Search. The script creates the index only if it does not exist, validates required fields and vector dimension on an existing index, and uses `merge_or_upload_documents` in batches. It does not replace an existing index schema; a schema or dimension mismatch fails closed and requires a separately reviewed migration. The run emits a Langfuse trace containing the index name, chunk count, vector dimension and result counts, but not chunk content.

## Validation and safety

- Run `python backend/tests/test_azure_search_indexer.py` for offline schema/upsert checks.
- After a live upload, inspect the script's indexed count, then perform a bounded query against the index and verify chunk IDs and page metadata.
- Do not upload a corpus until its data boundary is approved. Embedding calls transmit chunk text to the configured Azure OpenAI resource.
- The live Azure upload is not validated until the endpoint/deployment settings and authorized identity are configured and the command succeeds.