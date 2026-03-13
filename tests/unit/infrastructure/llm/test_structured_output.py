from incidentiq.infrastructure.llm.structured_output import (
    FindingSchema,
    InvestigationReportSchema,
    RecommendationSchema,
)


def test_finding_schema_to_domain() -> None:
    schema = FindingSchema(description="Pool exhausted", confidence=0.8)

    finding = schema.to_domain()

    assert finding.description == "Pool exhausted"
    assert finding.confidence.value == 0.8


def test_recommendation_schema_to_domain() -> None:
    schema = RecommendationSchema(
        action="Restart pod", rationale="OOMKilled", requires_approval=False
    )

    recommendation = schema.to_domain()

    assert recommendation.action == "Restart pod"
    assert recommendation.requires_approval is False


def test_investigation_report_schema_to_domain_with_nested_objects() -> None:
    schema = InvestigationReportSchema(
        summary="s",
        root_cause="r",
        findings=[FindingSchema(description="d", confidence=0.5)],
        recommendation=RecommendationSchema(action="a", rationale="r2"),
    )

    report = schema.to_domain()

    assert report.summary == "s"
    assert len(report.findings) == 1
    assert report.recommendation is not None
    assert report.recommendation.action == "a"


def test_investigation_report_schema_to_domain_without_recommendation() -> None:
    schema = InvestigationReportSchema(summary="s", root_cause="r")

    report = schema.to_domain()

    assert report.recommendation is None
    assert report.findings == ()
