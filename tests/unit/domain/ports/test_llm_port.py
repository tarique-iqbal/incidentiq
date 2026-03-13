import pytest

from incidentiq.domain.ports.llm_port import LLMPort


def test_cannot_instantiate_abstract_llm_port() -> None:
    with pytest.raises(TypeError):
        LLMPort()  # type: ignore[abstract]
