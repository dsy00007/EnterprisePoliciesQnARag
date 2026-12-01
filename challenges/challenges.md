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
