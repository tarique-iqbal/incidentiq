from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from qdrant_client import AsyncQdrantClient
from testcontainers.community.qdrant import QdrantContainer

from incidentiq.agent.graph.graph import build_investigation_graph
from incidentiq.agent.graph.state import initial_state
from incidentiq.config.settings import Settings
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity
from incidentiq.infrastructure.embeddings.embedding_adapter import OpenAIEmbeddingAdapter
from incidentiq.infrastructure.llm.openai_adapter import OpenAIAdapter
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
        reason="requires INCIDENTIQ_OPENAI_API_KEY for a live LLM/embedding call",
    ),
]

KNOWLEDGE_ROOT = Path(__file__).resolve().parent.parent.parent / "knowledge"

SCENARIOS = [
    (
        "kafka-lag",
        "order-service",
        "sev2",
        "Order service Kafka consumer lag",
        "The order-service-payment-consumers group is falling behind on payment.completed "
        "and payment.failed with lag climbing steadily for the last 20 minutes.",
    ),
    (
        "db-exhaustion",
        "order-service",
        "sev1",
        "Order service database connection pool exhausted",
        "order-service is returning 500 errors; the Postgres connection pool for the "
        "order-service logical database is at 100% utilization with connections timing out.",
    ),
    (
        "redis-oom",
        "notification-service",
        "sev2",
        "Shared Redis cluster memory exhaustion",
        "The shared Redis cluster used for notification dedup is hitting maxmemory and "
        "evicting keys, causing duplicate notifications to be sent to users.",
    ),
    (
        "k8s-crashloop",
        "payment-service",
        "sev1",
        "Payment service CrashLoopBackOff after secret rotation",
        "payment-service pods are stuck in CrashLoopBackOff after a Kubernetes secret "
        "rotation; container logs show a failure to authenticate with the payment gateway.",
    ),
    (
        "unknown-incident",
        "identity-service",
        "sev3",
        "Intermittent slow login for a small subset of users",
        "A handful of users report login taking 10+ seconds intermittently; no obvious "
        "pattern in service, region, or time of day has been identified yet.",
    ),
]


@pytest.fixture(scope="module")
def qdrant_url() -> Iterator[str]:
    with QdrantContainer("qdrant/qdrant:latest") as container:
        yield f"http://{container.rest_host_address}"


@pytest.fixture
async def retriever(qdrant_url: str) -> AsyncIterator[Retriever]:
    vector_store = QdrantVectorStore(AsyncQdrantClient(url=qdrant_url), "agent-graph-eval")
    embedder = OpenAIEmbeddingAdapter.from_settings(_SETTINGS)

    loader = MarkdownDocumentLoader(KNOWLEDGE_ROOT)
    chunker = TokenChunker(
        chunk_size=_SETTINGS.chunk_size_tokens, chunk_overlap=_SETTINGS.chunk_overlap_tokens
    )
    await IngestionPipeline(loader, chunker, embedder, vector_store).run()

    yield Retriever(embedder, vector_store, top_k=5)


@pytest.mark.parametrize(("scenario_id", "service", "severity", "title", "description"), SCENARIOS)
async def test_investigation_graph_produces_a_grounded_report(
    retriever: Retriever,
    scenario_id: str,
    service: str,
    severity: str,
    title: str,
    description: str,
) -> None:
    incident = Incident(
        id=IncidentId.generate(),
        title=title,
        description=description,
        service=ServiceName(service),
        severity=Severity.from_label(severity),
    )
    llm = OpenAIAdapter.from_settings(_SETTINGS)
    graph = build_investigation_graph(retriever, llm)

    final_state = await graph.ainvoke(initial_state(incident))

    assert final_state["retrieved_context"], f"{scenario_id}: expected retrieved context"
    assert final_state["findings"], f"{scenario_id}: expected at least one finding"
    report = final_state["report"]
    assert report is not None, f"{scenario_id}: expected a report"
    assert report.summary
    assert report.root_cause
