from langgraph.graph import END, START, StateGraph

from incidentiq.agent.graph.edges import add_v1_edges
from incidentiq.agent.graph.state import InvestigationState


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
