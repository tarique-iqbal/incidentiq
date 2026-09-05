from incidentiq.agent.graph.routing import route_after_evaluate_evidence
from incidentiq.agent.graph.state import initial_agent_state
from incidentiq.config.constants import MAX_AGENT_ITERATIONS
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="t",
        description="d",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


def test_routes_to_root_cause_when_sufficient() -> None:
    state = initial_agent_state(_make_incident())
    state["sufficient"] = True
    state["planned_tools"] = ["search_runbooks"]

    assert route_after_evaluate_evidence(state) == "root_cause_analysis"


def test_routes_to_execute_tools_when_insufficient_and_plan_remains() -> None:
    state = initial_agent_state(_make_incident())
    state["sufficient"] = False
    state["planned_tools"] = ["search_runbooks"]

    assert route_after_evaluate_evidence(state) == "execute_tools"


def test_routes_to_root_cause_when_plan_exhausted() -> None:
    state = initial_agent_state(_make_incident())
    state["sufficient"] = False
    state["planned_tools"] = []

    assert route_after_evaluate_evidence(state) == "root_cause_analysis"


def test_routes_to_root_cause_when_iteration_budget_spent() -> None:
    state = initial_agent_state(_make_incident())
    state["sufficient"] = False
    state["planned_tools"] = ["search_runbooks"]
    state["iteration"] = MAX_AGENT_ITERATIONS

    assert route_after_evaluate_evidence(state) == "root_cause_analysis"
