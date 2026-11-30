## Validation Results – Sample PDF Assessment

Two representative PDFs were evaluated using PyMuPDF table detection.

### Employee Superannuation

- Page 1: Candidate region identified as document metadata/header, not a business table.
- Page 2: Genuine Items/Descriptions table (6 × 2).
- Page 3: Genuine responsibility matrix (6 × 6).
- Page 3: Genuine revision-history table (2 × 5).
- Page 3: Repeated document metadata/header (4 × 4).

### Employee Leave Policy

- Page 1: Candidate region contains document metadata and table of contents. Preserve as text/navigation.
- Page 2: Repeated metadata header (4 × 4).
- Page 2: Genuine glossary/definitions structure (11 × 2).
- Pages 3–5: Repeated document metadata headers.
- Page 6: Genuine revision-history table (13 × 8 detected cells).
- Page 6: Genuine RASIC responsibility matrix (8 × 10 detected cells).

### Updated conclusions

1. PyMuPDF table detection identifies candidate regions, not necessarily semantic tables.
2. Column count alone cannot classify a candidate.
3. Merged cells and fragmented rows require additional handling.
4. Glossaries and key-value structures must retain their relationships.
5. Repeated document metadata should be handled separately from page content.
6. Genuine tables must preserve logical headers, rows and cell relationships.
7. Raw page-level text remains the source of truth for validation and citations.

**Decision:** Continue with a text-first extraction baseline. Implement table extraction as a separate, validated component rather than automatically converting all detected candidates into Markdown tables.
