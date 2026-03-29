from __future__ import annotations

from typing import TypedDict

from incidentiq.domain.evidence import Evidence
from incidentiq.domain.finding import Finding
from incidentiq.domain.incident import Incident
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.ports.vector_store_port import VectorSearchResult
from incidentiq.domain.recommendation import Recommendation


class InvestigationState(TypedDict):
    """State threaded through the v1 investigation graph: retrieve, analyze, report."""

    incident: Incident
    retrieved_context: list[VectorSearchResult]
    findings: list[Finding]
    report: InvestigationReport | None


def initial_state(incident: Incident) -> InvestigationState:
    return {
        "incident": incident,
        "retrieved_context": [],
        "findings": [],
        "report": None,
    }


class AgentState(TypedDict):
    """State threaded through the v2 agent graph.

    Classify -> plan -> execute tools (looping until sufficient) -> root cause -> recommend.
    """

    incident: Incident
    classification: str
    planned_tools: list[str]
    evidence: list[Evidence]
    findings: list[Finding]
    recommendation: Recommendation | None
    iteration: int
    sufficient: bool


def initial_agent_state(incident: Incident) -> AgentState:
    return {
        "incident": incident,
        "classification": "",
        "planned_tools": [],
        "evidence": [],
        "findings": [],
        "recommendation": None,
        "iteration": 0,
        "sufficient": False,
    }
