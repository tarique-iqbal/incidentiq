import pytest

from incidentiq.domain.ports.investigation_repository import InvestigationRepository


def test_cannot_instantiate_abstract_repository() -> None:
    with pytest.raises(TypeError):
        InvestigationRepository()  # type: ignore[abstract]
