
from pathlib import Path

from app.services.pdf_extractor import extract_pdf


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample-documents"
PDF_FILES = sorted(SAMPLE_DOCS_DIR.glob("*.pdf"))

if not PDF_FILES:
    raise FileNotFoundError(f"No PDF files found in: {SAMPLE_DOCS_DIR}")

OUTPUT_FOLDER = BASE_DIR / "extracted_samples"
OUTPUT_FOLDER.mkdir(exist_ok=True)


for pdf_path in PDF_FILES:

    print(f"Processing: {pdf_path.name}")

    extracted_pages = extract_pdf(pdf_path)

    markdown_parts = []

    for page in extracted_pages:
        markdown_parts.append(
            f"# Page {page['page_number']}\n\n{page['text']}"
        )

    markdown = "\n\n---\n\n".join(markdown_parts)

    output_path = OUTPUT_FOLDER / (
        pdf_path.stem + ".md"
    )

    output_path.write_text(
        markdown,
        encoding="utf-8"
    )

    print(f"Output saved: {output_path}")
    print(f"Extracted characters: {len(markdown)}")
