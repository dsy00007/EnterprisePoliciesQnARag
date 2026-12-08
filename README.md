# Enterprise RAG

Project scaffold for an enterprise-grade Retrieval-Augmented Generation (RAG) system.

## How This README Is Maintained

This README is updated step-by-step by the teacher workflow to reflect:
1. planned architecture,
2. what has been implemented,
3. and progress from [architecture/learning-spec.md](architecture/learning-spec.md).

## Planned Architecture (From Day 1)

The system is designed as two clearly separated paths:

- **Ingestion path (write side)**: PDFs -> extraction/OCR -> chunking -> embeddings -> indexing.
- **Query path (read side)**: user question -> retrieval -> grounded answer with citations.

High-level components:
- **Frontend**: chat UI for questions, answers, and citations.
- **Backend (FastAPI)**: APIs and orchestration.
- **RAG core**: retrieval, reranking, grounded generation, and fallback behavior.
- **Data/search plane**: vector/hybrid search + embedding/generation providers.
- **Cross-cutting guardrails**: auth, observability, evaluation, and safety checks.

## Learning Progress Snapshot

Source of truth: [architecture/learning-spec.md](architecture/learning-spec.md)

- **Phase 1 complete items**: 1.1
- **Phase 4 complete items**: 4.1, 4.2, 4.3, 4.4
- **Phase 5 complete items**: 5.1
- All other items are still pending.

## What Has Been Done So Far (Step-Wise)

1. **Collection profiling (1.1)**
   - Analyzed representative PDF samples and collection characteristics before scaling.

2. **Baseline chunking (4.1)**
   - Implemented first chunking strategy to split extracted content into retrieval-friendly units.

3. **Metadata-aware chunk enrichment (4.2)**
   - Added metadata per chunk (document identity and page/context signals) to support citations.

4. **Index schema definition (4.3)**
   - Defined fields needed for retrieval and traceability (chunk text + metadata + vector fields).

5. **Chunk quality validation (4.4)**
   - Validated chunk usefulness on sample queries to confirm retrieval readiness.

6. **Gemini embeddings + ChromaDB indexing (5.1)**
   - Added embedding generation and persistent Chroma indexing for chunk vectors and metadata.

## Current Indexing Command (5.1)

Use Gemini embeddings (`gemini-embedding-001`) and persist vectors in ChromaDB:

1. Ensure `GEMINI_API_KEY` is set in `.env`.
2. Install backend dependencies from [backend/requirements.txt](backend/requirements.txt).
3. Run:

```powershell
python backend/scripts/index_chunks_to_chroma.py --confirm-upload
```

This command:
- embeds each chunk with Gemini,
- writes an index-ready JSONL with vectors for reference,
- and upserts vectors + metadata into a persistent Chroma collection.
