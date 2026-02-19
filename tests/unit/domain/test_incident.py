import pytest

from incidentiq.domain.enums import IncidentStatus
from incidentiq.domain.exceptions import InvalidIncidentError, InvalidStateTransitionError
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="Order service returning 500s",
        description="Elevated error rate on order-service",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


def test_new_incident_starts_open() -> None:
    incident = _make_incident()
    assert incident.status is IncidentStatus.OPEN
    assert incident.resolved_at is None


def test_rejects_empty_title() -> None:
    with pytest.raises(InvalidIncidentError):
        Incident(
            id=IncidentId.generate(),
            title="  ",
            description="desc",
            service=ServiceName("order-service"),
            severity=Severity.from_label("sev2"),
        )


def test_open_to_investigating_to_resolved() -> None:
    incident = _make_incident()
    incident.start_investigating()
    assert incident.status is IncidentStatus.INVESTIGATING

    incident.resolve()
    assert incident.status is IncidentStatus.RESOLVED
    assert incident.resolved_at is not None


def test_resolved_can_reopen_to_investigating_and_clears_resolved_at() -> None:
    incident = _make_incident()
    incident.start_investigating()
    incident.resolve()

    incident.transition_to(IncidentStatus.INVESTIGATING)
    assert incident.status is IncidentStatus.INVESTIGATING
    assert incident.resolved_at is None


def test_close_from_open() -> None:
    incident = _make_incident()
    incident.close()
    assert incident.is_closed


def test_cannot_transition_out_of_closed() -> None:
    incident = _make_incident()
    incident.close()
    with pytest.raises(InvalidStateTransitionError):
        incident.start_investigating()


def test_cannot_resolve_directly_from_open() -> None:
    incident = _make_incident()
    with pytest.raises(InvalidStateTransitionError):
        incident.resolve()
