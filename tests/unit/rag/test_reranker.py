import pytest

from incidentiq.domain.ports.vector_store_port import VectorSearchResult
from incidentiq.rag.retrieval.reranker import Reranker


def _result(id_: str, score: float, text: str) -> VectorSearchResult:
    return VectorSearchResult(id=id_, score=score, payload={"text": text})


def test_rejects_out_of_range_keyword_weight() -> None:
    with pytest.raises(ValueError, match="keyword_weight must be between 0.0 and 1.0"):
        Reranker(keyword_weight=1.5)


def test_rerank_boosts_lexical_overlap() -> None:
    reranker = Reranker(keyword_weight=0.5)
    results = [
        _result("low-overlap", score=0.9, text="unrelated content about payments"),
        _result("high-overlap", score=0.5, text="kafka consumer lag investigation steps"),
    ]

    reranked = reranker.rerank("kafka consumer lag", results)

    assert reranked[0].id == "high-overlap"


def test_rerank_ignores_lexical_overlap_when_weight_is_zero() -> None:
    reranker = Reranker(keyword_weight=0.0)
    results = [_result("a", 0.9, "x"), _result("b", 0.5, "kafka consumer lag")]

    reranked = reranker.rerank("kafka consumer lag", results)

    assert [r.id for r in reranked] == ["a", "b"]


def test_rerank_handles_empty_results() -> None:
    assert Reranker().rerank("query", []) == []


def test_rerank_handles_missing_text_payload() -> None:
    reranker = Reranker()
    results = [VectorSearchResult(id="no-text", score=0.5, payload={})]

    reranked = reranker.rerank("query", results)

    assert [r.id for r in reranked] == ["no-text"]
