from __future__ import annotations

from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from incidentiq.config.settings import Settings
from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.ports.llm_port import LLMPort
from incidentiq.domain.recommendation import Recommendation
from incidentiq.infrastructure.llm.model_factory import build_openai_client
from incidentiq.infrastructure.llm.structured_output import (
    FindingSchema,
    InvestigationReportSchema,
    RecommendationSchema,
)

_SchemaT = TypeVar("_SchemaT", bound=BaseModel)


class _ConfirmationSchema(BaseModel):
    answer: bool


class LLMResponseError(Exception):
    """Raised when the LLM does not return a parseable structured response."""


class OpenAIAdapter(LLMPort):
    """Generates structured domain objects via the OpenAI chat completions API."""

    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    @classmethod
    def from_settings(cls, settings: Settings) -> OpenAIAdapter:
        return cls(build_openai_client(settings), settings.llm_model)

    async def generate_finding(self, prompt: str) -> Finding:
        return (await self._parse(prompt, FindingSchema)).to_domain()

    async def generate_recommendation(self, prompt: str) -> Recommendation:
        return (await self._parse(prompt, RecommendationSchema)).to_domain()

    async def generate_investigation_report(self, prompt: str) -> InvestigationReport:
        return (await self._parse(prompt, InvestigationReportSchema)).to_domain()

    async def classify(self, prompt: str) -> str:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.choices[0].message.content
        if content is None:
            raise LLMResponseError("OpenAI response did not include any content")
        return content.strip()

    async def confirm(self, prompt: str) -> bool:
        return (await self._parse(prompt, _ConfirmationSchema)).answer

    async def _parse(self, prompt: str, schema_type: type[_SchemaT]) -> _SchemaT:
        response = await self._client.chat.completions.parse(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            response_format=schema_type,
        )
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise LLMResponseError("OpenAI response did not include parsed structured output")
        return parsed
