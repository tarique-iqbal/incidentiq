from __future__ import annotations

from dataclasses import dataclass

from incidentiq.domain.exceptions import InvalidConfidenceError


@dataclass(frozen=True, slots=True, order=True)
class Confidence:
    value: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.value <= 1.0:
            raise InvalidConfidenceError(
                f"Confidence must be between 0.0 and 1.0, got {self.value}"
            )

    @classmethod
    def certain(cls) -> Confidence:
        return cls(1.0)

    @classmethod
    def unknown(cls) -> Confidence:
        return cls(0.0)

    def __str__(self) -> str:
        return f"{self.value:.0%}"
