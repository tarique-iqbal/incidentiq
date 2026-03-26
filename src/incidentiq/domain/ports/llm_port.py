from __future__ import annotations

from abc import ABC, abstractmethod

from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation_report import InvestigationReport
from incidentiq.domain.recommendation import Recommendation


class LLMPort(ABC):
    """Port for generating structured domain objects and small judgments from an LLM."""

    @abstractmethod
    async def generate_finding(self, prompt: str) -> Finding: ...

    @abstractmethod
    async def generate_recommendation(self, prompt: str) -> Recommendation: ...

    @abstractmethod
    async def generate_investigation_report(self, prompt: str) -> InvestigationReport: ...

    @abstractmethod
    async def classify(self, prompt: str) -> str:
        """Returns a short free-text label, e.g. an incident category."""

    @abstractmethod
    async def confirm(self, prompt: str) -> bool:
        """Asks the LLM a yes/no question, e.g. whether evidence is sufficient."""
