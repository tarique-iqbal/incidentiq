from collections.abc import AsyncIterator, Iterator

import pytest
from testcontainers.community.postgres import PostgresContainer

from incidentiq.domain.enums import EvidenceSource, IncidentStatus
from incidentiq.domain.evidence import Evidence
from incidentiq.domain.finding import Finding
from incidentiq.domain.incident import Incident
from incidentiq.domain.investigation import Investigation, InvestigationId
from incidentiq.domain.recommendation import Recommendation
from incidentiq.domain.value_objects.confidence import Confidence
from incidentiq.domain.value_objects.incident_id import IncidentId
from incidentiq.domain.value_objects.service_name import ServiceName
from incidentiq.domain.value_objects.severity import Severity
from incidentiq.infrastructure.persistence.incident_repository import PostgresIncidentRepository
from incidentiq.infrastructure.persistence.investigation_repository import (
    PostgresInvestigationRepository,
)
from incidentiq.infrastructure.persistence.postgres import Database

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def postgres_dsn() -> Iterator[str]:
    with PostgresContainer(
        "postgres:16-alpine",
        username="incidentiq",
        password="incidentiq",
        dbname="incidentiq",
    ) as container:
        yield container.get_connection_url(driver=None)


@pytest.fixture
async def database(postgres_dsn: str) -> AsyncIterator[Database]:
    db = Database(postgres_dsn)
    await db.connect()
    await db.create_schema()
    try:
        yield db
    finally:
        async with db.acquire() as conn:
            await conn.execute("TRUNCATE investigations, incidents CASCADE")
        await db.disconnect()


def _make_incident() -> Incident:
    return Incident(
        id=IncidentId.generate(),
        title="Order service returning 500s",
        description="Elevated error rate on order-service",
        service=ServiceName("order-service"),
        severity=Severity.from_label("sev2"),
    )


async def test_create_and_retrieve_incident(database: Database) -> None:
    repository = PostgresIncidentRepository(database)
    incident = _make_incident()

    await repository.save(incident)
    fetched = await repository.get(incident.id)

    assert fetched is not None
    assert fetched.id == incident.id
    assert fetched.title == incident.title
    assert fetched.status is IncidentStatus.OPEN


async def test_get_missing_incident_returns_none(database: Database) -> None:
    repository = PostgresIncidentRepository(database)
    assert await repository.get(IncidentId.generate()) is None


async def test_list_by_status_filters_correctly(database: Database) -> None:
    repository = PostgresIncidentRepository(database)
    open_incident = _make_incident()
    closed_incident = _make_incident()
    closed_incident.close()

    await repository.save(open_incident)
    await repository.save(closed_incident)

    open_incidents = await repository.list_by_status(IncidentStatus.OPEN)
    closed_incidents = await repository.list_by_status(IncidentStatus.CLOSED)

    assert [i.id for i in open_incidents] == [open_incident.id]
    assert [i.id for i in closed_incidents] == [closed_incident.id]


async def test_create_and_update_investigation(database: Database) -> None:
    incident_repository = PostgresIncidentRepository(database)
    investigation_repository = PostgresInvestigationRepository(database)

    incident = _make_incident()
    await incident_repository.save(incident)

    investigation = Investigation(id=InvestigationId.generate(), incident_id=incident.id)
    await investigation_repository.save(investigation)

    investigation.start()
    investigation.add_evidence(
        Evidence(source=EvidenceSource.METRICS, summary="CPU spike", content="cpu=0.97")
    )
    investigation.add_finding(
        Finding(description="Connection pool exhausted", confidence=Confidence(0.9))
    )
    investigation.complete(
        Recommendation(action="Scale pool", rationale="Pool size too small under load")
    )
    await investigation_repository.save(investigation)

    fetched = await investigation_repository.get(investigation.id)

    assert fetched is not None
    assert fetched.incident_id == incident.id
    assert len(fetched.evidence) == 1
    assert len(fetched.findings) == 1
    assert fetched.recommendation is not None
    assert fetched.recommendation.action == "Scale pool"
    assert fetched.completed_at is not None


async def test_list_by_incident_returns_all_investigations(database: Database) -> None:
    incident_repository = PostgresIncidentRepository(database)
    investigation_repository = PostgresInvestigationRepository(database)

    incident = _make_incident()
    await incident_repository.save(incident)

    first = Investigation(id=InvestigationId.generate(), incident_id=incident.id)
    second = Investigation(id=InvestigationId.generate(), incident_id=incident.id)
    await investigation_repository.save(first)
    await investigation_repository.save(second)

    investigations = await investigation_repository.list_by_incident(incident.id)

    assert {i.id for i in investigations} == {first.id, second.id}


async def test_save_investigation_without_incident_raises(database: Database) -> None:
    investigation_repository = PostgresInvestigationRepository(database)
    orphan = Investigation(id=InvestigationId.generate(), incident_id=IncidentId.generate())

    with pytest.raises(Exception, match="violates foreign key constraint"):
        await investigation_repository.save(orphan)
