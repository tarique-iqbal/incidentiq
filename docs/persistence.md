# Persistence

PostgreSQL persistence lives in `infrastructure/persistence/` and uses asyncpg directly,
with no ORM.

## Connection and schema

- `Database` owns an asyncpg connection pool. `connect()` creates it, `disconnect()`
  closes it, and `acquire()` lends a connection. Using `pool` or `acquire()` before
  `connect()` raises `RuntimeError`.
- Each new connection registers a JSON codec for `jsonb`, so Python lists and dicts go in
  and come out without manual conversion.
- `create_schema()` runs idempotent `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT
  EXISTS` statements. There is no migration tool.

```sql
incidents (
    id UUID PRIMARY KEY,
    title TEXT, description TEXT, service TEXT, severity TEXT, status TEXT,
    created_at TIMESTAMPTZ, resolved_at TIMESTAMPTZ
)
investigations (
    id UUID PRIMARY KEY,
    incident_id UUID REFERENCES incidents (id),
    status TEXT,
    evidence JSONB, findings JSONB, recommendation JSONB,
    started_at TIMESTAMPTZ, completed_at TIMESTAMPTZ
)
-- indexes: incidents(status), investigations(incident_id)
```

## Repository behavior

| Repository | Methods | Notes |
|---|---|---|
| `PostgresIncidentRepository` | `save`, `get`, `list_by_status` | `save` is an upsert. On update, `created_at` is kept and every other field is overwritten. Severity is stored as its label (`SEV1`). |
| `PostgresInvestigationRepository` | `save`, `get`, `list_by_incident` | `save` is an upsert. `incident_id` is never changed after insert. Evidence, findings (with their supporting evidence), and the recommendation are stored as JSONB. |

- `get` returns `None` when the ID does not exist.
- Loading a row rebuilds full domain objects, so domain validation runs again on every
  read. A row that breaks an invariant fails to load.
- Saving an investigation whose incident does not exist fails with a foreign-key error.
- `save` writes whatever the object holds. It does not check state transitions;
  the domain object enforces those before it is saved.
- There is no table for `InvestigationReport`, so v1 reports cannot be stored yet.
