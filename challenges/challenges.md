# RAG Challenges and Experiment Log

This file is the challenge/change tracker for the Enterprise RAG project. It records known PDF, normalization, chunking, retrieval, and answer-quality issues plus the experiments used to address them.

## How to Update

- Add or update an entry whenever ingestion or retrieval behavior changes.
- Link changes to the smallest relevant tests, sample documents, or evaluation evidence.
- Record both resolved and unresolved states; do not delete historical entries.
- Prefer a new experiment entry for a change, rather than overwriting the original baseline.

## Entry Template

### CH-###: <short challenge name>

- **Status:** Open | Investigating | Resolved | Reopened
- **Area:** Extraction | Normalization | Chunking | Metadata | Table Handling | Retrieval | Answer Generation | Evaluation
- **Symptom:** <what was observed>
- **Impact:** <retrieval or answer quality impact>
- **Evidence:** <file path, test output, sample page, metric, or query>
- **Baseline:** <previous behavior and/or configuration>
- **Change:** <code, strategy, or configuration change>
- **Experiment:** <date and validation approach>
- **Result:** <before/after evidence>
- **Follow-up:** <remaining risks or next action>
- **Related learning step:** <e.g. Phase 3.3 or 4.1>

## Active Challenges

### CH-006: Azure embedding and Search indexing not connected

- **Status:** Investigating
- **Area:** Retrieval
- **Symptom:** Index-ready chunks used deterministic local hash vectors and were not uploaded to Azure AI Search.
- **Impact:** Vectors cannot support semantic retrieval, and the Azure index cannot serve the query path.
- **Evidence:** No Azure/OpenAI/Search settings are present in the ignored `.env`; offline fake-client test passes, but no cloud upload has been made.
- **Baseline:** Local index-prep produced 9 records with 64-dimensional deterministic vectors; no Azure Search adapter existed.
- **Change:** Added an Entra-authenticated Azure OpenAI embedder, classic Azure AI Search schema/indexer pinned to GA data-plane API `2026-10-01`, merge-or-upload batching, explicit `--confirm-upload` gate, Langfuse metadata-only trace, and offline fake-client tests.
- **Experiment:** 2026-12-06 ran `python backend/tests/test_azure_search_indexer.py`, checked CLI help and upload gating, verified current Microsoft Learn contracts for index create/update and document indexing, and checked Azure configuration presence without printing values.
- **Result:** Offline tests passed for embedding response ordering, dimension-aligned HNSW schema, batched upsert, and refusing a mismatched existing-index dimension. The CLI blocks transfer without explicit confirmation. No `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, or `AZURE_SEARCH_ENDPOINT` settings are present; no Azure writes were attempted.
- **Follow-up:** Add endpoint/deployment settings to ignored `.env`, sign in with `az login`, confirm the identity's scoped roles and corpus boundary, then run `python backend/scripts/index_chunks_to_azure_search.py --confirm-upload` and verify the index contents.
- **Related learning step:** Phase 5.1

### CH-005: Missing unified traceability across ingestion and evaluation runs

- **Status:** Investigating
- **Area:** Retrieval
- **Symptom:** Pipeline scripts produced artifacts and metrics, but there was no shared tracing context to analyze run-level behavior or compare experiments quickly.
- **Impact:** Slower debugging loop for retrieval and ingestion changes and weak production-readiness for post-launch incident analysis.
- **Evidence:** Self-hosted Langfuse observations API returned the instrumented ingestion and evaluator traces using the official CLI.
- **Baseline:** Local outputs only (console and JSON artifacts), no trace spans or run-linked scores.
- **Change:** Added optional Langfuse setup in `backend/app/core/observability.py`, including loading the ignored project `.env`, the local self-host default, and stable service naming. Added nested ingestion and retrieval evaluator observations with explicit, minimal input/output and evaluation scores.
- **Experiment:** 2026-12-06 ran `backend/tests/test_chunking_pipeline.py`, `backend/tests/test_embedding_index_prep.py`, and `evaluation/run_ragas_retrieval_eval.py`; fetched observations and scores through the self-hosted Langfuse CLI.
- **Result:** Ingestion trace `414f3c29e999dca6d39f7cefff620f8f` has root plus nested processing/build/chunk observations. Evaluator trace `93de29903f3a175fcead5f6c81edd49d` has five retrieval children and persisted scores: hit@3 1.0, precision 0.333, recall 1.0. Inputs/outputs exclude PDF text and filenames; service name is `enterprise-rag`.
- **Follow-up:** Instrument query API and model generations when Phase 6 is implemented; add session/user identifiers only when those contracts exist.
- **Related learning step:** Phase 5.1 and Phase 10.1

#### 2026-12-06 self-host endpoint configuration

- **Change:** Defaulted the SDK endpoint to `http://localhost:3000`, while preserving `LANGFUSE_HOST` override for another self-hosted endpoint; documented the local operator workflow in `architecture/langfuse-adoption-plan.md`.
- **Experiment:** Validated local default and custom endpoint override; ran Ragas retrieval evaluation without Langfuse credentials, then verified trace delivery after the user's self-hosted Compose deployment started.
- **Result:** Endpoint checks passed and the self-hosted UI is reachable at `http://localhost:3000`.
- **Follow-up:** Use the self-hosted trace records as evidence for ongoing instrumentation work.

