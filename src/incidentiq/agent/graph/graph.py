from __future__ import annotations

from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from incidentiq.agent.graph.edges import add_v1_edges
from incidentiq.agent.graph.nodes import AnalyzeNode, GenerateReportNode, RetrieveContextNode
from incidentiq.agent.graph.state import InvestigationState
from incidentiq.domain.ports.llm_port import LLMPort
from incidentiq.rag.retrieval.retriever import Retriever

InvestigationGraph = CompiledStateGraph[
    InvestigationState, None, InvestigationState, InvestigationState
]


def build_investigation_graph(retriever: Retriever, llm: LLMPort) -> InvestigationGraph:
    """Builds the v1 investigation graph: retrieve context -> analyze -> generate report."""
    builder = StateGraph(InvestigationState)
    builder.add_node("retrieve_context", RetrieveContextNode(retriever))
    builder.add_node("analyze", AnalyzeNode(llm))
    builder.add_node("generate_report", GenerateReportNode(llm))
    add_v1_edges(builder)
    return builder.compile()
