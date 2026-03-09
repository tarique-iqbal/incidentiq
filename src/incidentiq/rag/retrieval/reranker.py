from __future__ import annotations

import re

from incidentiq.domain.ports.vector_store_port import VectorSearchResult

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN_PATTERN.findall(text.lower()))


def _keyword_overlap(query_terms: set[str], text: str) -> float:
    if not query_terms:
        return 0.0
    text_terms = _tokenize(text)
    if not text_terms:
        return 0.0
    return len(query_terms & text_terms) / len(query_terms)


class Reranker:
    """Reranks vector search results by blending vector score with lexical query overlap."""

    def __init__(self, keyword_weight: float = 0.3) -> None:
        if not 0.0 <= keyword_weight <= 1.0:
            raise ValueError("keyword_weight must be between 0.0 and 1.0")
        self._keyword_weight = keyword_weight

    def rerank(self, query: str, results: list[VectorSearchResult]) -> list[VectorSearchResult]:
        if not results:
            return []
        query_terms = _tokenize(query)
        scored = [(self._combined_score(query_terms, result), result) for result in results]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [result for _, result in scored]

    def _combined_score(self, query_terms: set[str], result: VectorSearchResult) -> float:
        text = str(result.payload.get("text", ""))
        overlap = _keyword_overlap(query_terms, text)
        return (1 - self._keyword_weight) * result.score + self._keyword_weight * overlap
