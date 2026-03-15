import pytest

from incidentiq.config.settings import Settings
from incidentiq.infrastructure.llm.openai_adapter import OpenAIAdapter

_SETTINGS = Settings(_env_file=None)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _SETTINGS.openai_api_key,
        reason="requires INCIDENTIQ_OPENAI_API_KEY for a live LLM call",
    ),
]


async def test_generate_finding_from_real_llm() -> None:
    adapter = OpenAIAdapter.from_settings(_SETTINGS)

    finding = await adapter.generate_finding(
        "The order-service Postgres connection pool is exhausted at 98% utilization "
        "during peak traffic. Summarize this as a single investigation finding."
    )

    assert finding.description
    assert 0.0 <= finding.confidence.value <= 1.0


async def test_generate_recommendation_from_real_llm() -> None:
    adapter = OpenAIAdapter.from_settings(_SETTINGS)

    recommendation = await adapter.generate_recommendation(
        "The order-service Postgres connection pool is exhausted. Recommend a fix."
    )

    assert recommendation.action
    assert recommendation.rationale


async def test_generate_investigation_report_from_real_llm() -> None:
    adapter = OpenAIAdapter.from_settings(_SETTINGS)

    report = await adapter.generate_investigation_report(
        "Order service is returning 500 errors due to Postgres connection pool exhaustion "
        "under peak load. Write a full investigation report with root cause and a recommendation."
    )

    assert report.summary
    assert report.root_cause
