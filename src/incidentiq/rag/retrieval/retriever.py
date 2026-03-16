from __future__ import annotations

from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.rag.retrieval.filters import RetrievalFilters
from incidentiq.rag.retrieval.reranker import Reranker


class Retriever:
    """Retrieves relevant knowledge chunks for a question: embed, search, filter, rerank."""

    def __init__(
        self,
        embedder: EmbeddingPort,
        vector_store: VectorStorePort,
        reranker: Reranker | None = None,
        top_k: int = 5,
        rerank_multiplier: int = 3,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._reranker = reranker
        self._top_k = top_k
        self._rerank_multiplier = rerank_multiplier

    async def retrieve(
        self,
        question: str,
        filters: RetrievalFilters | None = None,
        top_k: int | None = None,
    ) -> list[VectorSearchResult]:
        effective_top_k = top_k if top_k is not None else self._top_k
        query_vector = (await self._embedder.embed([question]))[0]
        candidate_k = (
            effective_top_k * self._rerank_multiplier if self._reranker else effective_top_k
        )

        results = await self._vector_store.search(
            query_vector,
            top_k=candidate_k,
            filters=filters.to_dict() if filters is not None else None,
        )

        if self._reranker is not None:
            results = self._reranker.rerank(question, results)

        return results[:effective_top_k]
