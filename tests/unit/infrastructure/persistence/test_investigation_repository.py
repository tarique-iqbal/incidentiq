from datetime import UTC, datetime

from incidentiq.domain.enums import EvidenceSource, InvestigationStatus
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation import InvestigationId
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.infrastructure.persistence.investigation_repository import (
    _dict_to_evidence,
    _dict_to_finding,
    _dict_to_recommendation,
    _evidence_to_dict,
    _finding_to_dict,
    _recommendation_to_dict,
    _row_to_investigation,
)


def test_evidence_round_trips_through_dict() -> None:
    evidence = Evidence(source=EvidenceSource.METRICS, summary="s", content="c")
    restored = _dict_to_evidence(_evidence_to_dict(evidence))
    assert restored == evidence


def test_finding_round_trips_through_dict() -> None:
    evidence = Evidence(source=EvidenceSource.LOGS, summary="s", content="c")
    finding = Finding(
        description="Pool exhausted",
        confidence=Confidence(0.8),
        supporting_evidence=(evidence,),
    )
    restored = _dict_to_finding(_finding_to_dict(finding))
    assert restored == finding


def test_recommendation_round_trips_through_dict() -> None:
    recommendation = Recommendation(action="Restart pod", rationale="OOMKilled")
    restored = _dict_to_recommendation(_recommendation_to_dict(recommendation))
    assert restored == recommendation


def test_row_to_investigation_with_no_recommendation() -> None:
    investigation_id = InvestigationId.generate()
    incident_id = IncidentId.generate()
    row = {
        "id": investigation_id.value,
        "incident_id": incident_id.value,
        "status": "pending",
        "evidence": [],
        "findings": [],
        "recommendation": None,
        "started_at": None,
        "completed_at": None,
    }

    investigation = _row_to_investigation(row)

    assert investigation.id == investigation_id
    assert investigation.incident_id == incident_id
    assert investigation.status is InvestigationStatus.PENDING
    assert investigation.recommendation is None


def test_row_to_investigation_with_nested_evidence_and_recommendation() -> None:
    evidence = Evidence(source=EvidenceSource.METRICS, summary="s", content="c")
    recommendation = Recommendation(action="Restart pod", rationale="OOMKilled")
    row = {
        "id": InvestigationId.generate().value,
        "incident_id": IncidentId.generate().value,
        "status": "completed",
        "evidence": [_evidence_to_dict(evidence)],
        "findings": [],
        "recommendation": _recommendation_to_dict(recommendation),
        "started_at": datetime.now(UTC),
        "completed_at": datetime.now(UTC),
    }

    investigation = _row_to_investigation(row)

    assert investigation.evidence == [evidence]
    assert investigation.recommendation == recommendation
    assert investigation.status is InvestigationStatus.COMPLETED
