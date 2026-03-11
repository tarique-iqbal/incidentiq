import pytest

from incidentiq.domain.exceptions import InvalidInvestigationReportError
from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence


def test_creates_valid_report() -> None:
    finding = Finding(description="Connection pool exhausted", confidence=Confidence(0.9))
    recommendation = Recommendation(action="Scale pool", rationale="Pool too small under load")

    report = InvestigationReport(
        summary="Order service errors caused by exhausted DB connections",
        root_cause="Connection pool size too small for peak load",
        findings=(finding,),
        recommendation=recommendation,
    )

    assert report.findings == (finding,)
    assert report.recommendation is recommendation


def test_defaults_to_no_findings_or_recommendation() -> None:
    report = InvestigationReport(summary="s", root_cause="r")
    assert report.findings == ()
    assert report.recommendation is None


def test_rejects_empty_summary() -> None:
    with pytest.raises(InvalidInvestigationReportError):
        InvestigationReport(summary="  ", root_cause="r")


def test_rejects_empty_root_cause() -> None:
    with pytest.raises(InvalidInvestigationReportError):
        InvestigationReport(summary="s", root_cause=" ")
