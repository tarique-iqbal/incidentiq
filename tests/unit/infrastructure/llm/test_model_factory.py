from incidentiq.config.settings import Settings
from incidentiq.infrastructure.llm.model_factory import build_openai_client


def test_build_openai_client_uses_configured_api_key() -> None:
    settings = Settings(_env_file=None, openai_api_key="sk-test")

    client = build_openai_client(settings)

    assert client.api_key == "sk-test"
