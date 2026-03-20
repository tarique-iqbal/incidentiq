import asyncio

import pytest
from pydantic import ValidationError

from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError
from incidentiq.agent.tools.inspect_kafka import (
    ConsumerGroupLag,
    InspectKafkaArgs,
    InspectKafkaTool,
)


class _FakeClient:
    def __init__(
        self,
        lag_by_partition: list[ConsumerGroupLag] | None = None,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._lag_by_partition = lag_by_partition or []
        self._error = error
        self._delay = delay

    async def describe_consumer_group(self, consumer_group: str) -> list[ConsumerGroupLag]:
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        return self._lag_by_partition


def test_args_reject_empty_consumer_group() -> None:
    with pytest.raises(ValidationError):
        InspectKafkaArgs(consumer_group="")


async def test_returns_lag_on_success() -> None:
    lag = [ConsumerGroupLag(topic="payment.completed", partition=0, lag=1200)]
    tool = InspectKafkaTool(_FakeClient(lag_by_partition=lag))

    result = await tool.run(InspectKafkaArgs(consumer_group="order-service-payment-consumers"))

    assert result.consumer_group == "order-service-payment-consumers"
    assert result.lag_by_partition == lag


async def test_raises_tool_execution_error_on_client_failure() -> None:
    tool = InspectKafkaTool(_FakeClient(error=RuntimeError("broker unreachable")))

    with pytest.raises(ToolExecutionError):
        await tool.run(InspectKafkaArgs(consumer_group="g"))


async def test_raises_tool_timeout_error_when_client_hangs() -> None:
    tool = InspectKafkaTool(_FakeClient(delay=1.0), timeout_seconds=0.01)

    with pytest.raises(ToolTimeoutError):
        await tool.run(InspectKafkaArgs(consumer_group="g"))
