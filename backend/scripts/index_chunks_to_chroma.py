from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.observability import flush_langfuse
from app.services.chroma_indexer import (
    ChromaIndexer,
    DEFAULT_CHROMA_COLLECTION_NAME,
    DEFAULT_CHROMA_PERSIST_DIRECTORY,
)
from app.services.embedder import GeminiEmbedder, GeminiEmbeddingConfig
from app.services.index_prep import build_index_documents

GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
GEMINI_EMBEDDING_DIMENSIONS = 3072


def required_setting(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required setting: {name}")
    return value


def build_reference_output_path(chunks_path: Path, model_name: str) -> Path:
    model_suffix = model_name.replace("/", "-")
    return chunks_path.with_name(f"{chunks_path.stem}.{model_suffix}.index-ready.jsonl")


def main() -> None:
    load_dotenv(REPOSITORY_ROOT / ".env", override=False)

    parser = argparse.ArgumentParser(description="Embed chunks with Gemini and store vectors in ChromaDB.")
    parser.add_argument(
        "--chunks",
        default=(
            "backend/extracted_samples/"
            "2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.chunks.json"
        ),
        help="Path to the chunks JSON artifact.",
    )
    parser.add_argument(
        "--collection",
        default=os.getenv("CHROMA_COLLECTION_NAME", DEFAULT_CHROMA_COLLECTION_NAME),
        help="Chroma collection name.",
    )
    parser.add_argument(
        "--persist-directory",
        default=os.getenv("CHROMA_PERSIST_DIRECTORY"),
        help="Optional Chroma persistence path. Defaults to backend/chroma_db.",
    )
    parser.add_argument(
        "--reference-output",
        default=None,
        help="Optional JSONL output path for embedding/reference records.",
    )
    parser.add_argument(
        "--confirm-upload",
        action="store_true",
        help="Confirm that chunk text may be sent to Gemini for embedding.",
    )
    args = parser.parse_args()
    if not args.confirm_upload:
        parser.error("Embedding sends chunk text to Gemini; rerun with --confirm-upload after approving the corpus boundary")

    chunks_path = Path(args.chunks)
    if not chunks_path.is_absolute():
        chunks_path = REPOSITORY_ROOT / chunks_path
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))

    embedding_config = GeminiEmbeddingConfig(
        api_key=required_setting("GEMINI_API_KEY"),
        model=GEMINI_EMBEDDING_MODEL,
        expected_dimension=GEMINI_EMBEDDING_DIMENSIONS,
    )
    embedder = None
    indexer = None
    try:
        embedder = GeminiEmbedder(embedding_config)
        indexer = ChromaIndexer(
            collection_name=args.collection,
            persist_directory=args.persist_directory or DEFAULT_CHROMA_PERSIST_DIRECTORY,
        )
        documents = build_index_documents(chunks, embedder)
        reference_output = (
            Path(args.reference_output)
            if args.reference_output
            else build_reference_output_path(chunks_path, embedding_config.model)
        )
        reference_output.parent.mkdir(parents=True, exist_ok=True)
        with reference_output.open("w", encoding="utf-8") as handle:
            for document in documents:
                handle.write(json.dumps(document, ensure_ascii=False) + "\n")

        result = indexer.index_documents(documents)
    finally:
        if embedder is not None:
            embedder.close()
        if indexer is not None:
            indexer.close()
        flush_langfuse()

    print(f"Collection: {result['collection_name']}")
    print(f"Documents upserted: {result['indexed_count']}")
    print(f"Vector dimensions: {result['vector_dimensions']}")
    print(f"Chroma persist directory: {result['persist_directory']}")
    print(f"Reference JSONL: {reference_output}")


if __name__ == "__main__":
    main()
