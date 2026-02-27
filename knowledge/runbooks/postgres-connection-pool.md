---
title: PostgreSQL Connection Pool Exhaustion
type: runbook
service: postgres
topic: connection-pool
severity: critical
---

# PostgreSQL Connection Pool Exhaustion

## Symptoms

- Application errors: "too many connections" or connection acquisition timeouts
- HTTP 5xx rate increasing on the affected service
- Request latency increasing sharply (requests queueing for a connection)
- PgBouncer or Postgres connection utilization near 100%

## Possible causes

1. A deployment increased request concurrency (more replicas, more worker threads/processes per pod) without increasing the PgBouncer pool size
2. A slow query holding connections open longer than normal, reducing effective pool throughput
3. A connection leak — code path that acquires a connection but doesn't release it on an error path
4. Another service on the same shared `core-postgres` cluster consuming a disproportionate share of `max_connections`

## Investigation

### Step 1: Check connection utilization

Query current connection count vs. configured pool size, both at the PgBouncer layer and at the Postgres primary (`max_connections`). See `database-topology.md` for pooling architecture.

### Step 2: Check recent deployments

Cross-reference the onset time against recent deploys to the affected service — replica count changes and worker/thread count changes are the most common trigger.

### Step 3: Check for slow queries

Long-running queries hold connections longer, reducing effective pool capacity even without an increase in request volume.

### Step 4: Check for connection leaks

Review error-path code for missing connection release/rollback.

## Remediation

- Roll back the triggering deployment if connection demand outpaced pool sizing
- Increase PgBouncer pool size to match actual concurrency needs (verify headroom on `max_connections` first — the pool is shared across services)
- Kill or optimize long-running queries
- Fix connection leaks in application code

## Escalation

Escalate immediately (SEV1) if the affected service is `order-service`, `payment-service`, or `identity-service` — these are on the critical path for placing and paying for orders.

## Related

- `database-topology.md`
- `postgres-high-cpu.md`
- `INC-001-db-connection-exhaustion.md`
