from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingPort(ABC):
    """Port for turning text into embedding vectors. Implemented by infrastructure adapters."""

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
