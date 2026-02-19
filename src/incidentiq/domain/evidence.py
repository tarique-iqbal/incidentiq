from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from incidentiq.domain.enums import EvidenceSource
from incidentiq.domain.exceptions import InvalidEvidenceError


@dataclass(frozen=True, slots=True)
class Evidence:
    source: EvidenceSource
    summary: str
    content: str
    collected_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.summary.strip():
            raise InvalidEvidenceError("Evidence summary cannot be empty")
        if not self.content.strip():
            raise InvalidEvidenceError("Evidence content cannot be empty")
