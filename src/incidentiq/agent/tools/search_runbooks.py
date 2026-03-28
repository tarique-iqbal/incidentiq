from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, Field

from incidentiq.rag.retrieval.filters import RetrievalFilters
from incidentiq.rag.retrieval.retriever import Retriever


class SearchRunbooksArgs(BaseModel):
    query: str = Field(min_length=1)
    service: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)


class RunbookMatch(BaseModel):
    source_path: str
    title: str
    text: str
    score: float


class SearchRunbooksResult(BaseModel):
    matches: list[RunbookMatch]


class SearchRunbooksTool:
    """Searches operational runbooks for step-by-step remediation guidance."""

    name: ClassVar[str] = "search_runbooks"
    description: ClassVar[str] = (
        "Search operational runbooks for step-by-step remediation guidance on a given problem."
    )
    args_schema: ClassVar[type[BaseModel]] = SearchRunbooksArgs

    def __init__(self, retriever: Retriever) -> None:
        self._retriever = retriever

    async def run(self, args: SearchRunbooksArgs) -> SearchRunbooksResult:
        filters = RetrievalFilters(type="runbook", service=args.service)
        results = await self._retriever.retrieve(args.query, filters=filters, top_k=args.top_k)
        matches = [
            RunbookMatch(
                source_path=str(result.payload.get("source_path", "")),
                title=str(result.payload.get("title", "")),
                text=str(result.payload.get("text", "")),
                score=result.score,
            )
            for result in results
        ]
        return SearchRunbooksResult(matches=matches)
