import pytest

from incidentiq.domain.ports.document_loader_port import DocumentLoaderPort


def test_cannot_instantiate_abstract_loader() -> None:
    with pytest.raises(TypeError):
        DocumentLoaderPort()  # type: ignore[abstract]
