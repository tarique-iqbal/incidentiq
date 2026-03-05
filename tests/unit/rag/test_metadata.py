from incidentiq.domain.ports.document_loader_port import RawDocument
from incidentiq.rag.ingestion.metadata import build_chunk_metadata


def test_build_chunk_metadata_merges_frontmatter_and_chunk_info() -> None:
    document = RawDocument(
        path="runbooks/kafka-consumer-lag.md",
        frontmatter={"title": "Kafka Consumer Lag", "type": "runbook", "service": "kafka"},
        body="full body text",
    )

    metadata = build_chunk_metadata(
        document, chunk_index=1, total_chunks=3, chunk_text="chunk text"
    )

    assert metadata["title"] == "Kafka Consumer Lag"
    assert metadata["service"] == "kafka"
    assert metadata["source_path"] == "runbooks/kafka-consumer-lag.md"
    assert metadata["chunk_index"] == 1
    assert metadata["total_chunks"] == 3
    assert metadata["text"] == "chunk text"


def test_build_chunk_metadata_does_not_mutate_frontmatter() -> None:
    frontmatter = {"title": "T"}
    document = RawDocument(path="p.md", frontmatter=frontmatter, body="b")

    build_chunk_metadata(document, 0, 1, "b")

    assert frontmatter == {"title": "T"}
