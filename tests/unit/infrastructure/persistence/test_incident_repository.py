from datetime import UTC, datetime

from incidentiq.domain.enums import IncidentStatus
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.infrastructure.persistence.incident_repository import _row_to_incident


def test_row_to_incident_maps_all_fields() -> None:
    incident_id = IncidentId.generate()
    created_at = datetime.now(UTC)
    row = {
        "id": incident_id.value,
        "title": "Order service returning 500s",
        "description": "Elevated error rate",
        "service": "order-service",
        "severity": "SEV2",
        "status": "open",
        "created_at": created_at,
        "resolved_at": None,
    }

    incident = _row_to_incident(row)

    assert incident.id == incident_id
    assert incident.title == row["title"]
    assert incident.description == row["description"]
    assert str(incident.service) == "order-service"
    assert incident.severity.label == "SEV2"
    assert incident.status is IncidentStatus.OPEN
    assert incident.created_at == created_at
    assert incident.resolved_at is None


def test_row_to_incident_maps_resolved_at_when_present() -> None:
    resolved_at = datetime.now(UTC)
    row = {
        "id": IncidentId.generate().value,
        "title": "t",
        "description": "d",
        "service": "payment-service",
        "severity": "SEV1",
        "status": "resolved",
        "created_at": datetime.now(UTC),
        "resolved_at": resolved_at,
    }

    incident = _row_to_incident(row)

    assert incident.status is IncidentStatus.RESOLVED
    assert incident.resolved_at == resolved_at
