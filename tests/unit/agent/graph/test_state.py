from incidentiq.agent.graph.state import initial_agent_state, initial_state
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="Order service returning 500s",
        description="Elevated error rate on order-service",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


def test_initial_state_carries_the_incident() -> None:
    incident = _make_incident()

    state = initial_state(incident)

    assert state["incident"] is incident


def test_initial_state_starts_empty() -> None:
    state = initial_state(_make_incident())

    assert state["retrieved_context"] == []
    assert state["findings"] == []
    assert state["report"] is None


def test_initial_agent_state_carries_the_incident() -> None:
    incident = _make_incident()

    state = initial_agent_state(incident)

    assert state["incident"] is incident


def test_initial_agent_state_starts_empty() -> None:
    state = initial_agent_state(_make_incident())

    assert state["classification"] == ""
    assert state["planned_tools"] == []
    assert state["evidence"] == []
    assert state["findings"] == []
    assert state["recommendation"] is None
    assert state["iteration"] == 0
    assert state["sufficient"] is False
