# Chunk Index Contract (Step 4.3)

## Index Overview

- Logical collection/index name: `enterprise-policies-chunks`
- Purpose: Store paragraph and table chunks for text, vector, hybrid, and filtered retrieval
- Source artifact: `backend/extracted_samples/*.chunks.json`
- Current local implementation: ChromaDB collection
- Enterprise target implementation: Azure AI Search index

Step 4.3 defines fields shared by both backends. It is not a deployment of ChromaDB or Azure AI Search.

## Design Decisions (Enterprise Defaults)

1. Keep both `source_pages` and `page_start/page_end`.
	- `source_pages` preserves exact citation provenance.
	- `page_start/page_end` enables efficient range filtering and sorting.

2. Keep `section_hint` as searchable only (not filterable) for now.
	- Section hints are useful ranking/context signals.
	- Avoid high-cardinality filter usage until hints are normalized.

3. Use one unified index for paragraph + table chunks.
	- Keep query simplicity and operational cost lower.
	- Use `content_type` and `table_classification` for targeted filtering.

4. Revisit split-index approach only if retrieval latency/quality metrics justify separation.

## Field Mapping

| Field name | Source in chunk JSON | Logical type | Purpose | Usage |
|---|---|---|---|---|
| `chunk_id` | `chunk_id` | String | Unique key per chunk | Chroma ID / Azure key |
| `chunk_index` | `chunk_index` | Integer | Preserve chunk order inside document | Metadata / filter and sort where supported |
| `document_id` | `document_id` | String | Group chunks by source document | Metadata / filter |
| `document_name` | `document_name` | String | Human-friendly source display | Metadata / text search |
| `content` | `content` | String | Main retrieval text | Chroma document / Azure searchable text |
| `content_type` | `content_type` | String | Paragraph/table filtering | Metadata / filter |
| `source_pages` | `source_pages` | Integer collection | Exact page attribution | Serialized metadata in Chroma / collection in Azure |
| `page_start` | `page_start` | Integer | Page range lower bound | Metadata / filter and sort |
| `page_end` | `page_end` | Integer | Page range upper bound | Metadata / filter and sort |
| `section_hint` | `section_hint` | String | Section-level cue | Metadata / text search |
| `table_classification` | `table_classification` | String | Table subtype filtering (`glossary`, `business_table`) | Metadata / filter |
| `source_element_id` | `source_element_id` | String collection | Traceability to source paragraph/table elements | Serialized metadata in Chroma / collection in Azure |
| `content_vector` | Embedding from `content` | Float vector | Semantic similarity search | Chroma embedding / Azure vector field |

## Backend Mapping

- ChromaDB stores `chunk_id` as the collection ID, `content` as the document, `content_vector` as the embedding, and the remaining fields as metadata.
- Azure AI Search would map the same contract to searchable text fields, filterable metadata fields, and a `Collection(Edm.Single)` vector field.
- Neither backend is chosen by Step 4.3 alone; 4.3 defines the common contract before an embedding backend and vector store are selected.

## Retrieval Notes

- Text search fields: `content`, `section_hint`, `document_name`
- Filter fields: `document_id`, `content_type`, `table_classification`, `page_start`, `page_end`, `source_pages`
- Vector field: `content_vector`, generated from normalized `content`
- Keep one unified collection/index for paragraph and table chunks; use `content_type` and `table_classification` for targeted filtering

## Sample Filter Queries

1) Only glossary tables

- OData filter: `content_type eq 'table' and table_classification eq 'glossary'`

2) Only chunks touching page range 3-4

- OData filter: `page_start le 4 and page_end ge 3`

3) Only paragraph chunks from one document

- OData filter: `document_id eq '2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.pdf' and content_type eq 'paragraph'`

## Validation Checklist

- Every chunk has required metadata fields present
- `page_start` equals minimum of `source_pages`
- `page_end` equals maximum of `source_pages`
- `table_classification` is null for paragraph chunks
- `source_element_id` is non-empty for all chunks
