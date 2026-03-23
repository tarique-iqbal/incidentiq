from __future__ import annotations

from typing import TypedDict

from incidentiq.domain.finding import Finding
from incidentiq.domain.incident import Incident
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.ports.vector_store_port import VectorSearchResult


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
