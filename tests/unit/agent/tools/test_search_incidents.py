from typing import Any

import pytest
from pydantic import ValidationError

from incidentiq.agent.tools.search_incidents import SearchIncidentsArgs, SearchIncidentsTool
from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.rag.retrieval.retriever import Retriever


class _FakeEmbedder(EmbeddingPort):
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class _FakeVectorStore(VectorStorePort):
    def __init__(self, results: list[VectorSearchResult]) -> None:
        self._results = results
        self.last_filters: dict[str, Any] | None = None

    async def ensure_collection(self, dimension: int) -> None:
        raise NotImplementedError

    async def upsert(
        self, ids: list[str], vectors: list[list[float]], payloads: list[dict[str, Any]]
    ) -> None:
        raise NotImplementedError

    async def search(
        self, query_vector: list[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        self.last_filters = filters
        return self._results[:top_k]


def test_args_reject_empty_query() -> None:
    with pytest.raises(ValidationError):
        SearchIncidentsArgs(query="")


async def test_search_incidents_maps_results_and_filters_by_type() -> None:
    results = [
        VectorSearchResult(
            id="1",
            score=0.8,
            payload={
                "source_path": "incidents/INC-002-kafka-consumer-lag.md",
                "title": "INC-002: Order Service Kafka Consumer Lag",
                "text": "postmortem details",
                "severity": "SEV2",
                "status": "resolved",
            },
        )
    ]
    vector_store = _FakeVectorStore(results)
    retriever = Retriever(_FakeEmbedder(), vector_store, top_k=3)
    tool = SearchIncidentsTool(retriever)

    result = await tool.run(SearchIncidentsArgs(query="kafka lag"))

    assert len(result.matches) == 1
    assert result.matches[0].severity == "SEV2"
    assert result.matches[0].status == "resolved"
    assert vector_store.last_filters == {"type": "incident"}


async def test_search_incidents_applies_optional_service_filter() -> None:
    vector_store = _FakeVectorStore([])
    retriever = Retriever(_FakeEmbedder(), vector_store, top_k=3)
    tool = SearchIncidentsTool(retriever)

    await tool.run(SearchIncidentsArgs(query="lag", service="order-service"))

    assert vector_store.last_filters == {"type": "incident", "service": "order-service"}
