from __future__ import annotations

from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue, PointStruct

from incidentiq.config.settings import Settings
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.infrastructure.vector_store.collection import collection_vector_params


def _build_filter(filters: dict[str, Any] | None) -> Filter | None:
    if not filters:
        return None
    return Filter(
        must=[
            FieldCondition(key=key, match=MatchValue(value=value))
            for key, value in filters.items()
        ]
    )


class QdrantVectorStore(VectorStorePort):
    """Indexes and searches embedded chunks in Qdrant."""

    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        self._client = client
        self._collection_name = collection_name

    @classmethod
    def from_settings(cls, settings: Settings) -> QdrantVectorStore:
        return cls(AsyncQdrantClient(url=settings.qdrant_url), settings.qdrant_collection)

    async def ensure_collection(self, dimension: int) -> None:
        if await self._client.collection_exists(self._collection_name):
            return
        await self._client.create_collection(
            collection_name=self._collection_name,
            vectors_config=collection_vector_params(dimension),
        )

    async def upsert(
        self,
        ids: list[str],
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> None:
        points = [
            PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads, strict=True)
        ]
        await self._client.upsert(collection_name=self._collection_name, points=points)

    async def search(
        self,
        query_vector: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        results = await self._client.query_points(
            collection_name=self._collection_name,
            query=query_vector,
            limit=top_k,
            query_filter=_build_filter(filters),
        )
        return [
            VectorSearchResult(id=str(point.id), score=point.score, payload=point.payload or {})
            for point in results.points
        ]
