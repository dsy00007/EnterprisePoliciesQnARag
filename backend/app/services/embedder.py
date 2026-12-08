from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class EmbeddingConfig:
    dimension: int = 64


class TextEmbedder(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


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


@dataclass(frozen=True)
class AzureOpenAIEmbeddingConfig:
    endpoint: str
    api_version: str
    deployment: str
    expected_dimension: int | None = None
    batch_size: int = 16


class AzureOpenAIEmbedder:
    def __init__(self, config: AzureOpenAIEmbeddingConfig, client=None, credential=None) -> None:
        self.config = config
        self._credential = credential

        if client is None:
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider
            from openai import AzureOpenAI

            if self._credential is None:
                self._credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
            token_provider = get_bearer_token_provider(
                self._credential,
                "https://cognitiveservices.azure.com/.default",
            )
            client = AzureOpenAI(
                azure_endpoint=config.endpoint,
                api_version=config.api_version,
                azure_ad_token_provider=token_provider,
            )

        self._client = client

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []

        for start in range(0, len(texts), self.config.batch_size):
            batch = texts[start : start + self.config.batch_size]
            response = self._client.embeddings.create(
                input=batch,
                model=self.config.deployment,
            )
            batch_vectors = [
                [float(value) for value in item.embedding]
                for item in sorted(response.data, key=lambda item: item.index)
            ]

            if len(batch_vectors) != len(batch):
                raise ValueError("Embedding response count did not match input count")

            if self.config.expected_dimension is not None:
                if any(len(vector) != self.config.expected_dimension for vector in batch_vectors):
                    raise ValueError("Embedding output dimension did not match configured dimension")

            vectors.extend(batch_vectors)

        return vectors

    def close(self) -> None:
        close_client = getattr(self._client, "close", None)
        if close_client is not None:
            close_client()


@dataclass(frozen=True)
class GeminiEmbeddingConfig:
    api_key: str
    model: str = "gemini-embedding-001"
    expected_dimension: int | None = None
    batch_size: int = 16


class GeminiEmbedder:
    def __init__(self, config: GeminiEmbeddingConfig, client: Any | None = None) -> None:
        if config.batch_size <= 0:
            raise ValueError("Batch size must be a positive integer")
        self.config = config

        if client is None:
            from google import genai

            client = genai.Client(api_key=config.api_key)

        self._client = client

    @staticmethod
    def _extract_embedding_values(response: Any) -> list[list[float]]:
        items = getattr(response, "embeddings", None)
        if items is None and isinstance(response, dict):
            items = response.get("embeddings")
        if items is None:
            raise ValueError("Gemini embedding response did not include embeddings")

        vectors: list[list[float]] = []
        for item in items:
            values = getattr(item, "values", None)
            if values is None and isinstance(item, dict):
                values = item.get("values")
            if values is None:
                raise ValueError("Gemini embedding item did not include values")
            vectors.append([float(value) for value in values])

        return vectors

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.config.batch_size):
            batch = texts[start : start + self.config.batch_size]
            response = self._client.models.embed_content(
                model=self.config.model,
                contents=batch,
            )
            batch_vectors = self._extract_embedding_values(response)
            if len(batch_vectors) != len(batch):
                raise ValueError("Embedding response count did not match input count")
            if self.config.expected_dimension is not None:
                if any(len(vector) != self.config.expected_dimension for vector in batch_vectors):
                    raise ValueError("Embedding output dimension did not match configured dimension")
            vectors.extend(batch_vectors)

        return vectors

    def close(self) -> None:
        close_client = getattr(self._client, "close", None)
        if close_client is not None:
            close_client()
