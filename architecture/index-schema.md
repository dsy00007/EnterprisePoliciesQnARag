# Chunk Index Schema (Step 4.3)

## Index Overview

- Index name: `enterprise-policies-chunks`
- Purpose: Hybrid retrieval across policy text and table chunks
- Source artifact: `backend/extracted_samples/*.chunks.json`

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

| Field name | Source in chunk JSON | Type | Purpose | Retrieval mode |
|---|---|---|---|---|
| `chunk_id` | `chunk_id` | `Edm.String` | Unique key per chunk | `key`, `filterable` |
| `chunk_index` | `chunk_index` | `Edm.Int32` | Preserve chunk order inside document | `filterable`, `sortable` |
| `document_id` | `document_id` | `Edm.String` | Group chunks by source document | `filterable`, `facetable` |
| `document_name` | `document_name` | `Edm.String` | Human-friendly source display | `searchable`, `filterable`, `facetable` |
| `content` | `content` | `Edm.String` | Main retrieval text | `searchable` |
| `content_type` | `content_type` | `Edm.String` | Paragraph/table filtering | `filterable`, `facetable` |
| `source_pages` | `source_pages` | `Collection(Edm.Int32)` | Exact page attribution | `filterable`, `facetable` |
| `page_start` | `page_start` | `Edm.Int32` | Page range lower bound | `filterable`, `sortable` |
| `page_end` | `page_end` | `Edm.Int32` | Page range upper bound | `filterable`, `sortable` |
| `section_hint` | `section_hint` | `Edm.String` | Section-level cue for ranking/explanations | `searchable` |
| `table_classification` | `table_classification` | `Edm.String` | Table subtype filtering (`glossary`, `business_table`) | `filterable`, `facetable` |
| `source_element_id` | `source_element_id` | `Collection(Edm.String)` | Traceability to source paragraph/table elements | `filterable` |
| `content_vector` | Embedding from `content` | `Collection(Edm.Single)` | Vector similarity search | `vector` (dimensions model-dependent, e.g. 1536/3072) |

## Hybrid Retrieval Notes

- Keyword search fields: `content`, `section_hint`, `document_name`
- Filter-first fields: `document_id`, `content_type`, `table_classification`, `page_start`, `page_end`, `source_pages`
- Vector field: `content_vector` should be generated from normalized `content`
- Keep one unified index for both paragraph and table chunks; use `content_type` and `table_classification` for targeted filtering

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
