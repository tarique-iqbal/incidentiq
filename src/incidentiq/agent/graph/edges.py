from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from incidentiq.agent.graph.state import InvestigationState


def add_v1_edges(
    builder: StateGraph[InvestigationState, None, InvestigationState, InvestigationState],
) -> None:
    """Wires the v1 linear pipeline: retrieve context, analyze, generate report."""
    builder.add_edge(START, "retrieve_context")
    builder.add_edge("retrieve_context", "analyze")
    builder.add_edge("analyze", "generate_report")
    builder.add_edge("generate_report", END)
