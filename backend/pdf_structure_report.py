
import pymupdf
from pathlib import Path

# Resolve paths from this file so execution works from any cwd.
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample-documents"
pdf_paths = sorted(SAMPLE_DOCS_DIR.glob("*.pdf"))

if not pdf_paths:
    raise FileNotFoundError(f"No PDF files found in: {SAMPLE_DOCS_DIR}")

for pdf_path in pdf_paths:
    print(f"\nPDF: {pdf_path.name}")

    try:
        with pymupdf.open(pdf_path) as doc:
            total_chars = 0
            total_tables = 0
            pages_with_tables = 0

            for page_number, page in enumerate(doc, start=1):
                text = page.get_text("text", sort=True)
                total_chars += len(text.strip())

                tables = page.find_tables()

                if tables.tables:
                    pages_with_tables += 1

                for table in tables.tables:
                    total_tables += 1

                    data = table.extract()
                    rows = len(data)
                    columns = max(
                        (len(row) for row in data),
                        default=0
                    )
                    non_empty_cells = sum(
                        1
                        for row in data
                        for cell in row
                        if cell and str(cell).strip()
                    )

                    print(
                        f"  Page {page_number}: "
                        f"Table {total_tables}, "
                        f"Dimensions={rows}x{columns}, "
                        f"Non-empty cells={non_empty_cells}"
                    )

            print(f"  Pages: {len(doc)}")
            print(f"  Text characters: {total_chars}")
            print(f"  Total tables: {total_tables}")
            print(f"  Pages with tables: {pages_with_tables}")

    except Exception as error:
        print(f"  Could not process PDF: {type(error).__name__}")
