from __future__ import annotations

import tiktoken


class TokenChunker:
    """Splits text into overlapping chunks measured in LLM tokens."""

    def __init__(
        self, chunk_size: int, chunk_overlap: int, encoding_name: str = "cl100k_base"
    ) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._encoding = tiktoken.get_encoding(encoding_name)

    def chunk(self, text: str) -> list[str]:
        stripped = text.strip()
        if not stripped:
            return []

        tokens = self._encoding.encode(stripped)
        if len(tokens) <= self._chunk_size:
            return [stripped]

        step = self._chunk_size - self._chunk_overlap
        chunks: list[str] = []
        start = 0
        while start < len(tokens):
            window = tokens[start : start + self._chunk_size]
            chunks.append(self._encoding.decode(window))
            if start + self._chunk_size >= len(tokens):
                break
            start += step
        return chunks
