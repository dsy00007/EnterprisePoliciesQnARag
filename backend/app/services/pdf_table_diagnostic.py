
import pymupdf
from pathlib import Path

try:
    from app.services.table_classifier import classify_candidate
    from app.services.table_normalizer import normalize_table
except ModuleNotFoundError:
    from table_classifier import classify_candidate
    from table_normalizer import normalize_table


def inspect_tables(pdf_path: str):
    pdf_path = Path(pdf_path)

    print(f"\nProcessing: {pdf_path.name}")

    with pymupdf.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            print(f"\n{'=' * 60}")
            print(f"PAGE {page_number}")
            print(f"{'=' * 60}")

            finder = page.find_tables()

            if not finder.tables:
                print("No candidate regions detected.")
                continue

            for table_number, table in enumerate(
                finder.tables, start=1
            ):

                rows = table.extract()
                print("\nRaw extracted rows:", len(rows))
                print("Raw extracted columns:", max(len(row) for row in rows))

                normalized_rows = normalize_table(rows)
                print(f"Raw rows: {len(rows)}")
                print(f"Normalized rows: {len(normalized_rows)}")
                
                classification = classify_candidate(rows)

                print(
                    f"\nCandidate {table_number}: "
                    f"{table.row_count} rows x "
                    f"{table.col_count} columns"
                )

                print(f"Classification: {classification}")
                print(f"Bounding box: {table.bbox}")

                print("Sample rows:")

                for row in rows:
                    print(row)

if __name__ == "__main__":

    base_dir = Path(__file__).resolve().parent
    project_root = base_dir.parents[2]
    sample_docs_dir = project_root / "sample-documents"

    pdf_files = sorted(sample_docs_dir.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in: {sample_docs_dir}"
        )

    for pdf_file in pdf_files:
        inspect_tables(pdf_file)
