from __future__ import annotations

from openai import AsyncOpenAI

from incidentiq.config.settings import Settings
from incidentiq.domain.ports.embedding_port import EmbeddingPort


class OpenAIEmbeddingAdapter(EmbeddingPort):
    """Embeds text via the OpenAI embeddings API."""

    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    @classmethod
    def from_settings(cls, settings: Settings) -> OpenAIEmbeddingAdapter:
        return cls(AsyncOpenAI(api_key=settings.openai_api_key), settings.embedding_model)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        response = await self._client.embeddings.create(model=self._model, input=texts)
        return [item.embedding for item in response.data]
