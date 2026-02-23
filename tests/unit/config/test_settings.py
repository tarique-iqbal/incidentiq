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


def test_reads_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INCIDENTIQ_ENV", "production")
    monkeypatch.setenv("INCIDENTIQ_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("INCIDENTIQ_API_PORT", "9000")
    monkeypatch.setenv("INCIDENTIQ_POSTGRES_DSN", "postgresql://u:p@db:5432/iiq")

    settings = Settings(_env_file=None)

    assert settings.env == "production"
    assert settings.log_level == "DEBUG"
    assert settings.api_port == 9000
    assert settings.postgres_dsn == "postgresql://u:p@db:5432/iiq"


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
