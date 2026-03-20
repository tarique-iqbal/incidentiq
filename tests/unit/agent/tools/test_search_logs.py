import asyncio
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError
from incidentiq.agent.tools.search_logs import LogEntry, SearchLogsArgs, SearchLogsTool


class _FakeClient:
    def __init__(
        self,
        entries: list[LogEntry] | None = None,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._entries = entries or []
        self._error = error
        self._delay = delay

    async def query(self, logql: str, limit: int) -> list[LogEntry]:
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        return self._entries[:limit]


def test_args_reject_empty_logql() -> None:
    with pytest.raises(ValidationError):
        SearchLogsArgs(logql="")


async def test_returns_entries_on_success() -> None:
    entries = [LogEntry(timestamp=datetime.now(UTC), message="500 error", labels={})]
    tool = SearchLogsTool(_FakeClient(entries=entries))

    result = await tool.run(SearchLogsArgs(logql='{service="order-service"}'))

    assert result.entries == entries


async def test_raises_tool_execution_error_on_client_failure() -> None:
    tool = SearchLogsTool(_FakeClient(error=RuntimeError("loki unavailable")))

    with pytest.raises(ToolExecutionError):
        await tool.run(SearchLogsArgs(logql="{}"))


async def test_raises_tool_timeout_error_when_client_hangs() -> None:
    tool = SearchLogsTool(_FakeClient(delay=1.0), timeout_seconds=0.01)

    with pytest.raises(ToolTimeoutError):
        await tool.run(SearchLogsArgs(logql="{}"))
