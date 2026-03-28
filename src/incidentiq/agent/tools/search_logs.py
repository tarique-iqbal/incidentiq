from __future__ import annotations

from datetime import datetime
from typing import ClassVar, Protocol

from pydantic import BaseModel, Field

from incidentiq.agent.tools.execution import run_with_timeout
from incidentiq.config.constants import DEFAULT_TOOL_TIMEOUT_SECONDS


class LogEntry(BaseModel):
    timestamp: datetime
    message: str
    labels: dict[str, str] = Field(default_factory=dict)


class SearchLogsArgs(BaseModel):
    logql: str = Field(min_length=1)
    limit: int = Field(default=50, ge=1, le=500)


class SearchLogsResult(BaseModel):
    entries: list[LogEntry]


class LokiClientProtocol(Protocol):
    """Shape a Phase 11 `infrastructure/loki/client.py` implementation must satisfy."""

    async def query(self, logql: str, limit: int) -> list[LogEntry]: ...


class SearchLogsTool:
    """Runs a read-only LogQL query against the log backend."""

    name: ClassVar[str] = "search_logs"
    description: ClassVar[str] = "Search application logs using a LogQL query."
    args_schema: ClassVar[type[BaseModel]] = SearchLogsArgs

    def __init__(
        self,
        client: LokiClientProtocol,
        timeout_seconds: float = DEFAULT_TOOL_TIMEOUT_SECONDS,
    ) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds

    async def run(self, args: SearchLogsArgs) -> SearchLogsResult:
        entries = await run_with_timeout(
            self.name,
            self._timeout_seconds,
            lambda: self._client.query(args.logql, args.limit),
        )
        return SearchLogsResult(entries=entries)
