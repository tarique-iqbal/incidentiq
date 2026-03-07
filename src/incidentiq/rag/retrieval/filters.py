from __future__ import annotations

from dataclasses import dataclass, fields


@dataclass(frozen=True, slots=True)
class RetrievalFilters:
    """Exact-match metadata filters applied on top of vector search, e.g. by knowledge type."""

    type: str | None = None
    service: str | None = None
    topic: str | None = None

    def to_dict(self) -> dict[str, str]:
        return {f.name: value for f in fields(self) if (value := getattr(self, f.name)) is not None}
