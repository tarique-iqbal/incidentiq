from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from incidentiq.infrastructure.llm.openai_adapter import LLMResponseError, OpenAIAdapter
from incidentiq.infrastructure.llm.structured_output import (
    FindingSchema,
    InvestigationReportSchema,
    RecommendationSchema,
)


def _fake_response(parsed: Any) -> SimpleNamespace:
    message = SimpleNamespace(parsed=parsed)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


class _FakeClient:
    def __init__(self, parsed: Any) -> None:
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(parse=AsyncMock(return_value=_fake_response(parsed)))
        )


async def test_generate_finding_returns_domain_object() -> None:
    schema = FindingSchema(description="Pool exhausted", confidence=0.9)
    client = _FakeClient(schema)
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    finding = await adapter.generate_finding("prompt")

    assert finding.description == "Pool exhausted"
    assert finding.confidence.value == 0.9
    client.chat.completions.parse.assert_awaited_once()
    _, kwargs = client.chat.completions.parse.call_args
    assert kwargs["response_format"] is FindingSchema
    assert kwargs["model"] == "gpt-4o-mini"


async def test_generate_recommendation_returns_domain_object() -> None:
    schema = RecommendationSchema(action="Restart pod", rationale="OOMKilled")
    client = _FakeClient(schema)
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    recommendation = await adapter.generate_recommendation("prompt")

    assert recommendation.action == "Restart pod"
    assert recommendation.requires_approval is True


async def test_generate_investigation_report_returns_domain_object() -> None:
    schema = InvestigationReportSchema(
        summary="s", root_cause="r", findings=[FindingSchema(description="d", confidence=0.5)]
    )
    client = _FakeClient(schema)
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    report = await adapter.generate_investigation_report("prompt")

    assert report.summary == "s"
    assert len(report.findings) == 1


async def test_raises_when_parsed_is_none() -> None:
    client = _FakeClient(None)
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    with pytest.raises(LLMResponseError):
        await adapter.generate_finding("prompt")
