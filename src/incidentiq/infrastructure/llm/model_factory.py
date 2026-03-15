from __future__ import annotations

from openai import AsyncOpenAI

from incidentiq.config.settings import Settings


def build_openai_client(settings: Settings) -> AsyncOpenAI:
    return AsyncOpenAI(api_key=settings.openai_api_key)
