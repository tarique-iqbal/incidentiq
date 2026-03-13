from __future__ import annotations

from pydantic import BaseModel, Field

from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence


class FindingSchema(BaseModel):
    description: str
    confidence: float = Field(ge=0.0, le=1.0)

    def to_domain(self) -> Finding:
        return Finding(description=self.description, confidence=Confidence(self.confidence))


class RecommendationSchema(BaseModel):
    action: str
    rationale: str
    requires_approval: bool = True

    def to_domain(self) -> Recommendation:
        return Recommendation(
            action=self.action,
            rationale=self.rationale,
            requires_approval=self.requires_approval,
        )


class InvestigationReportSchema(BaseModel):
    summary: str
    root_cause: str
    findings: list[FindingSchema] = Field(default_factory=list)
    recommendation: RecommendationSchema | None = None

    def to_domain(self) -> InvestigationReport:
        return InvestigationReport(
            summary=self.summary,
            root_cause=self.root_cause,
            findings=tuple(finding.to_domain() for finding in self.findings),
            recommendation=(
                self.recommendation.to_domain() if self.recommendation is not None else None
            ),
        )
