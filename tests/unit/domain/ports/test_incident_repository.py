import pytest

from incidentiq.domain.ports.incident_repository import IncidentRepository


def test_cannot_instantiate_abstract_repository() -> None:
    with pytest.raises(TypeError):
        IncidentRepository()  # type: ignore[abstract]
