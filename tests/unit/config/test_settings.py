import pytest
from pydantic import ValidationError

from incidentiq.config.settings import Settings


def test_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.env == "development"
    assert settings.log_level == "INFO"
    assert settings.api_host == "0.0.0.0"
    assert settings.api_port == 8000
    assert settings.postgres_dsn == "postgresql://incidentiq:incidentiq@localhost:5432/incidentiq"
    assert settings.openai_api_key == ""
    assert settings.embedding_model == "text-embedding-3-small"
    assert settings.llm_model == "gpt-4o-mini"
    assert settings.qdrant_url == "http://localhost:6333"
    assert settings.qdrant_collection == "incidentiq-knowledge"
    assert settings.chunk_size_tokens == 400
    assert settings.chunk_overlap_tokens == 50


def test_reads_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_ENV", "production")
    monkeypatch.setenv("INCIDENTIQ_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("INCIDENTIQ_API_PORT", "9000")
    monkeypatch.setenv("INCIDENTIQ_POSTGRES_DSN", "postgresql://u:p@db:5432/iiq")
    monkeypatch.setenv("INCIDENTIQ_LLM_MODEL", "gpt-4o")
    monkeypatch.setenv("INCIDENTIQ_QDRANT_URL", "http://qdrant:6333")
    monkeypatch.setenv("INCIDENTIQ_CHUNK_SIZE_TOKENS", "300")
    monkeypatch.setenv("INCIDENTIQ_CHUNK_OVERLAP_TOKENS", "30")

    settings = Settings(_env_file=None)

    assert settings.env == "production"
    assert settings.log_level == "DEBUG"
    assert settings.api_port == 9000
    assert settings.postgres_dsn == "postgresql://u:p@db:5432/iiq"
    assert settings.llm_model == "gpt-4o"
    assert settings.qdrant_url == "http://qdrant:6333"
    assert settings.chunk_size_tokens == 300
    assert settings.chunk_overlap_tokens == 30


def test_invalid_env_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_ENV", "not-a-real-environment")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_log_level_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_port_out_of_range_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_API_PORT", "70000")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_port_must_be_positive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_API_PORT", "0")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_chunk_overlap_must_be_smaller_than_chunk_size(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_CHUNK_SIZE_TOKENS", "100")
    monkeypatch.setenv("INCIDENTIQ_CHUNK_OVERLAP_TOKENS", "100")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
