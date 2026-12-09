# Enterprise RAG

Project scaffold for an enterprise-grade Retrieval-Augmented Generation (RAG) system. The current implementation is a local PDF extraction, normalization, and chunking pipeline; it does not yet expose an HTTP API or require Azure services.

## Local setup (Windows)

Use Python 3.12 or newer. From the repository root, create and activate a virtual environment, then install the backend dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

If PowerShell prevents activation, run the commands directly through the venv interpreter instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

## Verify the backend

From the repository root, run the scripts in reverse filename order, ending with the chunking smoke test:

```powershell
python backend\tests\test_table_normalizer.py
python backend\tests\test_document_processor.py
python backend\tests\test_document_normalizer.py
python backend\tests\test_chunking_pipeline.py
```

The document processor script prints extraction and table results for the sample PDFs. The chunking script reads the first PDF under `sample-documents` and prints the generated chunks. These are standalone scripts, not a configured pytest suite.

## Run the pipeline in Docker

The repository already includes a self-hosted Langfuse stack in `docker-compose.yml`. This now also includes a Python pipeline runner image and one-shot pipeline services under the `pipeline` profile.

### Build the pipeline runner image

```powershell
docker compose --profile pipeline build rag-runner
```

### Run pipeline scripts inside Docker

```powershell
# PDF extract -> normalize -> build -> chunk smoke test
docker compose --profile pipeline run --rm rag-test-pipeline

# Deterministic embedding/index-prep export
docker compose --profile pipeline run --rm rag-prepare-index-docs

# Retrieval evaluation report
docker compose --profile pipeline run --rm rag-eval-retrieval
```

### Optional: Azure indexing from Docker

This requires Azure identity and endpoint settings in `.env`, plus the same data-transfer approval gate used locally.

```powershell
docker compose --profile pipeline run --rm rag-index-azure
```

### Langfuse endpoint when running inside Docker

- For container-to-container tracing, the runner uses `http://langfuse-web:3000`.
- Override this by setting `LANGFUSE_DOCKER_BASE_URL` before running compose if you want to send traces to another Langfuse endpoint.
