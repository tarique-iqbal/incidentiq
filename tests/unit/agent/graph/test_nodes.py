from typing import Any

from pydantic import BaseModel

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
from incidentiq.agent.graph.state import initial_agent_state, initial_state
from incidentiq.agent.tools.errors import ToolExecutionError
from incidentiq.agent.tools.registry import ToolRegistry
from incidentiq.agent.tools.search_runbooks import SearchRunbooksArgs
from incidentiq.domain.enums import EvidenceSource
from incidentiq.domain.finding import Finding
from incidentiq.domain.incident import Incident
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.llm_port import LLMPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity
from incidentiq.rag.retrieval.retriever import Retriever


class _FakeEmbedder(EmbeddingPort):
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class _FakeVectorStore(VectorStorePort):
    def __init__(self, results: list[VectorSearchResult]) -> None:
        self._results = results

    async def ensure_collection(self, dimension: int) -> None:
        raise NotImplementedError

    async def upsert(
        self, ids: list[str], vectors: list[list[float]], payloads: list[dict[str, Any]]
    ) -> None:
        raise NotImplementedError

    async def search(
        self, query_vector: list[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        return self._results[:top_k]


class _FakeLLM(LLMPort):
    def __init__(
        self,
        finding: Finding | None = None,
        report: InvestigationReport | None = None,
        recommendation: Recommendation | None = None,
        classification: str = "",
        sufficient: bool = False,
    ) -> None:
        self._finding = finding
        self._report = report
        self._recommendation = recommendation
        self._classification = classification
        self._sufficient = sufficient
        self.finding_prompts: list[str] = []
        self.report_prompts: list[str] = []

    async def generate_finding(self, prompt: str) -> Finding:
        self.finding_prompts.append(prompt)
        assert self._finding is not None
        return self._finding

    async def generate_recommendation(self, prompt: str) -> Recommendation:
        assert self._recommendation is not None
        return self._recommendation

    async def classify(self, prompt: str) -> str:
        return self._classification

    async def confirm(self, prompt: str) -> bool:
        return self._sufficient

    async def generate_investigation_report(self, prompt: str) -> InvestigationReport:
        self.report_prompts.append(prompt)
        assert self._report is not None
        return self._report


class _StubToolResult(BaseModel):
    value: str = "ok"


class _FakeSucceedingTool:
    name = "search_runbooks"
    description = "stub"
    args_schema = SearchRunbooksArgs

    async def run(self, args: Any) -> _StubToolResult:
        return _StubToolResult()


class _FakeFailingTool:
    name = "search_runbooks"
    description = "stub"
    args_schema = SearchRunbooksArgs

    async def run(self, args: Any) -> _StubToolResult:
        raise ToolExecutionError("search_runbooks", "boom")


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="Order service returning 500s",
        description="Elevated error rate on order-service",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


async def test_retrieve_context_node_populates_state() -> None:
    results = [VectorSearchResult(id="1", score=0.9, payload={"text": "steps"})]
    retriever = Retriever(_FakeEmbedder(), _FakeVectorStore(results), top_k=3)
    node = RetrieveContextNode(retriever)
    state = initial_state(_make_incident())

    update = await node(state)

    assert update["retrieved_context"] == results


async def test_analyze_node_appends_finding() -> None:
    finding = Finding(description="Pool exhausted", confidence=Confidence(0.9))
    llm = _FakeLLM(finding=finding)
    node = AnalyzeNode(llm)
    state = initial_state(_make_incident())

    update = await node(state)

    assert update["findings"] == [finding]
    assert len(llm.finding_prompts) == 1
    assert "Order service returning 500s" in llm.finding_prompts[0]


async def test_generate_report_node_sets_report() -> None:
    report = InvestigationReport(summary="s", root_cause="r")
    llm = _FakeLLM(report=report)
    node = GenerateReportNode(llm)
    state = initial_state(_make_incident())

    update = await node(state)

    assert update["report"] is report
    assert len(llm.report_prompts) == 1


async def test_classify_incident_node_sets_classification() -> None:
    llm = _FakeLLM(classification="kafka-consumer-lag")
    node = ClassifyIncidentNode(llm)
    state = initial_agent_state(_make_incident())

    update = await node(state)

    assert update["classification"] == "kafka-consumer-lag"


async def test_plan_investigation_node_sets_planned_tools() -> None:
    node = PlanInvestigationNode()
    state = initial_agent_state(_make_incident())
    state["classification"] = "kafka-consumer-lag"

    update = await node(state)

    assert update["planned_tools"] == ["search_runbooks", "inspect_kafka"]


async def test_execute_tools_node_runs_next_tool_and_records_evidence() -> None:
    registry = ToolRegistry([_FakeSucceedingTool()])
    node = ExecuteToolsNode(registry)
    state = initial_agent_state(_make_incident())
    state["planned_tools"] = ["search_runbooks"]

    update = await node(state)

    assert update["planned_tools"] == []
    assert len(update["evidence"]) == 1
    assert update["evidence"][0].source is EvidenceSource.RUNBOOK
    assert update["iteration"] == 1


async def test_execute_tools_node_records_failure_as_evidence() -> None:
    registry = ToolRegistry([_FakeFailingTool()])
    node = ExecuteToolsNode(registry)
    state = initial_agent_state(_make_incident())
    state["planned_tools"] = ["search_runbooks"]

    update = await node(state)

    assert "failed" in update["evidence"][0].summary


async def test_execute_tools_node_handles_unregistered_tool() -> None:
    registry = ToolRegistry([])
    node = ExecuteToolsNode(registry)
    state = initial_agent_state(_make_incident())
    state["planned_tools"] = ["search_runbooks"]

    update = await node(state)

    assert "not registered" in update["evidence"][0].summary


async def test_execute_tools_node_noop_when_plan_empty() -> None:
    registry = ToolRegistry([])
    node = ExecuteToolsNode(registry)
    state = initial_agent_state(_make_incident())

    update = await node(state)

    assert update == {"iteration": 1}


async def test_evaluate_evidence_node_sets_sufficient() -> None:
    llm = _FakeLLM(sufficient=True)
    node = EvaluateEvidenceNode(llm)
    state = initial_agent_state(_make_incident())

    update = await node(state)

    assert update["sufficient"] is True


async def test_root_cause_analysis_node_appends_finding() -> None:
    finding = Finding(description="Pool exhausted", confidence=Confidence(0.9))
    llm = _FakeLLM(finding=finding)
    node = RootCauseAnalysisNode(llm)
    state = initial_agent_state(_make_incident())

    update = await node(state)

    assert update["findings"] == [finding]


async def test_recommendation_node_sets_recommendation() -> None:
    recommendation = Recommendation(action="Restart pod", rationale="OOMKilled")
    llm = _FakeLLM(recommendation=recommendation)
    node = RecommendationNode(llm)
    state = initial_agent_state(_make_incident())

    update = await node(state)

    assert update["recommendation"] is recommendation
