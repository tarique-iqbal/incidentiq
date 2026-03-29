import pytest

from incidentiq.agent.graph.playbook import build_tool_args, plan_for_classification
from incidentiq.agent.tools.check_deployments import CheckDeploymentsArgs
from incidentiq.agent.tools.inspect_kafka import InspectKafkaArgs
from incidentiq.agent.tools.query_prometheus import QueryPrometheusArgs
from incidentiq.agent.tools.search_incidents import SearchIncidentsArgs
from incidentiq.agent.tools.search_logs import SearchLogsArgs
from incidentiq.agent.tools.search_runbooks import SearchRunbooksArgs
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="Order service Kafka consumer lag",
        description="payment.completed lag is climbing",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


@pytest.mark.parametrize(
    ("classification", "expected"),
    [
        ("kafka-consumer-lag", ["search_runbooks", "inspect_kafka"]),
        ("database-connection-exhaustion", ["search_runbooks", "query_prometheus"]),
        ("redis-memory-pressure", ["search_runbooks", "query_prometheus"]),
        ("kubernetes-crashloop", ["search_runbooks", "check_deployments"]),
        ("deployment-regression", ["search_runbooks", "check_deployments"]),
    ],
)
def test_plan_for_classification_matches_known_categories(
    classification: str, expected: list[str]
) -> None:
    assert plan_for_classification(classification) == expected


def test_plan_for_classification_defaults_when_unrecognized() -> None:
    assert plan_for_classification("unknown") == ["search_runbooks", "search_incidents"]


def test_build_tool_args_search_runbooks() -> None:
    args = build_tool_args("search_runbooks", _make_incident())
    assert isinstance(args, SearchRunbooksArgs)
    assert args.service == "order-service"


def test_build_tool_args_search_incidents() -> None:
    args = build_tool_args("search_incidents", _make_incident())
    assert isinstance(args, SearchIncidentsArgs)


def test_build_tool_args_query_prometheus() -> None:
    args = build_tool_args("query_prometheus", _make_incident())
    assert isinstance(args, QueryPrometheusArgs)
    assert "order-service" in args.promql


def test_build_tool_args_search_logs() -> None:
    args = build_tool_args("search_logs", _make_incident())
    assert isinstance(args, SearchLogsArgs)
    assert "order-service" in args.logql


def test_build_tool_args_inspect_kafka() -> None:
    args = build_tool_args("inspect_kafka", _make_incident())
    assert isinstance(args, InspectKafkaArgs)
    assert args.consumer_group == "order-service-consumers"


def test_build_tool_args_check_deployments() -> None:
    args = build_tool_args("check_deployments", _make_incident())
    assert isinstance(args, CheckDeploymentsArgs)
    assert args.service == "order-service"


def test_build_tool_args_rejects_unknown_tool() -> None:
    with pytest.raises(ValueError, match="No argument builder"):
        build_tool_args("nonexistent_tool", _make_incident())
