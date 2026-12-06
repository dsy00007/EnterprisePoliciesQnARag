from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingConfig:
    dimension: int = 64


class DeterministicHashEmbedder:
    """Local deterministic embedder for development and tests.

    This is not semantically meaningful like real model embeddings, but it
    provides stable vectors so downstream indexing and retrieval plumbing can
    be built and validated without cloud dependencies.
    """

    def __init__(self, config: EmbeddingConfig | None = None) -> None:
        self.config = config or EmbeddingConfig()

    def embed_text(self, text: str) -> list[float]:
        dim = self.config.dimension
        buckets = [0.0] * dim

        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for i in range(0, len(digest), 4):
                slot = digest[i] % dim
                value = int.from_bytes(digest[i : i + 4], byteorder="little", signed=False)
                buckets[slot] += (value % 1000) / 1000.0

        norm = sum(v * v for v in buckets) ** 0.5
        if norm == 0:
            return buckets
        return [v / norm for v in buckets]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(text) for text in texts]
