from __future__ import annotations

from incidentiq.domain.enums import IncidentStatus
from incidentiq.domain.incident import Incident
from incidentiq.domain.ports.incident_repository import IncidentRepository
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity
from incidentiq.infrastructure.persistence.postgres import Database, RowMapping


def _row_to_incident(row: RowMapping) -> Incident:
    return Incident(
        id=IncidentId(row["id"]),
        title=row["title"],
        description=row["description"],
        service=ServiceName(row["service"]),
        severity=Severity.from_label(row["severity"]),
        status=IncidentStatus(row["status"]),
        created_at=row["created_at"],
        resolved_at=row["resolved_at"],
    )


class PostgresIncidentRepository(IncidentRepository):
    def __init__(self, database: Database) -> None:
        self._database = database

    async def save(self, incident: Incident) -> None:
        async with self._database.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO incidents
                    (id, title, description, service, severity, status, created_at, resolved_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (id) DO UPDATE SET
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    service = EXCLUDED.service,
                    severity = EXCLUDED.severity,
                    status = EXCLUDED.status,
                    resolved_at = EXCLUDED.resolved_at
                """,
                incident.id.value,
                incident.title,
                incident.description,
                str(incident.service),
                incident.severity.label,
                incident.status.value,
                incident.created_at,
                incident.resolved_at,
            )

    async def get(self, incident_id: IncidentId) -> Incident | None:
        async with self._database.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM incidents WHERE id = $1", incident_id.value
            )
        return _row_to_incident(row) if row is not None else None

    async def list_by_status(self, status: IncidentStatus) -> list[Incident]:
        async with self._database.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM incidents WHERE status = $1", status.value
            )
        return [_row_to_incident(row) for row in rows]
