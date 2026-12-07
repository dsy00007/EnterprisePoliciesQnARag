from __future__ import annotations

import json
from pathlib import Path


try:
    from app.core.observability import (
        flush_langfuse,
        get_langfuse_client,
        observe_if_configured,
        update_current_span,
    )
    from app.services.embedder import DeterministicHashEmbedder, EmbeddingConfig
    from app.services.index_prep import build_index_documents
except ModuleNotFoundError:
    import sys

    BACKEND_ROOT = Path(__file__).resolve().parents[1]
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    from app.core.observability import (
        flush_langfuse,
        get_langfuse_client,
        observe_if_configured,
        update_current_span,
    )
    from app.services.embedder import DeterministicHashEmbedder, EmbeddingConfig
    from app.services.index_prep import build_index_documents


@observe_if_configured(name="embedding_index_prep", as_type="embedding", capture_input=False, capture_output=False)
def main() -> None:
    chunks_path = (
        Path(__file__).resolve().parents[1]
        / "extracted_samples"
        / "2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.chunks.json"
    )

    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    embedder = DeterministicHashEmbedder(EmbeddingConfig(dimension=64))
    docs = build_index_documents(chunks, embedder)

    assert docs, "No index documents were generated"
    assert len(docs) == len(chunks), "Document count should match chunk count"
    assert all(len(doc["content_vector"]) == 64 for doc in docs), "Unexpected embedding dimension"

    output_path = (
        Path(__file__).resolve().parents[1]
        / "extracted_samples"
        / "2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.index-ready.jsonl"
    )
    with output_path.open("w", encoding="utf-8") as handle:
        for doc in docs:
            handle.write(json.dumps(doc) + "\n")

    print(f"Index documents: {len(docs)}")
    print(f"Embedding dimension: {len(docs[0]['content_vector'])}")
    print(f"Output JSONL: {output_path}")

    langfuse_client = get_langfuse_client()
    if langfuse_client is not None:
        update_current_span(
            input={"chunk_count": len(chunks)},
            output={
                "index_document_count": len(docs),
                "embedding_dimension": len(docs[0]["content_vector"]),
            },
            metadata={"output_format": "jsonl"},
        )
        langfuse_client.score_current_trace(name="index_record_count", value=float(len(docs)))
    flush_langfuse()


if __name__ == "__main__":
    main()