#### 2026-12-07 trace audit against Langfuse best practices

- **Baseline:** Azure OpenAI embedding calls were untraced (no model, token usage, or cost); observation names mixed snake_case nouns (`azure_search_indexing`, `ragas_retrieval_eval`); eval run root was typed `evaluator` with flat retriever children and no ground truth; no environment, trace name, or tags; index-prep smoke test root was mistyped `embedding`.
- **Change:** Added `embed-texts` `embedding` observations per Azure OpenAI batch (model from response, deployment in metadata, `usage_details` from `prompt_tokens`; counts only, no text). Added `build-index-documents` and `upload-documents` spans under `index-chunks`. Restructured eval into `evaluate-retrieval` → `evaluate-query` (expected IDs in metadata) → `retrieve-chunks` (retrieved IDs, scores, pages) plus `score-retrieval-ragas` evaluator. Renamed observations verb-first kebab-case; defaulted `LANGFUSE_TRACING_ENVIRONMENT=development`; added `trace_attributes()`/`start_observation()` no-op-safe helpers. Trace catalogue documented in `architecture/langfuse-adoption-plan.md`.
- **Experiment:** Ran `test_azure_search_indexer.py`, `test_chunking_pipeline.py`, `test_embedding_index_prep.py`, `test_document_normalizer.py`, `test_document_processor.py`, `test_table_normalizer.py`, and `run_ragas_retrieval_eval.py`; fetched observations/scores with `npx @langfuse/cli api observations list` and `api scores list`; ran a fake-usage embedding smoke trace.
- **Result:** All scripts pass; retrieval metrics unchanged (hit@3 1.0, precision 0.333, recall 1.0). Eval trace `fc90421e3bbf80c07b45f1fed1ae9ab9` has `development` env, tags `evaluation`/`retrieval`, 5 `evaluate-query` spans with retriever children, evaluator span, and 3 scores. Embedding smoke trace `c5cd47f87b70ab8d8308e73d086f2c8e` recorded model `text-embedding-3-small`, 42 input tokens, cost computed automatically. Dimension-mismatch run recorded `index-chunks` at level `ERROR` with status message.
- **Follow-up:** Verify a real Azure embedding trace once CH-006 settings exist; add `generation` observations with prompt linkage, `session_id`, and `user_id` when the Phase 6 query/answer path exists.

#### 2026-12-08 containerized pipeline runner

- **Baseline:** Langfuse services were containerized, but ingestion/evaluation scripts still required local Python venv execution.
- **Change:** Added `backend/Dockerfile.runner` (Python 3.12 + `backend/requirements.txt`) and pipeline profile services in `docker-compose.yml`: `rag-runner`, `rag-test-pipeline`, `rag-prepare-index-docs`, `rag-eval-retrieval`, and `rag-index-azure`. The runner mounts the repository and sets `PYTHONPATH=/workspace/backend`.
- **Experiment:** Ran `docker compose --profile pipeline config` and `docker compose --profile pipeline build rag-runner`.
- **Result:** Compose includes the new services and resolves runner environment (`LANGFUSE_BASE_URL=http://langfuse-web:3000`, `PYTHONPATH=/workspace/backend`); runner image build completes for this repository.
- **Follow-up:** For Azure indexing in Docker, provide non-interactive Azure credential configuration for the container host/session, then execute `rag-index-azure`.

