from __future__ import annotations

from typing import Any

from incidentiq.agent.graph.state import InvestigationState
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
