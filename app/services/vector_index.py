import asyncio
import hashlib
import json

import numpy as np

try:
    import faiss
except ImportError:  # Allows source inspection and database setup before optional wheels are installed.
    faiss = None

from app.core.config import settings
from app.models import Property
from app.services.embeddings import EMBEDDING_DIMENSION, embedding_service


def property_document(property_item: Property) -> str:
    return " | ".join([
        property_item.property_id,
        property_item.title,
        property_item.location,
        property_item.neighborhood,
        f"${property_item.price}",
        f"{property_item.bedrooms} bedrooms",
        f"{property_item.bathrooms} bathrooms",
        property_item.property_type,
        ", ".join(property_item.amenities),
        property_item.description,
        property_item.availability,
    ])


class FaissPropertyIndex:
    def __init__(self) -> None:
        self.directory = settings.vector_db_path
        self.index_path = self.directory / "properties.faiss"
        self.fallback_path = self.directory / "properties.npy"
        self.metadata_path = self.directory / "properties.json"
        self._index = None
        self._matrix: np.ndarray | None = None
        self._property_ids: list[str] = []
        self._lock = asyncio.Lock()

    @staticmethod
    def _fingerprint(properties: list[Property]) -> str:
        payload = "\n".join(property_document(item) for item in properties)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _load(self) -> bool:
        if not self.metadata_path.exists():
            return False
        metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self._property_ids = [str(item) for item in metadata.get("property_ids", [])]

        if faiss is not None and self.index_path.exists():
            self._index = faiss.read_index(str(self.index_path))
            self._matrix = None
            return self._index.ntotal == len(self._property_ids)

        if self.fallback_path.exists():
            self._matrix = np.load(self.fallback_path)
            self._index = None
            return self._matrix.shape[0] == len(self._property_ids)
        return False

    async def ensure_index(self, properties: list[Property], force: bool = False) -> int:
        async with self._lock:
            self.directory.mkdir(parents=True, exist_ok=True)
            fingerprint = self._fingerprint(properties)
            if not force and self.metadata_path.exists():
                try:
                    metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                    if metadata.get("fingerprint") == fingerprint and self._load():
                        if faiss is None or self.index_path.exists():
                            return len(self._property_ids)
                except (OSError, ValueError, RuntimeError):
                    pass
            return await self._rebuild(properties, fingerprint)

    async def _rebuild(self, properties: list[Property], fingerprint: str) -> int:
        vectors = [await embedding_service.embed(property_document(item)) for item in properties]
        matrix = np.asarray(vectors, dtype="float32")
        if matrix.ndim != 2 or matrix.shape[1] != EMBEDDING_DIMENSION:
            raise RuntimeError("Property embeddings do not match the configured vector dimension.")

        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        matrix = matrix / np.where(norms == 0, 1, norms)

        backend_name = "numpy-fallback"
        if faiss is not None:
            index = faiss.IndexFlatIP(EMBEDDING_DIMENSION)
            index.add(matrix)
            temporary_index = self.index_path.with_suffix(".tmp.faiss")
            faiss.write_index(index, str(temporary_index))
            temporary_index.replace(self.index_path)
            self._index = index
            self._matrix = None
            backend_name = "faiss"
            if self.fallback_path.exists():
                self.fallback_path.unlink()
        else:
            np.save(self.fallback_path, matrix)
            self._matrix = matrix
            self._index = None

        property_ids = [item.property_id for item in properties]
        metadata = {
            "backend": backend_name,
            "dimension": EMBEDDING_DIMENSION,
            "count": len(property_ids),
            "fingerprint": fingerprint,
            "property_ids": property_ids,
        }
        temporary_metadata = self.metadata_path.with_suffix(".tmp.json")
        temporary_metadata.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        temporary_metadata.replace(self.metadata_path)

        self._property_ids = property_ids
        return len(property_ids)

    def search(
        self,
        query_vector: list[float],
        allowed_property_ids: set[str] | None = None,
        limit: int = 4,
    ) -> list[str]:
        if self._index is None and self._matrix is None and not self._load():
            return []

        query = np.asarray([query_vector], dtype="float32")
        if query.ndim != 2 or query.shape[1] != EMBEDDING_DIMENSION:
            return []
        norm = np.linalg.norm(query, axis=1, keepdims=True)
        query = query / np.where(norm == 0, 1, norm)

        if self._index is not None:
            _, indices = self._index.search(query, len(self._property_ids))
            ranked_positions = indices[0].tolist()
        elif self._matrix is not None:
            ranked_positions = np.argsort(-(self._matrix @ query[0])).tolist()
        else:
            return []

        results: list[str] = []
        for index_position in ranked_positions:
            if index_position < 0 or index_position >= len(self._property_ids):
                continue
            property_id = self._property_ids[int(index_position)]
            if allowed_property_ids is not None and property_id not in allowed_property_ids:
                continue
            results.append(property_id)
            if len(results) >= limit:
                break
        return results


faiss_property_index = FaissPropertyIndex()
