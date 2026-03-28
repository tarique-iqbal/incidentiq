from __future__ import annotations

from collections.abc import Iterator
from typing import Any, ClassVar, Protocol

from pydantic import BaseModel

from incidentiq.agent.tools.check_deployments import CheckDeploymentsTool, DeploymentClientProtocol
from incidentiq.agent.tools.inspect_kafka import InspectKafkaTool, KafkaInspectorProtocol
from incidentiq.agent.tools.query_prometheus import PrometheusClientProtocol, QueryPrometheusTool
from incidentiq.agent.tools.search_incidents import SearchIncidentsTool
from incidentiq.agent.tools.search_logs import LokiClientProtocol, SearchLogsTool
from incidentiq.agent.tools.search_runbooks import SearchRunbooksTool
from incidentiq.rag.retrieval.retriever import Retriever


class ToolLike(Protocol):
    name: ClassVar[str]
    description: ClassVar[str]
    args_schema: ClassVar[type[BaseModel]]

    async def run(self, args: Any) -> Any: ...


class ToolRegistry:
    """Looks up available agent tools by name."""

    def __init__(self, tools: list[ToolLike]) -> None:
        self._tools = {tool.name: tool for tool in tools}

    def get(self, name: str) -> ToolLike | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools.keys())

    def __iter__(self) -> Iterator[ToolLike]:
        return iter(self._tools.values())


def build_default_registry(
    retriever: Retriever,
    prometheus_client: PrometheusClientProtocol,
    loki_client: LokiClientProtocol,
    kafka_client: KafkaInspectorProtocol,
    deployment_client: DeploymentClientProtocol,
) -> ToolRegistry:
    return ToolRegistry(
        [
            SearchRunbooksTool(retriever),
            SearchIncidentsTool(retriever),
            QueryPrometheusTool(prometheus_client),
            SearchLogsTool(loki_client),
            InspectKafkaTool(kafka_client),
            CheckDeploymentsTool(deployment_client),
        ]
    )
