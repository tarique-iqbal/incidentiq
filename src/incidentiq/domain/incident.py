from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from incidentiq.domain.enums import IncidentStatus
from incidentiq.domain.exceptions import InvalidIncidentError, InvalidStateTransitionError
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity

_ALLOWED_TRANSITIONS: dict[IncidentStatus, frozenset[IncidentStatus]] = {
    IncidentStatus.OPEN: frozenset({IncidentStatus.INVESTIGATING, IncidentStatus.CLOSED}),
    IncidentStatus.INVESTIGATING: frozenset({IncidentStatus.RESOLVED, IncidentStatus.OPEN}),
    IncidentStatus.RESOLVED: frozenset({IncidentStatus.CLOSED, IncidentStatus.INVESTIGATING}),
    IncidentStatus.CLOSED: frozenset(),
}


@dataclass(slots=True)
class Incident:
    id: IncidentId
    title: str
    description: str
    service: ServiceName
    severity: Severity
    status: IncidentStatus = IncidentStatus.OPEN
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    resolved_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise InvalidIncidentError("Incident title cannot be empty")

    def transition_to(self, new_status: IncidentStatus) -> None:
        allowed = _ALLOWED_TRANSITIONS[self.status]
        if new_status not in allowed:
            raise InvalidStateTransitionError(
                f"Cannot transition incident from {self.status} to {new_status}"
            )
        self.status = new_status
        if new_status is IncidentStatus.RESOLVED:
            self.resolved_at = datetime.now(UTC)
        elif new_status is IncidentStatus.INVESTIGATING:
            self.resolved_at = None

    def start_investigating(self) -> None:
        self.transition_to(IncidentStatus.INVESTIGATING)

    def resolve(self) -> None:
        self.transition_to(IncidentStatus.RESOLVED)

    def close(self) -> None:
        self.transition_to(IncidentStatus.CLOSED)

    @property
    def is_closed(self) -> bool:
        return self.status is IncidentStatus.CLOSED
