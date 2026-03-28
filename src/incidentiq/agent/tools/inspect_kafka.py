from __future__ import annotations

from typing import ClassVar, Protocol

from pydantic import BaseModel, Field

from incidentiq.agent.tools.execution import run_with_timeout
from incidentiq.config.constants import DEFAULT_TOOL_TIMEOUT_SECONDS


class ConsumerGroupLag(BaseModel):
    topic: str
    partition: int
    lag: int


class InspectKafkaArgs(BaseModel):
    consumer_group: str = Field(min_length=1)


class InspectKafkaResult(BaseModel):
    consumer_group: str
    lag_by_partition: list[ConsumerGroupLag]


class KafkaInspectorProtocol(Protocol):
    """Shape a Phase 11 `infrastructure/kafka/consumer.py` implementation must satisfy."""

    async def describe_consumer_group(self, consumer_group: str) -> list[ConsumerGroupLag]: ...


class InspectKafkaTool:
    """Inspects read-only consumer lag for a Kafka consumer group."""

    name: ClassVar[str] = "inspect_kafka"
    description: ClassVar[str] = "Inspect consumer lag for a Kafka consumer group."
    args_schema: ClassVar[type[BaseModel]] = InspectKafkaArgs

    def __init__(
        self,
        client: KafkaInspectorProtocol,
        timeout_seconds: float = DEFAULT_TOOL_TIMEOUT_SECONDS,
    ) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds

    async def run(self, args: InspectKafkaArgs) -> InspectKafkaResult:
        lag_by_partition = await run_with_timeout(
            self.name,
            self._timeout_seconds,
            lambda: self._client.describe_consumer_group(args.consumer_group),
        )
        return InspectKafkaResult(
            consumer_group=args.consumer_group, lag_by_partition=lag_by_partition
        )
