from __future__ import annotations

from datetime import datetime
from typing import ClassVar, Protocol

from pydantic import BaseModel, Field

from incidentiq.agent.tools.execution import run_with_timeout
from incidentiq.config.constants import DEFAULT_TOOL_TIMEOUT_SECONDS


class DeploymentRecord(BaseModel):
    version: str
    deployed_at: datetime
    status: str


class CheckDeploymentsArgs(BaseModel):
    service: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=50)


class CheckDeploymentsResult(BaseModel):
    service: str
    deployments: list[DeploymentRecord]


class DeploymentClientProtocol(Protocol):
    """Shape a Phase 11 `infrastructure/deployments/client.py` implementation must satisfy."""

    async def recent_deployments(self, service: str, limit: int) -> list[DeploymentRecord]: ...


class CheckDeploymentsTool:
    """Reads recent deployment history for a service (read-only, no remediation)."""

    name: ClassVar[str] = "check_deployments"
    description: ClassVar[str] = "List recent deployments for a service to spot regressions."
    args_schema: ClassVar[type[BaseModel]] = CheckDeploymentsArgs

    def __init__(
        self,
        client: DeploymentClientProtocol,
        timeout_seconds: float = DEFAULT_TOOL_TIMEOUT_SECONDS,
    ) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds

    async def run(self, args: CheckDeploymentsArgs) -> CheckDeploymentsResult:
        deployments = await run_with_timeout(
            self.name,
            self._timeout_seconds,
            lambda: self._client.recent_deployments(args.service, args.limit),
        )
        return CheckDeploymentsResult(service=args.service, deployments=deployments)
