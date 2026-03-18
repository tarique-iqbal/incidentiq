import asyncio

import pytest

from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError
from incidentiq.agent.tools.execution import run_with_timeout


async def test_returns_call_result_on_success() -> None:
    async def call() -> int:
        return 42

    assert await run_with_timeout("tool", 1.0, call) == 42


async def test_wraps_unexpected_exceptions_in_tool_execution_error() -> None:
    async def call() -> int:
        raise RuntimeError("boom")

    with pytest.raises(ToolExecutionError, match="tool: boom"):
        await run_with_timeout("tool", 1.0, call)


async def test_wraps_slow_calls_in_tool_timeout_error() -> None:
    async def call() -> int:
        await asyncio.sleep(1.0)
        return 1

    with pytest.raises(ToolTimeoutError):
        await run_with_timeout("tool", 0.01, call)


async def test_does_not_rewrap_existing_tool_execution_error() -> None:
    async def call() -> int:
        raise ToolExecutionError("tool", "already wrapped")

    with pytest.raises(ToolExecutionError, match="already wrapped"):
        await run_with_timeout("tool", 1.0, call)
