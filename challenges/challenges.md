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

### CH-005: Missing unified traceability across ingestion and evaluation runs

- **Status:** Investigating
- **Area:** Retrieval
- **Symptom:** Pipeline scripts produced artifacts and metrics, but there was no shared tracing context to analyze run-level behavior or compare experiments quickly.
- **Impact:** Slower debugging loop for retrieval and ingestion changes and weak production-readiness for post-launch incident analysis.
- **Evidence:** No Langfuse setup or instrumentation existed in backend core and script entry points.
- **Baseline:** Local outputs only (console and JSON artifacts), no trace spans or run-linked scores.
- **Change:** Added optional Langfuse observability utility at `backend/app/core/observability.py` and instrumented `evaluation/run_ragas_retrieval_eval.py` and `backend/tests/test_embedding_index_prep.py` with metadata-only spans and trace scores.
- **Experiment:** 2026-12-05 local validation with tracing disabled by default unless Langfuse credentials are provided.
- **Result:** Instrumentation paths are active and safe-by-default (no content capture); trace emission is controlled by environment variables.
- **Follow-up:** Instrument query API generation path when Phase 6 starts and ingestion pipeline internals during Phase 5.2 to 5.3.
- **Related learning step:** Phase 5.1 and Phase 10.1

#### 2026-12-06 self-host endpoint configuration

- **Change:** Defaulted the SDK endpoint to `http://localhost:3000`, while preserving `LANGFUSE_HOST` override for another self-hosted endpoint; documented the local operator workflow in `architecture/langfuse-adoption-plan.md`.
- **Experiment:** Validated local default and custom endpoint override; ran Ragas retrieval evaluation without Langfuse credentials.
- **Result:** Both endpoint checks passed and evaluation completed with `hit@3 = 1.0`. No self-hosted Langfuse server has been deployed by this repository yet.
- **Follow-up:** Start the official Langfuse self-host deployment, create project API keys, and confirm traces appear in the UI.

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
