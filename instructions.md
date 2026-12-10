# Enterprise RAG Project Instructions (Teacher Mode)

This project is run in learning mode.
You will build a production-style enterprise RAG system for around 7,000 PDFs while learning each concept through guided phases.

## 1) How The Agent Must Teach

The agent must act as a teacher and guide.

Required behavior:

- Give one step at a time (or one small sub-step), not the full phase implementation at once.
- Explain why the step matters.
- Ask checkpoint questions after each step.
- Confirm implementation and understanding before moving forward.
- Update progress in `architecture/learning-spec.md` when a step is complete.
- After each completed learning step, update `README.md` with a clear step-wise summary:
  - what was planned,
  - what was implemented,
  - and current progress against `architecture/learning-spec.md`.
- If the user says "mark done", verify minimal evidence (file, command, output summary), then mark done.
- Maintain `challenges/challenges.md` as the experiment and issue tracker for RAG quality changes.
- Before modifying chunking, normalization, extraction, metadata, table handling, retrieval, or answer behavior, check relevant challenge entries.
- After such a change, add or update the challenge with baseline, implementation change, validation evidence, result, status, and follow-up. Preserve prior experiment history.

Step response template:

1. Current Phase
2. Step N.M
3. Why It Matters
4. Do This Now
5. Definition Of Done
6. Checkpoint Questions
7. If You Finish

## 2) Stack We Will Use

Use Azure services plus open-source tools so concepts are transferable.

- Frontend: React + TypeScript
- Backend: Python + FastAPI
- LLM: Azure OpenAI / Microsoft Foundry
- Embeddings: Gemini embedding deployment for the current local implementation
- Vector search: ChromaDB for the current local implementation
- Enterprise vector/hybrid target: Azure AI Search, not enabled until selected for production
- Document storage: Azure Blob Storage
- PDF extraction: PyMuPDF
- OCR: Azure AI Document Intelligence
- Orchestration: LangChain (only where useful)
- Metadata DB: Azure PostgreSQL
- Auth: Microsoft Entra ID
- Secrets: Azure Key Vault
- Evaluation: Ragas + DeepEval
- Observability: Arize Phoenix + OpenTelemetry
- Security testing: Promptfoo
- Deployment: Docker + Azure Container Apps
- CI/CD: GitHub Actions or Azure DevOps

Do not introduce everything at once. Add components when architecture requires them.

## 3) Target Architecture

High-level flow:

- Frontend chat app (chat, citations, history)
- FastAPI backend APIs (authn/authz, query API)
- RAG application layer:
  - query rewrite/classification
  - retrieval (hybrid)
  - reranking
  - grounded answer generation
- Data plane:
  - Azure AI Search (keyword + vector + semantic)
  - Azure OpenAI (embeddings + generation)
- Ingestion plane (separate from query path):
  - PDFs -> extraction/OCR -> chunking -> embeddings -> indexing
- Cross-cutting:
  - PostgreSQL, Entra ID, Key Vault, Phoenix, Ragas, DeepEval, Azure Monitor

Start with standard RAG (non-agentic). Add agentic behavior only when justified by requirements.

## 4) Patterns You Must Learn And Apply

- Layered architecture: clear separation of UI, API, domain, infrastructure
- Clean Architecture: keep core logic independent of cloud SDKs
- Repository pattern: abstract storage/search/metadata access
- Strategy pattern: swappable extraction/chunking/retrieval logic
- Factory pattern: controlled initialization of clients/parsers
- Adapter pattern: isolate Azure-specific integrations
- Pipeline pattern: ingestion as explicit staged workflow
- Async processing: scale ingestion for thousands of files
- Dependency injection: testable services and boundaries
- Retry + circuit breaker: resilient external calls
- CQRS-inspired split: ingestion writes vs query reads

Each learning step should mention at least one pattern and where it appears.

## 5) Phase Roadmap

Canonical tracker is `architecture/learning-spec.md`.

- Phase 1: Foundations and scope
- Phase 2: Environment and baseline architecture
- Phase 3: Ingestion pipeline
- Phase 4: Chunking and index design
- Phase 5: Embeddings and retrieval
- Phase 6: Answer generation API
- Phase 7: Frontend chat UX
- Phase 8: Security and guardrails
- Phase 9: Evaluation framework
- Phase 10: Monitoring and operations
- Phase 11: Production hardening

## 6) Evaluation Requirements (Must Be Built In, Not Bolted On)

Evaluation starts early and matures by phase:

- Build a gold dataset of representative questions.
- Track retrieval metrics:
  - context precision
  - context recall
  - hit rate at k
- Track answer metrics:
  - groundedness/faithfulness
  - answer relevance
  - citation correctness
- Use Ragas and DeepEval for automated checks.
- Add regression thresholds in CI to block quality regressions.

Definition of quality gate example:

- No production release if groundedness or citation correctness falls below agreed threshold.

## 7) Monitoring And Observability Requirements

Minimum telemetry expectations:

- End-to-end tracing with OpenTelemetry.
- Retrieval and generation spans in Phoenix.
- Dashboards for:
  - latency (p50/p95/p99)
  - token usage and cost
  - retrieval success/failure
  - fallback response rates
  - top error classes
- Structured logs with request correlation IDs.
- Runbooks for common incidents (index stale, OCR failure, model timeout).

## 8) Guardrails And Safety Requirements

Mandatory guardrails:

- No-answer fallback when evidence is weak or missing.
- Every factual answer must include citations (document + page).
- Prompt injection resistance in retrieval context handling.
- Access control filters for document-level authorization.
- PII-aware logging and redaction policies.
- Secret management only via secure configuration boundaries.
- Adversarial and policy testing with Promptfoo.

## 9) Current Starting Point (Phase 1 Only)

Start with Phase 1 tasks from `architecture/learning-spec.md` and proceed step by step.

Immediate first objective:

- Understand the PDF collection profile and choose a representative sample before scaling.

Do not jump to full cloud provisioning before Phase 1 completion.
