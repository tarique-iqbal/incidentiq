from __future__ import annotations

from abc import ABC, abstractmethod

from incidentiq.domain.enums import IncidentStatus
from incidentiq.domain.incident import Incident
from incidentiq.domain.value_objects.incident_id import IncidentId


class IncidentRepository(ABC):
    """Port for persisting and retrieving incidents. Implemented by infrastructure adapters."""

    @abstractmethod
    async def save(self, incident: Incident) -> None: ...

    @abstractmethod
    async def get(self, incident_id: IncidentId) -> Incident | None: ...

    @abstractmethod
    async def list_by_status(self, status: IncidentStatus) -> list[Incident]: ...
