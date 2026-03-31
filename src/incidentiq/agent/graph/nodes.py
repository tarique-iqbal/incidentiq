from __future__ import annotations

from typing import Any

from incidentiq.agent.graph.playbook import (
    EVIDENCE_SOURCE_BY_TOOL,
    build_tool_args,
    plan_for_classification,
)
from incidentiq.agent.graph.state import AgentState, InvestigationState
from incidentiq.agent.tools.errors import ToolExecutionError
from incidentiq.agent.tools.registry import ToolRegistry
from incidentiq.domain.enums import EvidenceSource
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.incident import Incident
from incidentiq.domain.ports.llm_port import LLMPort
from incidentiq.rag.retrieval.retriever import Retriever


def _context_text(state: InvestigationState) -> str:
    return "\n\n".join(str(result.payload.get("text", "")) for result in state["retrieved_context"])


class RetrieveContextNode:
    """Retrieves knowledge chunks relevant to the incident being investigated."""

    def __init__(self, retriever: Retriever, top_k: int = 5) -> None:
        self._retriever = retriever
        self._top_k = top_k

    async def __call__(self, state: InvestigationState) -> dict[str, Any]:
        incident = state["incident"]
        query = f"{incident.title}\n{incident.description}"
        results = await self._retriever.retrieve(query, top_k=self._top_k)
        return {"retrieved_context": results}


class AnalyzeNode:
    """Asks the LLM to produce a finding from the incident and retrieved context."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: InvestigationState) -> dict[str, Any]:
        incident = state["incident"]
        prompt = (
            f"Incident: {incident.title}\n"
            f"Description: {incident.description}\n"
            f"Service: {incident.service}\n"
            f"Severity: {incident.severity}\n\n"
            f"Relevant knowledge:\n{_context_text(state)}\n\n"
            "Analyze this incident and produce a single finding describing the most likely "
            "cause, with a confidence score between 0.0 and 1.0."
        )
        finding = await self._llm.generate_finding(prompt)
        return {"findings": [*state["findings"], finding]}


class GenerateReportNode:
    """Asks the LLM to produce the final investigation report."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: InvestigationState) -> dict[str, Any]:
        incident = state["incident"]
        findings_text = "\n".join(
            f"- {finding.description} (confidence: {finding.confidence})"
            for finding in state["findings"]
        )
        prompt = (
            f"Incident: {incident.title}\n"
            f"Description: {incident.description}\n"
            f"Service: {incident.service}\n"
            f"Severity: {incident.severity}\n\n"
            f"Relevant knowledge:\n{_context_text(state)}\n\n"
            f"Findings so far:\n{findings_text}\n\n"
            "Write a full investigation report with a summary, root cause, the findings above, "
            "and a recommendation if one is warranted."
        )
        report = await self._llm.generate_investigation_report(prompt)
        return {"report": report}


def _evidence_text(state: AgentState) -> str:
    return "\n\n".join(
        f"[{evidence.source.value}] {evidence.summary}: {evidence.content}"
        for evidence in state["evidence"]
    )


class ClassifyIncidentNode:
    """Asks the LLM to assign a short category label used to select an investigation playbook."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        incident = state["incident"]
        prompt = (
            f"Incident: {incident.title}\n"
            f"Description: {incident.description}\n"
            f"Service: {incident.service}\n\n"
            "Classify this incident with a short category label (2-4 words, lowercase, "
            "hyphenated), such as 'kafka-consumer-lag', 'database-connection-exhaustion', "
            "'redis-memory-pressure', 'kubernetes-crashloop', 'deployment-regression', or "
            "'unknown'. Reply with only the label, nothing else."
        )
        classification = await self._llm.classify(prompt)
        return {"classification": classification}


class PlanInvestigationNode:
    """Selects an ordered list of tools to run based on the incident's classification."""

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        return {"planned_tools": plan_for_classification(state["classification"])}


class ExecuteToolsNode:
    """Runs the next planned tool and records its outcome as evidence."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        planned_tools = state["planned_tools"]
        if not planned_tools:
            return {"iteration": state["iteration"] + 1}

        tool_name, *remaining = planned_tools
        evidence = await self._run_tool(tool_name, state["incident"])

        return {
            "planned_tools": remaining,
            "evidence": [*state["evidence"], evidence],
            "iteration": state["iteration"] + 1,
        }

    async def _run_tool(self, tool_name: str, incident: Incident) -> Evidence:
        source = EVIDENCE_SOURCE_BY_TOOL.get(tool_name, EvidenceSource.RUNBOOK)
        tool = self._registry.get(tool_name)
        if tool is None:
            return Evidence(
                source=source,
                summary=f"Tool {tool_name!r} is not registered",
                content=f"No tool named {tool_name!r} was found in the tool registry.",
            )

        try:
            args = build_tool_args(tool_name, incident)
            result = await tool.run(args)
        except ToolExecutionError as exc:
            return Evidence(source=source, summary=f"{tool_name} failed", content=str(exc))

        return Evidence(
            source=source,
            summary=f"{tool_name} result for {incident.service}",
            content=result.model_dump_json(),
        )


class EvaluateEvidenceNode:
    """Asks the LLM whether the collected evidence is enough to determine a root cause."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        incident = state["incident"]
        prompt = (
            f"Incident: {incident.title}\n"
            f"Classification: {state['classification']}\n\n"
            f"Evidence collected so far:\n{_evidence_text(state)}\n\n"
            "Is this evidence sufficient to determine the root cause? Answer yes or no."
        )
        sufficient = await self._llm.confirm(prompt)
        return {"sufficient": sufficient}


class RootCauseAnalysisNode:
    """Asks the LLM to produce a root-cause finding grounded in the collected evidence."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        incident = state["incident"]
        prompt = (
            f"Incident: {incident.title}\n"
            f"Description: {incident.description}\n"
            f"Classification: {state['classification']}\n\n"
            f"Evidence collected:\n{_evidence_text(state)}\n\n"
            "Analyze the evidence and produce a single finding describing the root cause, "
            "with a confidence score between 0.0 and 1.0."
        )
        finding = await self._llm.generate_finding(prompt)
        return {"findings": [*state["findings"], finding]}


class RecommendationNode:
    """Asks the LLM to produce a remediation recommendation."""

    def __init__(self, llm: LLMPort) -> None:
        self._llm = llm

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        incident = state["incident"]
        findings_text = "\n".join(
            f"- {finding.description} (confidence: {finding.confidence})"
            for finding in state["findings"]
        )
        prompt = (
            f"Incident: {incident.title}\n"
            f"Root cause findings:\n{findings_text}\n\n"
            "Recommend a remediation action and explain the rationale."
        )
        recommendation = await self._llm.generate_recommendation(prompt)
        return {"recommendation": recommendation}
