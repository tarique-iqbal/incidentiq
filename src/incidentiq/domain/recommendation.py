from __future__ import annotations

from dataclasses import dataclass

from incidentiq.domain.exceptions import InvalidRecommendationError


@dataclass(frozen=True, slots=True)
class Recommendation:
    action: str
    rationale: str
    requires_approval: bool = True

    def __post_init__(self) -> None:
        if not self.action.strip():
            raise InvalidRecommendationError("Recommendation action cannot be empty")
        if not self.rationale.strip():
            raise InvalidRecommendationError("Recommendation rationale cannot be empty")
