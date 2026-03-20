import asyncio

import pytest
from pydantic import ValidationError

from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError
from incidentiq.agent.tools.query_prometheus import (
    PrometheusSample,
    QueryPrometheusArgs,
    QueryPrometheusTool,
)


class _FakeClient:
    def __init__(
        self,
        samples: list[PrometheusSample] | None = None,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._samples = samples or []
        self._error = error
        self._delay = delay

    async def instant_query(self, promql: str) -> list[PrometheusSample]:
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        return self._samples


def test_args_reject_empty_promql() -> None:
    with pytest.raises(ValidationError):
        QueryPrometheusArgs(promql="")


async def test_returns_samples_on_success() -> None:
    samples = [PrometheusSample(labels={"service": "order-service"}, value=0.97)]
    tool = QueryPrometheusTool(_FakeClient(samples=samples))

    result = await tool.run(QueryPrometheusArgs(promql="up"))

    assert result.samples == samples


async def test_raises_tool_execution_error_on_client_failure() -> None:
    tool = QueryPrometheusTool(_FakeClient(error=RuntimeError("connection refused")))

    with pytest.raises(ToolExecutionError):
        await tool.run(QueryPrometheusArgs(promql="up"))


async def test_raises_tool_timeout_error_when_client_hangs() -> None:
    tool = QueryPrometheusTool(_FakeClient(delay=1.0), timeout_seconds=0.01)

    with pytest.raises(ToolTimeoutError):
        await tool.run(QueryPrometheusArgs(promql="up"))
