from __future__ import annotations

from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from incidentiq.agent.graph.edges import add_agent_edges, add_v1_edges
from incidentiq.agent.graph.nodes import (
    AnalyzeNode,
    ClassifyIncidentNode,
    EvaluateEvidenceNode,
    ExecuteToolsNode,
    GenerateReportNode,
    PlanInvestigationNode,
    RecommendationNode,
    RetrieveContextNode,
    RootCauseAnalysisNode,
)
from incidentiq.agent.graph.state import AgentState, InvestigationState
from incidentiq.agent.tools.registry import ToolRegistry
from incidentiq.domain.ports.llm_port import LLMPort
from incidentiq.rag.retrieval.retriever import Retriever

InvestigationGraph = CompiledStateGraph[
    InvestigationState, None, InvestigationState, InvestigationState
]
AgentGraph = CompiledStateGraph[AgentState, None, AgentState, AgentState]


def build_investigation_graph(retriever: Retriever, llm: LLMPort) -> InvestigationGraph:
    """Builds the v1 investigation graph: retrieve context -> analyze -> generate report."""
    builder = StateGraph(InvestigationState)
    builder.add_node("retrieve_context", RetrieveContextNode(retriever))
    builder.add_node("analyze", AnalyzeNode(llm))
    builder.add_node("generate_report", GenerateReportNode(llm))
    add_v1_edges(builder)
    return builder.compile()


def build_agent_graph(llm: LLMPort, tool_registry: ToolRegistry) -> AgentGraph:
    """Builds the v2 agent graph: classify, plan, execute tools (looping), root cause, recommend."""
    builder = StateGraph(AgentState)
    builder.add_node("classify_incident", ClassifyIncidentNode(llm))
    builder.add_node("plan_investigation", PlanInvestigationNode())
    builder.add_node("execute_tools", ExecuteToolsNode(tool_registry))
    builder.add_node("evaluate_evidence", EvaluateEvidenceNode(llm))
    builder.add_node("root_cause_analysis", RootCauseAnalysisNode(llm))
    builder.add_node("recommendation", RecommendationNode(llm))
    add_agent_edges(builder)
    return builder.compile()
