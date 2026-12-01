import json
from pathlib import Path


def save_pipeline_artifacts(processed, document, chunks, output_dir):
    """
    Persist pipeline outputs as separate JSON artifacts.

    Returns a dictionary of generated file paths.
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = Path(document["document_name"]).stem

    processed_path = output_dir / f"{stem}.processed.json"
    document_path = output_dir / f"{stem}.document.json"
    chunks_path = output_dir / f"{stem}.chunks.json"

    processed_path.write_text(
        json.dumps(processed, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    document_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    chunks_path.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return {
        "processed": processed_path,
        "document": document_path,
        "chunks": chunks_path,
    }
