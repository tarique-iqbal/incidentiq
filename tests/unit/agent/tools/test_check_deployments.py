import asyncio
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from incidentiq.agent.tools.check_deployments import (
    CheckDeploymentsArgs,
    CheckDeploymentsTool,
    DeploymentRecord,
)
from incidentiq.agent.tools.errors import ToolExecutionError, ToolTimeoutError


class _FakeClient:
    def __init__(
        self,
        deployments: list[DeploymentRecord] | None = None,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._deployments = deployments or []
        self._error = error
        self._delay = delay

    async def recent_deployments(self, service: str, limit: int) -> list[DeploymentRecord]:
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        return self._deployments[:limit]


def test_args_reject_empty_service() -> None:
    with pytest.raises(ValidationError):
        CheckDeploymentsArgs(service="")


async def test_returns_deployments_on_success() -> None:
    deployments = [
        DeploymentRecord(version="v1.4.2", deployed_at=datetime.now(UTC), status="succeeded")
    ]
    tool = CheckDeploymentsTool(_FakeClient(deployments=deployments))

    result = await tool.run(CheckDeploymentsArgs(service="order-service"))

    assert result.service == "order-service"
    assert result.deployments == deployments


async def test_raises_tool_execution_error_on_client_failure() -> None:
    tool = CheckDeploymentsTool(_FakeClient(error=RuntimeError("gitops api down")))

    with pytest.raises(ToolExecutionError):
        await tool.run(CheckDeploymentsArgs(service="order-service"))


async def test_raises_tool_timeout_error_when_client_hangs() -> None:
    tool = CheckDeploymentsTool(_FakeClient(delay=1.0), timeout_seconds=0.01)

    with pytest.raises(ToolTimeoutError):
        await tool.run(CheckDeploymentsArgs(service="order-service"))
