from __future__ import annotations

from datetime import datetime
from typing import Any

from incidentiq.domain.enums import EvidenceSource, InvestigationStatus
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.finding import Finding
from incidentiq.domain.investigation import Investigation, InvestigationId
from incidentiq.domain.ports.investigation_repository import InvestigationRepository
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.infrastructure.persistence.postgres import Database, RowMapping


def _evidence_to_dict(evidence: Evidence) -> dict[str, Any]:
    return {
        "source": evidence.source.value,
        "summary": evidence.summary,
        "content": evidence.content,
        "collected_at": evidence.collected_at.isoformat(),
    }


def _dict_to_evidence(data: RowMapping) -> Evidence:
    return Evidence(
        source=EvidenceSource(data["source"]),
        summary=data["summary"],
        content=data["content"],
        collected_at=datetime.fromisoformat(data["collected_at"]),
    )


def _finding_to_dict(finding: Finding) -> dict[str, Any]:
    return {
        "description": finding.description,
        "confidence": finding.confidence.value,
        "supporting_evidence": [_evidence_to_dict(e) for e in finding.supporting_evidence],
    }


def _dict_to_finding(data: RowMapping) -> Finding:
    return Finding(
        description=data["description"],
        confidence=Confidence(data["confidence"]),
        supporting_evidence=tuple(
            _dict_to_evidence(e) for e in data["supporting_evidence"]
        ),
    )


def _recommendation_to_dict(recommendation: Recommendation) -> dict[str, Any]:
    return {
        "action": recommendation.action,
        "rationale": recommendation.rationale,
        "requires_approval": recommendation.requires_approval,
    }


def _dict_to_recommendation(data: RowMapping) -> Recommendation:
    return Recommendation(
        action=data["action"],
        rationale=data["rationale"],
        requires_approval=data["requires_approval"],
    )


def _row_to_investigation(row: RowMapping) -> Investigation:
    recommendation_data = row["recommendation"]
    return Investigation(
        id=InvestigationId(row["id"]),
        incident_id=IncidentId(row["incident_id"]),
        status=InvestigationStatus(row["status"]),
        evidence=[_dict_to_evidence(e) for e in row["evidence"]],
        findings=[_dict_to_finding(f) for f in row["findings"]],
        recommendation=(
            _dict_to_recommendation(recommendation_data)
            if recommendation_data is not None
            else None
        ),
        started_at=row["started_at"],
        completed_at=row["completed_at"],
    )


class PostgresInvestigationRepository(InvestigationRepository):
    def __init__(self, database: Database) -> None:
        self._database = database

    async def save(self, investigation: Investigation) -> None:
        async with self._database.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO investigations
                    (id, incident_id, status, evidence, findings, recommendation,
                     started_at, completed_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (id) DO UPDATE SET
                    status = EXCLUDED.status,
                    evidence = EXCLUDED.evidence,
                    findings = EXCLUDED.findings,
                    recommendation = EXCLUDED.recommendation,
                    started_at = EXCLUDED.started_at,
                    completed_at = EXCLUDED.completed_at
                """,
                investigation.id.value,
                investigation.incident_id.value,
                investigation.status.value,
                [_evidence_to_dict(e) for e in investigation.evidence],
                [_finding_to_dict(f) for f in investigation.findings],
                (
                    _recommendation_to_dict(investigation.recommendation)
                    if investigation.recommendation is not None
                    else None
                ),
                investigation.started_at,
                investigation.completed_at,
            )

    async def get(self, investigation_id: InvestigationId) -> Investigation | None:
        async with self._database.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM investigations WHERE id = $1", investigation_id.value
            )
        return _row_to_investigation(row) if row is not None else None

    async def list_by_incident(self, incident_id: IncidentId) -> list[Investigation]:
        async with self._database.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM investigations WHERE incident_id = $1", incident_id.value
            )
        return [_row_to_investigation(row) for row in rows]
