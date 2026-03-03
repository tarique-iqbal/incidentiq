from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class VectorSearchResult:
    id: str
    score: float
    payload: dict[str, Any]


class VectorStorePort(ABC):
    """Port for indexing and searching embedded chunks. Implemented by infrastructure adapters."""

    @abstractmethod
    async def ensure_collection(self, dimension: int) -> None: ...

    @abstractmethod
    async def upsert(
        self,
        ids: list[str],
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> None: ...

    @abstractmethod
    async def search(
        self,
        query_vector: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]: ...
