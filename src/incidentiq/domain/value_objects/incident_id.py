from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IncidentId:
    value: uuid.UUID

    @classmethod
    def generate(cls) -> IncidentId:
        return cls(uuid.uuid4())

    @classmethod
    def from_string(cls, raw: str) -> IncidentId:
        try:
            return cls(uuid.UUID(raw))
        except ValueError as exc:
            raise ValueError(f"Invalid incident id: {raw!r}") from exc

    def __str__(self) -> str:
        return str(self.value)
