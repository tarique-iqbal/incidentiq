from langgraph.graph import END, START, StateGraph

from incidentiq.agent.graph.edges import add_agent_edges, add_v1_edges
from incidentiq.agent.graph.routing import route_after_evaluate_evidence
from incidentiq.agent.graph.state import AgentState, InvestigationState


def test_v1_edges_wire_the_linear_pipeline() -> None:
    builder: StateGraph[InvestigationState, None, InvestigationState, InvestigationState] = (
        StateGraph(InvestigationState)
    )

    add_v1_edges(builder)

    assert builder.edges == {
        (START, "retrieve_context"),
        ("retrieve_context", "analyze"),
        ("analyze", "generate_report"),
        ("generate_report", END),
    }


def test_agent_edges_wire_the_classify_plan_execute_loop() -> None:
    builder: StateGraph[AgentState, None, AgentState, AgentState] = StateGraph(AgentState)

    add_agent_edges(builder)

    assert builder.edges == {
        (START, "classify_incident"),
        ("classify_incident", "plan_investigation"),
        ("plan_investigation", "execute_tools"),
        ("execute_tools", "evaluate_evidence"),
        ("root_cause_analysis", "recommendation"),
        ("recommendation", END),
    }
    branch = builder.branches["evaluate_evidence"][route_after_evaluate_evidence.__name__]
    assert branch.ends == {
        "execute_tools": "execute_tools",
        "root_cause_analysis": "root_cause_analysis",
    }
