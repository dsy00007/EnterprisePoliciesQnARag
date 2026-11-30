
import pymupdf as fitz
from pathlib import Path


def extract_pdf(pdf_path: str) -> str:
    """
    Extract text from a PDF page by page.
    Preserve page boundaries and reading order.
    No table detection or content removal in this version.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_pages = []

    with fitz.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            # Extract text in reading order
            page_text = page.get_text("text", sort=True)

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text.strip()
            })

    return extracted_pages
