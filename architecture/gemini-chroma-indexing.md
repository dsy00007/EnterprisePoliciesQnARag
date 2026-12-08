# Gemini embedding + ChromaDB indexing

This indexing path uses Gemini embeddings and persists vectors in ChromaDB.

## Required settings

Add these to the ignored `.env`:

```dotenv
GEMINI_API_KEY=<your-api-key>
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_EMBEDDING_DIMENSIONS=<optional-expected-dimension>
CHROMA_COLLECTION_NAME=enterprise-policies-chunks
CHROMA_PERSIST_DIRECTORY=backend/chroma_db
```

`GEMINI_API_KEY` is required. Other settings are optional.

## Run indexing

From repository root:

```powershell
python backend/scripts/index_chunks_to_chroma.py --confirm-upload
```

The command:
- embeds chunk text using `gemini-embedding-001`,
- saves an index-ready JSONL artifact with vectors for reference,
- stores ids/content/metadata/vectors in ChromaDB.

## Notes before running

- Confirm the document boundary before sending chunk text to Gemini.
- Keep ingestion separate from query serving; this script belongs to ingestion only.
- Validate retrieval quality after re-indexing (hit@k, precision, recall).