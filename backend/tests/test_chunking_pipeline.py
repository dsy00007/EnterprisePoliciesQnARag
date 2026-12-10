
from pathlib import Path
import sys

try:
    from app.core.observability import flush_langfuse, observe_if_configured, update_current_span
    from app.services.document_processor import process_pdf
    from app.services.document_builder import build_document
    from app.services.chunking import DocumentChunker
    from app.services.artifact_store import save_pipeline_artifacts
except ModuleNotFoundError:
    backend_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_root))
    from app.core.observability import flush_langfuse, observe_if_configured, update_current_span
    from app.services.document_processor import process_pdf
    from app.services.document_builder import build_document
    from app.services.chunking import DocumentChunker
    from app.services.artifact_store import save_pipeline_artifacts

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample-documents"
PDF_FILES = sorted(SAMPLE_DOCS_DIR.glob("*.pdf"))

if not PDF_FILES:
    raise FileNotFoundError(
        f"No PDF files found in: {SAMPLE_DOCS_DIR}"
    )

PDF_PATH = PDF_FILES[0]

@observe_if_configured(
    name="document_ingestion_pipeline",
    as_type="chain",
    capture_input=False,
    capture_output=False,
)
def run_ingestion_pipeline(pdf_path: Path):
    update_current_span(input={"source_type": pdf_path.suffix.lower()})

    processed = process_pdf(str(pdf_path))
    document = build_document(processed)
    chunker = DocumentChunker()
    chunks = chunker.create_chunks(document)

    artifacts_dir = PROJECT_ROOT / "backend" / "extracted_samples"
    saved_paths = save_pipeline_artifacts(
        processed,
        document,
        chunks,
        artifacts_dir,
    )

    update_current_span(
        output={
            "page_count": processed["total_pages"],
            "element_count": len(document["content"]),
            "chunk_count": len(chunks),
        },
        metadata={"pipeline": "pdf_extract_normalize_build_chunk_persist"},
    )
    return processed, document, chunker, chunks, saved_paths


processed, document, chunker, chunks, saved_paths = run_ingestion_pipeline(PDF_PATH)

# Step 4: Validate
print("Document:", document["document_name"])
print("Total pages:", document["total_pages"])
print("Total elements:", len(document["content"]))
print("Total chunks:", len(chunks))
print("Processed JSON:", saved_paths["processed"])
print("Document JSON:", saved_paths["document"])
print("Chunks JSON:", saved_paths["chunks"])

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
    assert chunk["chunk_index"] >= 1
    assert chunk["page_start"] <= chunk["page_end"]
    assert chunk["page_start"] == min(chunk["source_pages"])
    assert chunk["page_end"] == max(chunk["source_pages"])
    assert "source_element_id" in chunk
    assert chunk["document_family_id"]
    assert chunk["document_version"]
    assert chunk["file_hash"]
    assert chunk["approval_status"] == "approved"
    assert chunk["lifecycle_status"] == "active"

    if chunk["content_type"] == "table":
        assert chunk["table_classification"] is not None
    else:
        assert chunk["table_classification"] is None

flush_langfuse()
