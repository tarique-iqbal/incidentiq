from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError


async def run_with_timeout[T](
    tool_name: str, timeout_seconds: float, call: Callable[[], Awaitable[T]]
) -> T:
    """Runs a tool's infrastructure call, converting timeouts/failures into tool errors."""
    try:
        async with asyncio.timeout(timeout_seconds):
            return await call()
    except TimeoutError as exc:
        raise ToolTimeoutError(tool_name, f"timed out after {timeout_seconds}s") from exc
    except ToolExecutionError:
        raise
    except Exception as exc:
        raise ToolExecutionError(tool_name, str(exc)) from exc
