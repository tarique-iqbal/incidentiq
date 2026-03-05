from __future__ import annotations

import uuid

from incidentiq.domain.ports.document_loader_port import DocumentLoaderPort
from incidentiq.domain.ports.embedding_port import EmbeddingPort
from incidentiq.domain.ports.vector_store_port import VectorStorePort
from incidentiq.rag.ingestion.chunker import TokenChunker
from incidentiq.rag.ingestion.metadata import build_chunk_metadata

_ID_NAMESPACE = uuid.UUID("2f0f6b0a-6e8f-4f6e-9f9b-7a6f6a6b6c6d")


def _chunk_id(source_path: str, chunk_index: int) -> str:
    return str(uuid.uuid5(_ID_NAMESPACE, f"{source_path}::{chunk_index}"))


class IngestionPipeline:
    """Loads knowledge documents, chunks, embeds, and indexes them into the vector store."""

    def __init__(
        self,
        loader: DocumentLoaderPort,
        chunker: TokenChunker,
        embedder: EmbeddingPort,
        vector_store: VectorStorePort,
    ) -> None:
        self._loader = loader
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store

    async def run(self) -> int:
        documents = self._loader.load_all()

        ids: list[str] = []
        texts: list[str] = []
        payloads: list[dict[str, object]] = []

        for document in documents:
            chunks = self._chunker.chunk(document.body)
            for index, chunk_text in enumerate(chunks):
                ids.append(_chunk_id(document.path, index))
                texts.append(chunk_text)
                payloads.append(build_chunk_metadata(document, index, len(chunks), chunk_text))

        if not texts:
            return 0

        vectors = await self._embedder.embed(texts)
        await self._vector_store.ensure_collection(dimension=len(vectors[0]))
        await self._vector_store.upsert(ids=ids, vectors=vectors, payloads=payloads)
        return len(texts)
