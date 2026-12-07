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
from app.services.azure_search_indexer import (
    AzureSearchIndexer,
    DEFAULT_INDEX_NAME,
    DEFAULT_SEARCH_API_VERSION,
)
from app.services.embedder import AzureOpenAIEmbedder, AzureOpenAIEmbeddingConfig


def required_setting(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required setting: {name}")
    return value


def main() -> None:
    load_dotenv(REPOSITORY_ROOT / ".env", override=False)

    parser = argparse.ArgumentParser(description="Embed chunks and upsert them into Azure AI Search.")
    parser.add_argument(
        "--chunks",
        default=(
            "backend/extracted_samples/"
            "2c7392e0-1769-414f-8db5-f964ba8b94c6-Employee Leave Policy.chunks.json"
        ),
        help="Path to the chunks JSON artifact.",
    )
    parser.add_argument("--index", default=os.getenv("AZURE_SEARCH_INDEX_NAME", DEFAULT_INDEX_NAME))
    parser.add_argument(
        "--confirm-upload",
        action="store_true",
        help="Confirm that chunk text may be sent to Azure OpenAI and Azure AI Search.",
    )
    args = parser.parse_args()
    if not args.confirm_upload:
        parser.error("Embedding sends chunk text to Azure; rerun with --confirm-upload after approving the corpus boundary")

    chunks_path = Path(args.chunks)
    if not chunks_path.is_absolute():
        chunks_path = REPOSITORY_ROOT / chunks_path
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))

    embedding_config = AzureOpenAIEmbeddingConfig(
        endpoint=required_setting("AZURE_OPENAI_ENDPOINT"),
        api_version=required_setting("AZURE_OPENAI_API_VERSION"),
        deployment=required_setting("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
        expected_dimension=(
            int(os.environ["AZURE_OPENAI_EMBEDDING_DIMENSIONS"])
            if os.getenv("AZURE_OPENAI_EMBEDDING_DIMENSIONS")
            else None
        ),
    )
    search_endpoint = required_setting("AZURE_SEARCH_ENDPOINT")

    from azure.identity import DefaultAzureCredential

    credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    embedder = AzureOpenAIEmbedder(embedding_config, credential=credential)
    indexer = AzureSearchIndexer(
        endpoint=search_endpoint,
        index_name=args.index,
        credential=credential,
        api_version=os.getenv("AZURE_SEARCH_API_VERSION", DEFAULT_SEARCH_API_VERSION),
    )

    try:
        result = indexer.index_chunks(chunks, embedder)
    finally:
        embedder.close()
        indexer.close()
        flush_langfuse()

    print(f"Index: {result['index_name']}")
    print(f"Documents upserted: {result['indexed_count']}")
    print(f"Vector dimensions: {result['vector_dimensions']}")
    print(f"Index created: {result['index_created']}")


if __name__ == "__main__":
    main()