### CH-004: No embedding/index loading baseline for retrieval phase

- **Status:** Investigating
- **Area:** Retrieval
- **Symptom:** Pipeline had chunks and metadata but no generated vectors or index-ready export for retrieval path development.
- **Impact:** Phase 5 work (hybrid retrieval and reranking) could not be validated incrementally.
- **Evidence:** No embedding or index preparation service existed under `backend/app/services/`.
- **Baseline:** Retrieval quality checks used chunk IDs only; no vector field in index-ready records.
- **Change:** Added deterministic local embedder (`backend/app/services/embedder.py`) and index document builder (`backend/app/services/index_prep.py`), plus smoke test/export script (`backend/tests/test_embedding_index_prep.py`).
- **Experiment:** 2026-12-02 run of `python backend/tests/test_embedding_index_prep.py`.
- **Result:** Produced 9 index-ready JSONL records with `content_vector` dimension 64 at `backend/extracted_samples/2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.index-ready.jsonl`.
- **Follow-up:** Replace deterministic vectors with Azure OpenAI embeddings and wire Azure AI Search upload adapter.
- **Related learning step:** Phase 5.1

### CH-003: Retrieval quality baseline is manual and not metricized

- **Status:** Open
- **Area:** Evaluation
- **Symptom:** Top chunk checks were done manually or with ad hoc scripts, with no repeatable metric output.
- **Impact:** Hard to detect regressions in retrieval changes across chunking or metadata updates.
- **Evidence:** No Ragas retrieval report artifact existed under `evaluation/results/` before this change.
- **Baseline:** Manual top-chunk validation for five sample questions.
- **Change:** Added `evaluation/gold/retrieval_gold_leave_policy.json` and `evaluation/run_ragas_retrieval_eval.py` to compute ID-based context precision/recall and hit@k.
- **Experiment:** 2026-12-01 local run using chunk artifact `backend/extracted_samples/2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.chunks.json`.
- **Result:** Baseline report created at `evaluation/results/ragas_retrieval_eval.json` with `hit@3 = 1.0`, `id_based_context_precision = 0.333`, and `id_based_context_recall = 1.0` over 5 queries.
- **Follow-up:** Expand gold set to at least 30 queries and target precision increase by improving retriever ranking and metadata filters.
- **Related learning step:** Phase 4.4

### CH-002: Missing chunk-level provenance metadata

- **Status:** Resolved
- **Area:** Metadata
- **Symptom:** Chunks lacked explicit page range, section hints, and source element IDs, making retrieval diagnostics and citation tracing harder.
- **Impact:** Lower explainability and weaker filtering/reranking inputs.
- **Evidence:** `backend/tests/test_chunking_pipeline.py` output before change showed only `source_pages` and no page range/section metadata.
- **Baseline:** Chunk objects contained `chunk_id`, `content`, `content_type`, and `source_pages` only.
- **Change:** Added `chunk_index`, `page_start`, `page_end`, `section_hint`, `table_classification`, and `source_element_id` to chunk payloads in `backend/app/services/chunking.py`; added validation assertions in `backend/tests/test_chunking_pipeline.py`.
- **Experiment:** 2026-11-30 run of `python backend/tests/test_chunking_pipeline.py` with artifact persistence enabled.
- **Result:** `backend/extracted_samples/*chunks.json` now includes enriched metadata for every chunk; test assertions pass.
- **Follow-up:** Improve `section_hint` quality for long bullet-heavy paragraphs and add retrieval-side filters using `table_classification`.
- **Related learning step:** Phase 4.2

### CH-001: Placeholder for first recorded challenge

- **Status:** Open
- **Area:** General
- **Symptom:** No project-specific challenge recorded yet.
- **Impact:** Unknown until an issue is reproduced and linked to evidence.
- **Evidence:** None.
- **Baseline:** Not established.
- **Change:** None.
- **Experiment:** None.
- **Result:** Pending.
- **Follow-up:** Replace this placeholder with the first real ingestion or retrieval challenge, or remove it after adding a real entry.
- **Related learning step:** TBD
