from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from incidentiq.domain.enums import InvestigationStatus
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.exceptions import InvalidStateTransitionError
from incidentiq.domain.finding import Finding
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.incident_id import IncidentId


@dataclass(frozen=True, slots=True)
class InvestigationId:
    value: uuid.UUID

    @classmethod
    def generate(cls) -> InvestigationId:
        return cls(uuid.uuid4())

    def __str__(self) -> str:
        return str(self.value)


_ALLOWED_TRANSITIONS: dict[InvestigationStatus, frozenset[InvestigationStatus]] = {
    InvestigationStatus.PENDING: frozenset({InvestigationStatus.IN_PROGRESS}),
    InvestigationStatus.IN_PROGRESS: frozenset(
        {InvestigationStatus.COMPLETED, InvestigationStatus.FAILED}
    ),
    InvestigationStatus.COMPLETED: frozenset(),
    InvestigationStatus.FAILED: frozenset(),
}


@dataclass(slots=True)
class Investigation:
    id: InvestigationId
    incident_id: IncidentId
    status: InvestigationStatus = InvestigationStatus.PENDING
    evidence: list[Evidence] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    recommendation: Recommendation | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def _transition_to(self, new_status: InvestigationStatus) -> None:
        allowed = _ALLOWED_TRANSITIONS[self.status]
        if new_status not in allowed:
            raise InvalidStateTransitionError(
                f"Cannot transition investigation from {self.status} to {new_status}"
            )
        self.status = new_status

    def start(self) -> None:
        self._transition_to(InvestigationStatus.IN_PROGRESS)
        self.started_at = datetime.now(UTC)

    def add_evidence(self, evidence: Evidence) -> None:
        if self.status is not InvestigationStatus.IN_PROGRESS:
            raise InvalidStateTransitionError(
                "Cannot add evidence to an investigation that is not in progress"
            )
        self.evidence.append(evidence)

    def add_finding(self, finding: Finding) -> None:
        if self.status is not InvestigationStatus.IN_PROGRESS:
            raise InvalidStateTransitionError(
                "Cannot add a finding to an investigation that is not in progress"
            )
        self.findings.append(finding)

    def complete(self, recommendation: Recommendation | None = None) -> None:
        self._transition_to(InvestigationStatus.COMPLETED)
        self.recommendation = recommendation
        self.completed_at = datetime.now(UTC)

    def fail(self) -> None:
        self._transition_to(InvestigationStatus.FAILED)
        self.completed_at = datetime.now(UTC)

    @property
    def is_terminal(self) -> bool:
        return self.status in (InvestigationStatus.COMPLETED, InvestigationStatus.FAILED)
