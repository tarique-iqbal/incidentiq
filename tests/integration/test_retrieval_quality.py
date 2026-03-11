from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from qdrant_client import AsyncQdrantClient
from testcontainers.community.qdrant import QdrantContainer

from incidentiq.config.settings import Settings
from incidentiq.infrastructure.embeddings.embedding_adapter import OpenAIEmbeddingAdapter
from incidentiq.infrastructure.vector_store.qdrant import QdrantVectorStore
from incidentiq.rag.ingestion.chunker import TokenChunker
from incidentiq.rag.ingestion.loader import MarkdownDocumentLoader
from incidentiq.rag.ingestion.pipeline import IngestionPipeline
from incidentiq.rag.retrieval.retriever import Retriever

_SETTINGS = Settings(_env_file=None)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _SETTINGS.openai_api_key,
        reason="requires INCIDENTIQ_OPENAI_API_KEY for real semantic embeddings",
    ),
]

KNOWLEDGE_ROOT = Path(__file__).resolve().parent.parent.parent / "knowledge"

TEST_QUESTIONS = [
    ("How do I investigate Kafka consumer lag?", "runbooks/kafka-consumer-lag.md"),
    (
        "What should I check for PostgreSQL connection pool exhaustion?",
        "runbooks/postgres-connection-pool.md",
    ),
    ("A pod is stuck in CrashLoopBackOff, what do I do?", "runbooks/kubernetes-crashloop.md"),
    ("How do I safely roll back a bad deployment?", "runbooks/deployment-rollback.md"),
    ("Redis memory usage is climbing, how do I respond?", "runbooks/redis-memory-pressure.md"),
]


@pytest.fixture(scope="module")
def qdrant_url() -> Iterator[str]:
    with QdrantContainer("qdrant/qdrant:latest") as container:
        yield f"http://{container.rest_host_address}"


@pytest.fixture
async def retriever(qdrant_url: str) -> AsyncIterator[Retriever]:
    vector_store = QdrantVectorStore(AsyncQdrantClient(url=qdrant_url), "retrieval-eval")
    embedder = OpenAIEmbeddingAdapter.from_settings(_SETTINGS)

    loader = MarkdownDocumentLoader(KNOWLEDGE_ROOT)
    chunker = TokenChunker(
        chunk_size=_SETTINGS.chunk_size_tokens, chunk_overlap=_SETTINGS.chunk_overlap_tokens
    )
    await IngestionPipeline(loader, chunker, embedder, vector_store).run()

    yield Retriever(embedder, vector_store, top_k=1)


@pytest.mark.parametrize(("question", "expected_source"), TEST_QUESTIONS)
async def test_top_result_matches_expected_runbook(
    retriever: Retriever, question: str, expected_source: str
) -> None:
    results = await retriever.retrieve(question)

    assert results
    assert results[0].payload["source_path"] == expected_source
