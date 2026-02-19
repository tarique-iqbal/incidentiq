import pytest

from incidentiq.domain.exceptions import InvalidConfidenceError
from incidentiq.domain.value_objects.confidence import Confidence


def test_valid_confidence_in_range() -> None:
    assert Confidence(0.5).value == 0.5


@pytest.mark.parametrize("value", [-0.1, 1.1, -1.0, 2.0])
def test_rejects_out_of_range_values(value: float) -> None:
    with pytest.raises(InvalidConfidenceError):
        Confidence(value)


def test_certain_and_unknown_factories() -> None:
    assert Confidence.certain().value == 1.0
    assert Confidence.unknown().value == 0.0


def test_confidences_are_orderable() -> None:
    assert Confidence(0.2) < Confidence(0.8)


def test_str_formats_as_percentage() -> None:
    assert str(Confidence(0.75)) == "75%"
