import pytest


@pytest.fixture(autouse=True)
def _clean_incidentiq_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure no INCIDENTIQ_* env vars leak between tests."""
    for key in list(__import__("os").environ):
        if key.startswith("INCIDENTIQ_"):
            monkeypatch.delenv(key, raising=False)
