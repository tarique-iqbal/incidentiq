import pytest

from incidentiq.domain.enums import EvidenceSource, InvestigationStatus
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.exceptions import InvalidStateTransitionError
from incidentiq.domain.investigation import Investigation, InvestigationId
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.incident_id import IncidentId


def _make_investigation() -> Investigation:
    return Investigation(id=InvestigationId.generate(), incident_id=IncidentId.generate())


def test_new_investigation_starts_pending() -> None:
    investigation = _make_investigation()
    assert investigation.status is InvestigationStatus.PENDING
    assert investigation.is_terminal is False


def test_start_sets_in_progress_and_started_at() -> None:
    investigation = _make_investigation()
    investigation.start()
    assert investigation.status is InvestigationStatus.IN_PROGRESS
    assert investigation.started_at is not None


def test_add_evidence_before_start_raises() -> None:
    investigation = _make_investigation()
    evidence = Evidence(source=EvidenceSource.METRICS, summary="s", content="c")
    with pytest.raises(InvalidStateTransitionError):
        investigation.add_evidence(evidence)


def test_add_evidence_while_in_progress() -> None:
    investigation = _make_investigation()
    investigation.start()
    evidence = Evidence(source=EvidenceSource.METRICS, summary="s", content="c")
    investigation.add_evidence(evidence)
    assert investigation.evidence == [evidence]


def test_complete_sets_recommendation_and_completed_at() -> None:
    investigation = _make_investigation()
    investigation.start()
    recommendation = Recommendation(action="Restart pod", rationale="OOMKilled")

    investigation.complete(recommendation)

    assert investigation.status is InvestigationStatus.COMPLETED
    assert investigation.recommendation is recommendation
    assert investigation.completed_at is not None
    assert investigation.is_terminal is True


def test_fail_marks_terminal() -> None:
    investigation = _make_investigation()
    investigation.start()
    investigation.fail()
    assert investigation.status is InvestigationStatus.FAILED
    assert investigation.is_terminal is True


def test_cannot_transition_out_of_completed() -> None:
    investigation = _make_investigation()
    investigation.start()
    investigation.complete()
    with pytest.raises(InvalidStateTransitionError):
        investigation.start()


def test_cannot_start_twice() -> None:
    investigation = _make_investigation()
    investigation.start()
    with pytest.raises(InvalidStateTransitionError):
        investigation.start()
