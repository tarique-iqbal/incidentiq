from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class RawDocument:
    """A single source document before chunking: its frontmatter metadata and body text."""

    path: str
    frontmatter: dict[str, Any]
    body: str


class DocumentLoaderPort(ABC):
    """Port for loading raw documents to be ingested into the RAG pipeline."""

    @abstractmethod
    def load_all(self) -> list[RawDocument]: ...
