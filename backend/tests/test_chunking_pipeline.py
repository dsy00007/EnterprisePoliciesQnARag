
from pathlib import Path
import sys

try:
    from app.services.document_processor import process_pdf
    from app.services.document_builder import build_document
    from app.services.chunking import DocumentChunker
except ModuleNotFoundError:
    backend_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_root))
    from app.services.document_processor import process_pdf
    from app.services.document_builder import build_document
    from app.services.chunking import DocumentChunker

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample-documents"
PDF_FILES = sorted(SAMPLE_DOCS_DIR.glob("*.pdf"))

if not PDF_FILES:
    raise FileNotFoundError(
        f"No PDF files found in: {SAMPLE_DOCS_DIR}"
    )

PDF_PATH = PDF_FILES[0]

# Step 1: Process PDF
processed = process_pdf(str(PDF_PATH))

# Step 2: Build unified document
document = build_document(processed)

# Step 3: Generate chunks
chunker = DocumentChunker()

chunks = chunker.create_chunks(document)

# Step 4: Validate
print("Document:", document["document_name"])
print("Total pages:", document["total_pages"])
print("Total elements:", len(document["content"]))
print("Total chunks:", len(chunks))

for chunk in chunks:
    token_count = chunker.count_tokens(chunk["content"])

    print("\n----------------------------")
    print("Chunk ID:", chunk["chunk_id"])
    print("Type:", chunk["content_type"])
    print("Pages:", chunk["source_pages"])
    print("Tokens:", token_count)
    print("Preview:", chunk["content"][:150])

    assert token_count <= 700
    assert chunk["source_pages"]
    assert chunk["content"].strip()
