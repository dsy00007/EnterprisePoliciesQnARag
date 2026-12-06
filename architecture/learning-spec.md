# Enterprise RAG Learning Spec

This file is the project learning contract and progress tracker.
The teaching agent advances one step at a time and marks completion after implementation + Q&A confirmation.

## How Completion Works
- A step is complete only when implementation exists and user confirms understanding/practice.
- The teacher agent asks checkpoint questions before marking complete.
- Progress is recorded by changing [ ] to [x].

## Phase 1: Foundations And Scope
- [x] 1.1 Analyze representative PDF sample set and collection profile
- [ ] 1.2 Define use cases and non-goals for the chatbot
- [ ] 1.3 Document functional requirements (search, citations, fallback)
- [ ] 1.4 Define non-functional requirements (latency, reliability, security)
- [ ] 1.5 Finalize target architecture and pattern map

## Phase 2: Environment And Baseline Architecture
- [ ] 2.1 Bootstrap backend structure (FastAPI + app layers)
- [ ] 2.2 Add configuration and secrets boundaries
- [ ] 2.3 Define core interfaces (extractor, chunker, embedder, retriever)
- [ ] 2.4 Add local dev scripts and first smoke tests

## Phase 3: Ingestion Pipeline
- [ ] 3.1 Implement PDF text extraction (PyMuPDF first)
- [ ] 3.2 Add OCR fallback path for scanned PDFs
- [ ] 3.3 Normalize metadata (doc id, page, section, category)
- [ ] 3.4 Build pipeline orchestration with retries and dead-letter handling

## Phase 4: Chunking And Index Design
- [x] 4.1 Implement baseline chunking strategy
- [x] 4.2 Add metadata-aware chunk enrichment
- [x] 4.3 Define index schema for hybrid retrieval
- [x] 4.4 Validate chunk quality on sample queries

## Phase 5: Embeddings And Retrieval
- [ ] 5.1 Generate embeddings and load Azure AI Search index
- [ ] 5.2 Implement hybrid retrieval (keyword + vector)
- [ ] 5.3 Add reranking and result scoring diagnostics
- [ ] 5.4 Define retrieval quality thresholds

## Phase 6: Answer Generation API
- [ ] 6.1 Build query API flow (rewrite, retrieve, answer)
- [ ] 6.2 Enforce citation-grounded response contract
- [ ] 6.3 Add insufficient-evidence fallback behavior
- [ ] 6.4 Add request/response schemas and error handling

## Phase 7: Frontend Chat Experience
- [ ] 7.1 Build chat UI with streaming responses
- [ ] 7.2 Show citations with document + page links
- [ ] 7.3 Add feedback capture (thumbs up/down + reason)
- [ ] 7.4 Add session history UX basics

## Phase 8: Security And Guardrails
- [ ] 8.1 Add authentication and role mapping
- [ ] 8.2 Add authorization filters for document access
- [ ] 8.3 Add prompt injection and jailbreak defenses
- [ ] 8.4 Add content and policy safety checks

## Phase 9: Evaluation Framework
- [ ] 9.1 Build gold test set (queries, expected sources, expected answers)
- [ ] 9.2 Integrate Ragas metrics pipeline
- [ ] 9.3 Integrate DeepEval scenario tests
- [ ] 9.4 Add regression gate thresholds in CI

## Phase 10: Monitoring And Operations
- [ ] 10.1 Add OpenTelemetry tracing end-to-end
- [ ] 10.2 Add Phoenix traces for retrieval and generation
- [ ] 10.3 Add dashboards for latency, quality, and failures
- [ ] 10.4 Add runbooks and incident response checklist

## Phase 11: Production Hardening
- [ ] 11.1 Add caching, batching, and throughput tuning
- [ ] 11.2 Add cost controls and token budget policies
- [ ] 11.3 Add backup/reindex strategy
- [ ] 11.4 Complete deployment and post-deploy validation

## Definition Of Program Completion
- [ ] All phases complete with evidence
- [ ] End-to-end demo: ingest -> retrieve -> answer -> cite
- [ ] Evaluation meets defined acceptance thresholds
- [ ] Monitoring and guardrails active in deployed environment
