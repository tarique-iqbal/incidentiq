from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from incidentiq.agent.graph.routing import route_after_evaluate_evidence
from incidentiq.agent.graph.state import AgentState, InvestigationState


def add_v1_edges(
    builder: StateGraph[InvestigationState, None, InvestigationState, InvestigationState],
) -> None:
    """Wires the v1 linear pipeline: retrieve context, analyze, generate report."""
    builder.add_edge(START, "retrieve_context")
    builder.add_edge("retrieve_context", "analyze")
    builder.add_edge("analyze", "generate_report")
    builder.add_edge("generate_report", END)


def add_agent_edges(builder: StateGraph[AgentState, None, AgentState, AgentState]) -> None:
    """Wires the v2 agent graph, looping execute_tools until evaluate_evidence says stop."""
    builder.add_edge(START, "classify_incident")
    builder.add_edge("classify_incident", "plan_investigation")
    builder.add_edge("plan_investigation", "execute_tools")
    builder.add_edge("execute_tools", "evaluate_evidence")
    builder.add_conditional_edges(
        "evaluate_evidence",
        route_after_evaluate_evidence,
        {
            "execute_tools": "execute_tools",
            "root_cause_analysis": "root_cause_analysis",
        },
    )
    builder.add_edge("root_cause_analysis", "recommendation")
    builder.add_edge("recommendation", END)
