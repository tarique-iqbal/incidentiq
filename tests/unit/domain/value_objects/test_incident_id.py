import uuid

import pytest

from incidentiq.domain.value_objects.incident_id import IncidentId


def test_generate_produces_valid_uuid() -> None:
    incident_id = IncidentId.generate()
    assert isinstance(incident_id.value, uuid.UUID)


def test_generate_produces_unique_ids() -> None:
    assert IncidentId.generate() != IncidentId.generate()


def test_from_string_parses_valid_uuid() -> None:
    raw = "12345678-1234-5678-1234-567812345678"
    assert IncidentId.from_string(raw) == IncidentId(uuid.UUID(raw))


def test_from_string_rejects_invalid_uuid() -> None:
    with pytest.raises(ValueError, match="Invalid incident id"):
        IncidentId.from_string("not-a-uuid")


def test_str_returns_uuid_string() -> None:
    raw = "12345678-1234-5678-1234-567812345678"
    assert str(IncidentId.from_string(raw)) == raw
