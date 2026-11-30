
import pymupdf
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample-documents"
PDF_FILES = sorted(SAMPLE_DOCS_DIR.glob("*.pdf"))

if not PDF_FILES:
    raise FileNotFoundError(f"No PDF files found in: {SAMPLE_DOCS_DIR}")

def intersection_area(a, b):
    x0 = max(a[0], b[0])
    y0 = max(a[1], b[1])
    x1 = min(a[2], b[2])
    y1 = min(a[3], b[3])

    if x1 <= x0 or y1 <= y0:
        return 0

    return (x1 - x0) * (y1 - y0)


for pdf_path in PDF_FILES:
    print(f"\nPDF: {pdf_path.name}")

    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):

            tables = page.find_tables()
            blocks = page.get_text("blocks")

            text_blocks = [
                block for block in blocks
                if len(block) > 6
                and isinstance(block[4], str)
                and block[4].strip()
            ]

            if not tables.tables:
                continue

            print(f"\nPage {page_number}")
            print(f"Text blocks: {len(text_blocks)}")
            print(f"Detected tables: {len(tables.tables)}")

            for index, table in enumerate(tables.tables, start=1):
                table_box = table.bbox
                table_area = (
                    (table_box[2] - table_box[0])
                    * (table_box[3] - table_box[1])
                )

                overlapping_blocks = 0

                for block in text_blocks:
                    block_box = block[:4]
                    overlap = intersection_area(
                        block_box, table_box
                    )

                    if overlap > 0:
                        overlapping_blocks += 1

                data = table.extract()

                print(
                    f" Table {index}: "
                    f"{len(data)} rows x "
                    f"{table.col_count} columns"
                )

                print(
                    f"  Text blocks overlapping table: "
                    f"{overlapping_blocks}"
                )

                print(
                    f"  Table bounding-box area: "
                    f"{table_area:.0f}"
                )
