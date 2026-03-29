from __future__ import annotations

from pydantic import BaseModel

from incidentiq.agent.tools.check_deployments import CheckDeploymentsArgs
from incidentiq.agent.tools.inspect_kafka import InspectKafkaArgs
from incidentiq.agent.tools.query_prometheus import QueryPrometheusArgs
from incidentiq.agent.tools.search_incidents import SearchIncidentsArgs
from incidentiq.agent.tools.search_logs import SearchLogsArgs
from incidentiq.agent.tools.search_runbooks import SearchRunbooksArgs
from incidentiq.domain.enums import EvidenceSource
from incidentiq.domain.incident import Incident

_PLAYBOOK_BY_CATEGORY_KEYWORD: dict[str, list[str]] = {
    "kafka": ["search_runbooks", "inspect_kafka"],
    "database": ["search_runbooks", "query_prometheus"],
    "postgres": ["search_runbooks", "query_prometheus"],
    "redis": ["search_runbooks", "query_prometheus"],
    "kubernetes": ["search_runbooks", "check_deployments"],
    "crashloop": ["search_runbooks", "check_deployments"],
    "deployment": ["search_runbooks", "check_deployments"],
    "latency": ["search_runbooks", "query_prometheus"],
    "error": ["search_runbooks", "search_logs"],
}
_DEFAULT_PLAYBOOK: list[str] = ["search_runbooks", "search_incidents"]

EVIDENCE_SOURCE_BY_TOOL: dict[str, EvidenceSource] = {
    "search_runbooks": EvidenceSource.RUNBOOK,
    "search_incidents": EvidenceSource.INCIDENT_HISTORY,
    "query_prometheus": EvidenceSource.METRICS,
    "search_logs": EvidenceSource.LOGS,
    "inspect_kafka": EvidenceSource.KAFKA,
    "check_deployments": EvidenceSource.DEPLOYMENT,
}


def plan_for_classification(classification: str) -> list[str]:
    """Maps a free-text incident classification onto an ordered list of tools to run."""
    normalized = classification.lower()
    for keyword, plan in _PLAYBOOK_BY_CATEGORY_KEYWORD.items():
        if keyword in normalized:
            return list(plan)
    return list(_DEFAULT_PLAYBOOK)


def build_tool_args(tool_name: str, incident: Incident) -> BaseModel:
    """Deterministically derives tool arguments from the incident being investigated."""
    query = f"{incident.title}. {incident.description}"
    service = str(incident.service)

    if tool_name == "search_runbooks":
        return SearchRunbooksArgs(query=query, service=service)
    if tool_name == "search_incidents":
        return SearchIncidentsArgs(query=query, service=service)
    if tool_name == "query_prometheus":
        return QueryPrometheusArgs(promql=f'up{{service="{service}"}}')
    if tool_name == "search_logs":
        return SearchLogsArgs(logql=f'{{service="{service}"}}')
    if tool_name == "inspect_kafka":
        return InspectKafkaArgs(consumer_group=f"{service}-consumers")
    if tool_name == "check_deployments":
        return CheckDeploymentsArgs(service=service)
    raise ValueError(f"No argument builder for tool {tool_name!r}")
