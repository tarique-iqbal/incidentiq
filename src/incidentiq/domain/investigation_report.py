from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from incidentiq.domain.exceptions import InvalidInvestigationReportError
from incidentiq.domain.finding import Finding
from incidentiq.domain.recommendation import Recommendation


@dataclass(frozen=True, slots=True)
class InvestigationReport:
    """The LLM-generated summary of an investigation: root cause, findings, and next action."""

    summary: str
    root_cause: str
    findings: tuple[Finding, ...] = field(default_factory=tuple)
    recommendation: Recommendation | None = None
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.summary.strip():
            raise InvalidInvestigationReportError("Investigation report summary cannot be empty")
        if not self.root_cause.strip():
            raise InvalidInvestigationReportError(
                "Investigation report root cause cannot be empty"
            )
