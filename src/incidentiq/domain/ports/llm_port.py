from __future__ import annotations

from abc import ABC, abstractmethod

from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.recommendation import Recommendation


class LLMPort(ABC):
    """Port for generating structured domain objects from an LLM."""

    @abstractmethod
    async def generate_finding(self, prompt: str) -> Finding: ...

    @abstractmethod
    async def generate_recommendation(self, prompt: str) -> Recommendation: ...

    @abstractmethod
    async def generate_investigation_report(self, prompt: str) -> InvestigationReport: ...
