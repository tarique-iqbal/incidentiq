from __future__ import annotations

from typing import ClassVar, Protocol

from pydantic import BaseModel, Field

from incidentiq.agent.tools.execution import run_with_timeout
from incidentiq.config.constants import DEFAULT_TOOL_TIMEOUT_SECONDS


class PrometheusSample(BaseModel):
    labels: dict[str, str]
    value: float


class QueryPrometheusArgs(BaseModel):
    promql: str = Field(min_length=1)


class QueryPrometheusResult(BaseModel):
    samples: list[PrometheusSample]


class PrometheusClientProtocol(Protocol):
    """Shape a Phase 11 `infrastructure/prometheus/client.py` implementation must satisfy."""

    async def instant_query(self, promql: str) -> list[PrometheusSample]: ...


class QueryPrometheusTool:
    """Runs a read-only PromQL instant query against the metrics backend."""

    name: ClassVar[str] = "query_prometheus"
    description: ClassVar[str] = "Run a PromQL instant query against the metrics backend."
    args_schema: ClassVar[type[BaseModel]] = QueryPrometheusArgs

    def __init__(
        self,
        client: PrometheusClientProtocol,
        timeout_seconds: float = DEFAULT_TOOL_TIMEOUT_SECONDS,
    ) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds

    async def run(self, args: QueryPrometheusArgs) -> QueryPrometheusResult:
        samples = await run_with_timeout(
            self.name,
            self._timeout_seconds,
            lambda: self._client.instant_query(args.promql),
        )
        return QueryPrometheusResult(samples=samples)
