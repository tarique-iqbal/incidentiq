import pytest
import tiktoken

from incidentiq.rag.ingestion.chunker import TokenChunker

_ENCODING = tiktoken.get_encoding("cl100k_base")


def test_rejects_overlap_gte_chunk_size() -> None:
    with pytest.raises(ValueError, match="chunk_overlap must be smaller than chunk_size"):
        TokenChunker(chunk_size=10, chunk_overlap=10)


def test_empty_text_yields_no_chunks() -> None:
    chunker = TokenChunker(chunk_size=10, chunk_overlap=2)
    assert chunker.chunk("   ") == []


def test_short_text_yields_single_chunk() -> None:
    chunker = TokenChunker(chunk_size=50, chunk_overlap=5)
    text = "A short piece of text."
    assert chunker.chunk(text) == [text]


def test_long_text_is_split_into_multiple_chunks_within_budget() -> None:
    chunker = TokenChunker(chunk_size=10, chunk_overlap=2)
    text = " ".join(f"word{i}" for i in range(50))

    chunks = chunker.chunk(text)

    assert len(chunks) > 1
    for chunk in chunks:
        assert len(_ENCODING.encode(chunk)) <= 10


def test_consecutive_chunks_overlap() -> None:
    chunker = TokenChunker(chunk_size=10, chunk_overlap=4)
    text = " ".join(f"word{i}" for i in range(50))

    chunks = chunker.chunk(text)

    first_tail = _ENCODING.encode(chunks[0])[-4:]
    second_head = _ENCODING.encode(chunks[1])[:4]
    assert second_head == first_tail
