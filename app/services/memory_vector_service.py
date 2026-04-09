from __future__ import annotations

import hashlib
import math
from typing import Iterable

from openai import OpenAI

from app.core.settings import get_settings


def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    if settings.openai_api_key and settings.openai_api_key != "test-key":
        try:
            client = OpenAI(api_key=settings.openai_api_key)
            response = client.embeddings.create(
                model=settings.openai_embedding_model,
                input=texts,
            )
            return [_normalize(item.embedding) for item in response.data]
        except Exception:
            pass
    return [_deterministic_embedding(text, settings.embedding_dimensions) for text in texts]


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def rank_documents(query: str, documents: Iterable[tuple[int, list[float] | None]]) -> list[dict]:
    query_embedding = embed_text(query)
    rows = []
    for event_id, embedding in documents:
        if embedding is None:
            continue
        embedding_values = list(embedding)
        rows.append({"event_id": event_id, "vector_score": cosine_similarity(query_embedding, embedding_values)})
    return sorted(rows, key=lambda item: item["vector_score"], reverse=True)


def _deterministic_embedding(text: str, dimensions: int) -> list[float]:
    values = []
    seed = text.encode("utf-8")
    while len(values) < dimensions:
        digest = hashlib.sha256(seed).digest()
        for byte in digest:
            values.append((byte / 255.0) - 0.5)
            if len(values) >= dimensions:
                break
        seed = digest
    return _normalize(values)


def _normalize(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in values))
    if norm == 0:
        return values
    return [value / norm for value in values]
