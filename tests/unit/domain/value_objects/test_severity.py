import pytest

from incidentiq.domain.exceptions import InvalidSeverityError
from incidentiq.domain.value_objects.severity import Severity, SeverityLevel


def test_from_label_parses_known_labels() -> None:
    assert Severity.from_label("sev1").level is SeverityLevel.SEV1
    assert Severity.from_label("SEV2").level is SeverityLevel.SEV2


def test_from_label_rejects_unknown_label() -> None:
    with pytest.raises(InvalidSeverityError):
        Severity.from_label("sev9")


def test_sev1_is_more_severe_than_sev4() -> None:
    assert Severity.from_label("sev1").is_more_severe_than(Severity.from_label("sev4"))


def test_severities_are_orderable() -> None:
    assert Severity.from_label("sev1") < Severity.from_label("sev2")


def test_str_returns_label() -> None:
    assert str(Severity.from_label("sev3")) == "SEV3"
