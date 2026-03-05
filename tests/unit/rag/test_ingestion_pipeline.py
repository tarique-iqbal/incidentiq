from typing import Any

from incidentiq.domain.ports.document_loader_port import DocumentLoaderPort, RawDocument
from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorSearchResult, VectorStorePort
from incidentiq.rag.ingestion.chunker import TokenChunker
from incidentiq.rag.ingestion.pipeline import IngestionPipeline


class _FakeLoader(DocumentLoaderPort):
    def __init__(self, documents: list[RawDocument]) -> None:
        self._documents = documents

    def load_all(self) -> list[RawDocument]:
        return self._documents


class _FakeEmbedder(EmbeddingPort):
    def __init__(self, dimension: int = 4) -> None:
        self._dimension = dimension
        self.calls: list[list[str]] = []

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[float(i)] * self._dimension for i in range(len(texts))]


class _FakeVectorStore(VectorStorePort):
    def __init__(self) -> None:
        self.ensured_dimension: int | None = None
        self.upserted: tuple[list[str], list[list[float]], list[dict[str, Any]]] | None = None

    async def ensure_collection(self, dimension: int) -> None:
        self.ensured_dimension = dimension

    async def upsert(
        self, ids: list[str], vectors: list[list[float]], payloads: list[dict[str, Any]]
    ) -> None:
        self.upserted = (ids, vectors, payloads)

    async def search(
        self, query_vector: list[float], top_k: int, filters: dict[str, Any] | None = None
    ) -> list[VectorSearchResult]:
        raise NotImplementedError


async def test_pipeline_indexes_all_chunks() -> None:
    documents = [
        RawDocument(path="a.md", frontmatter={"title": "A"}, body="short body"),
        RawDocument(path="b.md", frontmatter={"title": "B"}, body="another short body"),
    ]
    loader = _FakeLoader(documents)
    chunker = TokenChunker(chunk_size=50, chunk_overlap=5)
    embedder = _FakeEmbedder(dimension=4)
    vector_store = _FakeVectorStore()

    pipeline = IngestionPipeline(loader, chunker, embedder, vector_store)
    indexed = await pipeline.run()

    assert indexed == 2
    assert vector_store.ensured_dimension == 4
    assert len(embedder.calls[0]) == 2
    assert vector_store.upserted is not None
    ids, vectors, payloads = vector_store.upserted
    assert len(ids) == 2
    assert len(vectors) == 2
    assert payloads[0]["title"] == "A"
    assert payloads[0]["source_path"] == "a.md"


async def test_pipeline_returns_zero_when_no_documents() -> None:
    pipeline = IngestionPipeline(
        _FakeLoader([]), TokenChunker(50, 5), _FakeEmbedder(), _FakeVectorStore()
    )
    assert await pipeline.run() == 0


async def test_pipeline_ids_are_deterministic_across_runs() -> None:
    documents = [RawDocument(path="a.md", frontmatter={}, body="short body")]

    store1 = _FakeVectorStore()
    store2 = _FakeVectorStore()
    pipeline1 = IngestionPipeline(
        _FakeLoader(documents), TokenChunker(50, 5), _FakeEmbedder(), store1
    )
    pipeline2 = IngestionPipeline(
        _FakeLoader(documents), TokenChunker(50, 5), _FakeEmbedder(), store2
    )

    await pipeline1.run()
    await pipeline2.run()

    assert store1.upserted is not None
    assert store2.upserted is not None
    assert store1.upserted[0] == store2.upserted[0]
