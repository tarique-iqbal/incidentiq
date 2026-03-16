from typing import Any

from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.rag.retrieval.filters import RetrievalFilters
from incidentiq.rag.retrieval.reranker import Reranker
from incidentiq.rag.retrieval.retriever import Retriever


class _FakeEmbedder(EmbeddingPort):
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class _FakeVectorStore(VectorStorePort):
    def __init__(self, results: list[VectorSearchResult]) -> None:
        self._results = results
        self.last_call: tuple[list[float], int, dict[str, Any] | None] | None = None

    async def ensure_collection(self, dimension: int) -> None:
        raise NotImplementedError

    async def upsert(
        self, ids: list[str], vectors: list[list[float]], payloads: list[dict[str, Any]]
    ) -> None:
        raise NotImplementedError

    async def search(
        self, query_vector: list[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        self.last_call = (query_vector, top_k, filters)
        return self._results[:top_k]


def _results(count: int) -> list[VectorSearchResult]:
    return [
        VectorSearchResult(id=str(i), score=1 - i * 0.1, payload={"text": f"doc {i}"})
        for i in range(count)
    ]


async def test_retrieve_returns_top_k_results_without_reranker() -> None:
    vector_store = _FakeVectorStore(_results(10))
    retriever = Retriever(_FakeEmbedder(), vector_store, reranker=None, top_k=3)

    retrieved = await retriever.retrieve("some question")

    assert len(retrieved) == 3
    assert vector_store.last_call is not None
    assert vector_store.last_call[1] == 3


async def test_retrieve_fetches_more_candidates_when_reranking() -> None:
    vector_store = _FakeVectorStore(_results(10))
    retriever = Retriever(
        _FakeEmbedder(), vector_store, reranker=Reranker(), top_k=2, rerank_multiplier=3
    )

    retrieved = await retriever.retrieve("some question")

    assert vector_store.last_call is not None
    assert vector_store.last_call[1] == 6
    assert len(retrieved) == 2


async def test_retrieve_passes_filters_to_vector_store() -> None:
    vector_store = _FakeVectorStore([])
    retriever = Retriever(_FakeEmbedder(), vector_store, top_k=5)

    await retriever.retrieve("question", filters=RetrievalFilters(service="kafka"))

    assert vector_store.last_call is not None
    assert vector_store.last_call[2] == {"service": "kafka"}


async def test_retrieve_with_no_filters_passes_none() -> None:
    vector_store = _FakeVectorStore([])
    retriever = Retriever(_FakeEmbedder(), vector_store, top_k=5)

    await retriever.retrieve("question")

    assert vector_store.last_call is not None
    assert vector_store.last_call[2] is None


async def test_retrieve_top_k_override_takes_precedence() -> None:
    vector_store = _FakeVectorStore(_results(10))
    retriever = Retriever(_FakeEmbedder(), vector_store, top_k=5)

    retrieved = await retriever.retrieve("question", top_k=2)

    assert vector_store.last_call is not None
    assert vector_store.last_call[1] == 2
    assert len(retrieved) == 2
