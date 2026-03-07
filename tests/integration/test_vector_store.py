import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from testcontainers.community.qdrant import QdrantContainer

from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.infrastructure.vector_store.qdrant import QdrantVectorStore
from incidentiq.rag.ingestion.chunker import TokenChunker
from incidentiq.rag.ingestion.loader import MarkdownDocumentLoader
from incidentiq.rag.ingestion.pipeline import IngestionPipeline

pytestmark = pytest.mark.integration

_DIMENSION = 8


class _DeterministicEmbedder(EmbeddingPort):
    """Hashes text into a fixed-size vector deterministically — no network/API key needed."""

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    @staticmethod
    def _vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [b / 255 for b in digest[:_DIMENSION]]


@pytest.fixture(scope="module")
def vector_store() -> Iterator[QdrantVectorStore]:
    with QdrantContainer("qdrant/qdrant:latest") as container:
        client = container.get_async_client()
        yield QdrantVectorStore(client, collection_name="test-knowledge")


@pytest.fixture
def knowledge_dir(tmp_path: Path) -> Path:
    (tmp_path / "runbooks").mkdir()
    (tmp_path / "runbooks" / "kafka-consumer-lag.md").write_text(
        "---\n"
        "title: Kafka Consumer Lag\n"
        "type: runbook\n"
        "service: kafka\n"
        "---\n"
        "Consumer lag investigation steps.\n"
    )
    (tmp_path / "runbooks" / "long-doc.md").write_text(
        "---\ntitle: Long Doc\ntype: runbook\nservice: platform\n---\n"
        + " ".join(f"paragraph{i} about incident response" for i in range(300))
    )
    return tmp_path


async def test_ingestion_pipeline_indexes_and_is_searchable(
    vector_store: QdrantVectorStore, knowledge_dir: Path
) -> None:
    loader = MarkdownDocumentLoader(knowledge_dir)
    chunker = TokenChunker(chunk_size=50, chunk_overlap=10)
    embedder = _DeterministicEmbedder()
    pipeline = IngestionPipeline(loader, chunker, embedder, vector_store)

    indexed_count = await pipeline.run()
    assert indexed_count > 2  # long-doc.md must have split into multiple chunks

    query_text = "Consumer lag investigation steps."
    query_vector = (await embedder.embed([query_text]))[0]

    results = await vector_store.search(query_vector, top_k=1)

    assert len(results) == 1
    top = results[0]
    assert top.score == pytest.approx(1.0, abs=1e-3)
    assert top.payload["title"] == "Kafka Consumer Lag"
    assert top.payload["service"] == "kafka"
    assert top.payload["source_path"] == "runbooks/kafka-consumer-lag.md"
    assert top.payload["chunk_index"] == 0
    assert top.payload["total_chunks"] == 1


async def test_long_document_chunks_respect_size_and_overlap(
    vector_store: QdrantVectorStore, knowledge_dir: Path
) -> None:
    loader = MarkdownDocumentLoader(knowledge_dir)
    chunker = TokenChunker(chunk_size=50, chunk_overlap=10)
    embedder = _DeterministicEmbedder()

    documents = {d.path: d for d in loader.load_all()}
    long_doc = documents["runbooks/long-doc.md"]
    chunks = chunker.chunk(long_doc.body)

    assert len(chunks) > 1

    await IngestionPipeline(loader, chunker, embedder, vector_store).run()

    query_vector = (await embedder.embed([chunks[0]]))[0]
    results = await vector_store.search(
        query_vector, top_k=1, filters={"source_path": "runbooks/long-doc.md"}
    )

    assert len(results) == 1
    assert results[0].payload["source_path"] == "runbooks/long-doc.md"
    assert results[0].payload["total_chunks"] == len(chunks)
