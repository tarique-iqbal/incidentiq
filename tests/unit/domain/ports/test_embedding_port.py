import pytest

from incidentiq.domain.ports.embedding_port import EmbeddingPort


def test_cannot_instantiate_abstract_embedding_port() -> None:
    with pytest.raises(TypeError):
        EmbeddingPort()  # type: ignore[abstract]
