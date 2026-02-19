from __future__ import annotations

from dataclasses import dataclass, field

from incidentiq.domain.evidence import Evidence
from incidentiq.domain.exceptions import InvalidFindingError
from incidentiq.domain.value_objects.confidence import Confidence


@dataclass(frozen=True, slots=True)
class Finding:
    description: str
    confidence: Confidence
    supporting_evidence: tuple[Evidence, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.description.strip():
            raise InvalidFindingError("Finding description cannot be empty")
