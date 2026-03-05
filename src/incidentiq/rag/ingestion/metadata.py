from __future__ import annotations

from typing import Any

from incidentiq.domain.ports.document_loader_port import RawDocument


def build_chunk_metadata(
    document: RawDocument, chunk_index: int, total_chunks: int, chunk_text: str
) -> dict[str, Any]:
    return {
        **document.frontmatter,
        "source_path": document.path,
        "chunk_index": chunk_index,
        "total_chunks": total_chunks,
        "text": chunk_text,
    }
