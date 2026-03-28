from typing import Any

from pydantic import BaseModel

from incidentiq.agent.tools.check_deployments import DeploymentRecord
from incidentiq.agent.tools.inspect_kafka import ConsumerGroupLag
from incidentiq.agent.tools.query_prometheus import PrometheusSample
from incidentiq.agent.tools.registry import ToolRegistry, build_default_registry
from incidentiq.agent.tools.search_logs import LogEntry
from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.rag.retrieval.retriever import Retriever


class _FakeToolArgs(BaseModel):
    pass


class _FakeTool:
    name = "fake_tool"
    description = "does nothing"
    args_schema = _FakeToolArgs

    async def run(self, args: Any) -> None:
        return None


class _FakeEmbedder(EmbeddingPort):
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class _FakeVectorStore(VectorStorePort):
    async def ensure_collection(self, dimension: int) -> None:
        raise NotImplementedError

    async def upsert(
        self, ids: list[str], vectors: list[list[float]], payloads: list[dict[str, Any]]
    ) -> None:
        raise NotImplementedError

    async def search(
        self, query_vector: list[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        return []


class _FakePrometheusClient:
    async def instant_query(self, promql: str) -> list[PrometheusSample]:
        return []


class _FakeLokiClient:
    async def query(self, logql: str, limit: int) -> list[LogEntry]:
        return []


class _FakeKafkaClient:
    async def describe_consumer_group(self, consumer_group: str) -> list[ConsumerGroupLag]:
        return []


class _FakeDeploymentClient:
    async def recent_deployments(self, service: str, limit: int) -> list[DeploymentRecord]:
        return []


def test_registry_looks_up_by_name() -> None:
    registry = ToolRegistry([_FakeTool()])

    assert registry.get("fake_tool") is not None
    assert registry.get("missing") is None
    assert registry.names() == ["fake_tool"]
    assert list(registry) == [registry.get("fake_tool")]


def test_build_default_registry_wires_all_six_tools() -> None:
    retriever = Retriever(_FakeEmbedder(), _FakeVectorStore())

    registry = build_default_registry(
        retriever,
        _FakePrometheusClient(),
        _FakeLokiClient(),
        _FakeKafkaClient(),
        _FakeDeploymentClient(),
    )

    assert set(registry.names()) == {
        "search_runbooks",
        "search_incidents",
        "query_prometheus",
        "search_logs",
        "inspect_kafka",
        "check_deployments",
    }
