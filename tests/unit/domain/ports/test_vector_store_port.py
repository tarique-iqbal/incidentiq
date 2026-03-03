import pytest

from incidentiq.domain.ports.vector_store_port import VectorStorePort


def test_cannot_instantiate_abstract_vector_store() -> None:
    with pytest.raises(TypeError):
        VectorStorePort()  # type: ignore[abstract]
