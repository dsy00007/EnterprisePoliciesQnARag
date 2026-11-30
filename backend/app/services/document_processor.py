
from pathlib import Path

import pymupdf

from app.services.table_classifier import classify_candidate
from app.services.table_normalizer import normalize_table
from app.services.document_normalizer import normalize_document


def process_pdf(pdf_path: str):
    """
    Main PDF processing pipeline.

    1. Extract text page by page.
    2. Detect and classify tables.
    3. Normalize table data.
    4. Normalize document text.
    """

    pdf_path = Path(pdf_path)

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

    return {
        "document_name": pdf_path.name,
        "total_pages": len(extracted_pages),
        "raw_pages": extracted_pages,
        "normalized_paragraphs": normalized_paragraphs,
        "tables": extracted_tables
    }
