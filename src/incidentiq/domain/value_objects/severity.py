from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

from incidentiq.domain.exceptions import InvalidSeverityError


class SeverityLevel(IntEnum):
    """Lower number = more severe, matching common incident-management convention."""

    SEV1 = 1
    SEV2 = 2
    SEV3 = 3
    SEV4 = 4


@dataclass(frozen=True, slots=True, order=True)
class Severity:
    level: SeverityLevel

    @classmethod
    def from_label(cls, label: str) -> Severity:
        normalized = label.strip().upper()
        try:
            return cls(SeverityLevel[normalized])
        except KeyError as exc:
            raise InvalidSeverityError(f"Unknown severity label: {label!r}") from exc

    @property
    def label(self) -> str:
        return self.level.name

    def is_more_severe_than(self, other: Severity) -> bool:
        return self.level < other.level

    def __str__(self) -> str:
        return self.label
