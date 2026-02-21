from __future__ import annotations

from abc import ABC, abstractmethod

from incidentiq.domain.investigation import Investigation, InvestigationId
from incidentiq.domain.value_objects.incident_id import IncidentId


class InvestigationRepository(ABC):
    """Port for persisting and retrieving investigations. Implemented by infrastructure adapters."""

    @abstractmethod
    async def save(self, investigation: Investigation) -> None: ...

    @abstractmethod
    async def get(self, investigation_id: InvestigationId) -> Investigation | None: ...

    @abstractmethod
    async def list_by_incident(self, incident_id: IncidentId) -> list[Investigation]: ...
