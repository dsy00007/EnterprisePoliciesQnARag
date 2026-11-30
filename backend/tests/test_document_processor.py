try:
    from app.services.document_processor import process_pdf
except ModuleNotFoundError:
    import sys
    from pathlib import Path

    backend_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_root))
    from app.services.document_processor import process_pdf

# // read pdf files from the folder sample-documents which is located in the root of the project
for pdf_file in Path(__file__).resolve().parents[2].joinpath("sample-documents").glob("*.pdf"):
    print(f"\nProcessing: {pdf_file.name}")

    result = process_pdf(pdf_file)

    print("Document:", result["document_name"])
    print("Pages:", result["total_pages"])
    print("Normalized paragraphs:", len(result["normalized_paragraphs"]))
    print("Extracted tables:", len(result["tables"]))

    for table in result["tables"]:
        print(
            table["table_id"],
            table["classification"],
            len(table["raw_rows"])
        )
for pdf_file in Path("sample-documents").glob("*.pdf"):
    print(f"\nProcessing: {pdf_file.name}")

    result = process_pdf(pdf_file)

    print("Document:", result["document_name"])
    print("Pages:", result["total_pages"])
    print("Normalized paragraphs:", len(result["normalized_paragraphs"]))
    print("Extracted tables:", len(result["tables"]))

    for table in result["tables"]:
        print(
            table["table_id"],
            table["classification"],
            len(table["raw_rows"])
        )