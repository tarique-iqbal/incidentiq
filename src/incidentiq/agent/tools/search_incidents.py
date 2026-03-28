from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, Field

from incidentiq.rag.retrieval.filters import RetrievalFilters
from incidentiq.rag.retrieval.retriever import Retriever


class SearchIncidentsArgs(BaseModel):
    query: str = Field(min_length=1)
    service: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)


class IncidentMatch(BaseModel):
    source_path: str
    title: str
    text: str
    score: float
    severity: str | None = None
    status: str | None = None


class SearchIncidentsResult(BaseModel):
    matches: list[IncidentMatch]


class SearchIncidentsTool:
    """Searches historical incident postmortems for similar past problems and their resolutions."""

    name: ClassVar[str] = "search_incidents"
    description: ClassVar[str] = (
        "Search historical incident postmortems for similar past problems and how they resolved."
    )
    args_schema: ClassVar[type[BaseModel]] = SearchIncidentsArgs

    def __init__(self, retriever: Retriever) -> None:
        self._retriever = retriever

    async def run(self, args: SearchIncidentsArgs) -> SearchIncidentsResult:
        filters = RetrievalFilters(type="incident", service=args.service)
        results = await self._retriever.retrieve(args.query, filters=filters, top_k=args.top_k)
        matches = [
            IncidentMatch(
                source_path=str(result.payload.get("source_path", "")),
                title=str(result.payload.get("title", "")),
                text=str(result.payload.get("text", "")),
                score=result.score,
                severity=result.payload.get("severity"),
                status=result.payload.get("status"),
            )
            for result in results
        ]
        return SearchIncidentsResult(matches=matches)
