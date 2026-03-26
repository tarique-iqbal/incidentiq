from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from incidentiq.infrastructure.llm.openai_adapter import (
    LLMResponseError,
    OpenAIAdapter,
    _ConfirmationSchema,
)
from incidentiq.infrastructure.llm.structured_output import (
    FindingSchema,
    InvestigationReportSchema,
    RecommendationSchema,
)


def _fake_response(parsed: Any) -> SimpleNamespace:
    message = SimpleNamespace(parsed=parsed)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


def _fake_create_response(content: str | None) -> SimpleNamespace:
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


class _FakeClient:
    def __init__(self, parsed: Any) -> None:
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(parse=AsyncMock(return_value=_fake_response(parsed)))
        )


class _FakeCreateClient:
    def __init__(self, content: str | None) -> None:
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(return_value=_fake_create_response(content))
            )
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


async def test_classify_returns_stripped_content() -> None:
    client = _FakeCreateClient("  kafka-consumer-lag  ")
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    category = await adapter.classify("prompt")

    assert category == "kafka-consumer-lag"


async def test_classify_raises_when_content_is_none() -> None:
    client = _FakeCreateClient(None)
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    with pytest.raises(LLMResponseError):
        await adapter.classify("prompt")


async def test_confirm_returns_parsed_answer() -> None:
    client = _FakeClient(_ConfirmationSchema(answer=True))
    adapter = OpenAIAdapter(client, model="gpt-4o-mini")  # type: ignore[arg-type]

    assert await adapter.confirm("prompt") is True
