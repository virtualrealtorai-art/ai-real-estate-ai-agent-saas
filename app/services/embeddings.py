import hashlib
import math
import re
from collections.abc import Sequence
from huggingface_hub import AsyncInferenceClient
from app.core.config import settings

EMBEDDING_DIMENSION = 384


def local_embedding(text: str) -> list[float]:
    """Deterministic, dependency-light fallback embedding for offline demos."""
    vector = [0.0] * EMBEDDING_DIMENSION
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        for offset in range(0, 24, 4):
            index = int.from_bytes(digest[offset:offset + 2], "big") % EMBEDDING_DIMENSION
            sign = 1.0 if digest[offset + 2] % 2 == 0 else -1.0
            vector[index] += sign * (1.0 + digest[offset + 3] / 255.0)
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _flatten_embedding(value: object) -> list[float]:
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        sequence = list(value)
        if sequence and isinstance(sequence[0], Sequence):
            rows = [list(row) for row in sequence if isinstance(row, Sequence)]
            if not rows:
                return []
            width = len(rows[0])
            return [sum(float(row[index]) for row in rows) / len(rows) for index in range(width)]
        return [float(item) for item in sequence]
    return []


class EmbeddingService:
    def __init__(self) -> None:
        self.client = AsyncInferenceClient(token=settings.hf_api_token or None)

    async def embed(self, text: str) -> list[float]:
        if settings.use_remote_embeddings and settings.hf_api_token:
            try:
                raw = await self.client.feature_extraction(text, model=settings.embedding_model)
                embedding = _flatten_embedding(raw)
                if len(embedding) == EMBEDDING_DIMENSION:
                    return embedding
            except Exception:
                # Retrieval still works in presentation mode when an external provider is unavailable.
                pass
        return local_embedding(text)


embedding_service = EmbeddingService()
