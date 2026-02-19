import pytest

from incidentiq.domain.enums import EvidenceSource
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.exceptions import InvalidEvidenceError


def test_creates_valid_evidence() -> None:
    evidence = Evidence(
        source=EvidenceSource.METRICS,
        summary="CPU spike on order-service",
        content='cpu_usage{service="order-service"} 0.97',
    )
    assert evidence.source is EvidenceSource.METRICS


def test_rejects_empty_summary() -> None:
    with pytest.raises(InvalidEvidenceError):
        Evidence(source=EvidenceSource.METRICS, summary="  ", content="data")


def test_rejects_empty_content() -> None:
    with pytest.raises(InvalidEvidenceError):
        Evidence(source=EvidenceSource.METRICS, summary="summary", content=" ")
