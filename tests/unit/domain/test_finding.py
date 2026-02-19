import pytest

from incidentiq.domain.exceptions import InvalidFindingError
from incidentiq.domain.finding import Finding
from incidentiq.domain.value_objects.confidence import Confidence


def test_creates_valid_finding() -> None:
    finding = Finding(description="Connection pool exhausted", confidence=Confidence(0.9))
    assert finding.supporting_evidence == ()


def test_rejects_empty_description() -> None:
    with pytest.raises(InvalidFindingError):
        Finding(description="  ", confidence=Confidence(0.5))
