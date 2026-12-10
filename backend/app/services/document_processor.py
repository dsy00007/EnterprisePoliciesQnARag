
import hashlib
from pathlib import Path

import pymupdf

from app.services.table_classifier import classify_candidate
from app.services.table_normalizer import normalize_table
from app.services.document_normalizer import normalize_document
from app.core.observability import observe_if_configured, update_current_span


@observe_if_configured(name="process_pdf", as_type="chain", capture_input=False, capture_output=False)
def process_pdf(pdf_path: str, document_metadata: dict | None = None):
    """
    Main PDF processing pipeline.

    1. Extract text page by page.
    2. Detect and classify tables.
    3. Normalize table data.
    4. Normalize document text.
    """

    pdf_path = Path(pdf_path)
    update_current_span(input={"source_type": pdf_path.suffix.lower()})

    document_metadata = document_metadata or {}
    file_hash = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    family_id = document_metadata.get("document_family_id", pdf_path.stem)

    extracted_pages = []
    extracted_tables = []

    with pymupdf.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            # Extract raw page text
            page_text = page.get_text("text", sort=True)

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text
            })

            # Detect table candidates
            finder = page.find_tables()

            for table_index, table in enumerate(
                finder.tables,
                start=1
            ):

                raw_rows = table.extract()

                classification = classify_candidate(raw_rows)

                normalized_rows = normalize_table(raw_rows)

                extracted_tables.append({
                    "table_id": f"page-{page_number}-table-{table_index}",
                    "page_number": page_number,
                    "classification": classification,
                    "raw_rows": raw_rows,
                    "normalized_rows": normalized_rows
                })

    # Normalize document text across pages
    normalized_paragraphs = normalize_document(extracted_pages)

    result = {
        "document_name": pdf_path.name,
        "document_family_id": document_metadata.get("document_family_id", family_id),
        "document_id": document_metadata.get("document_id", pdf_path.name),
        "document_version": document_metadata.get("document_version", "1"),
        "file_hash": file_hash,
        "approval_status": document_metadata.get("approval_status", "approved"),
        "lifecycle_status": document_metadata.get("lifecycle_status", "active"),
        "effective_from": document_metadata.get("effective_from"),
        "effective_to": document_metadata.get("effective_to"),
        "supersedes_document_id": document_metadata.get("supersedes_document_id"),
        "total_pages": len(extracted_pages),
        "raw_pages": extracted_pages,
        "normalized_paragraphs": normalized_paragraphs,
        "tables": extracted_tables
    }

    table_counts = {}
    for table in extracted_tables:
        classification = table["classification"]
        table_counts[classification] = table_counts.get(classification, 0) + 1

    update_current_span(
        output={
            "page_count": len(extracted_pages),
            "paragraph_count": len(normalized_paragraphs),
            "table_count": len(extracted_tables),
        },
        metadata={"table_counts_by_classification": table_counts},
    )
    return result
