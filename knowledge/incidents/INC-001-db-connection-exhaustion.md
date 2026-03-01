---
title: "INC-001: Order Service Database Connection Exhaustion"
type: incident
service: order-service
topic: postgres-connection-pool
severity: SEV1
date: 2026-07-14
status: resolved
---

# INC-001: Order Service Database Connection Exhaustion

## Date

2026-07-14

## Severity

SEV1

## Affected service

`order-service`

## Symptoms

- HTTP 500 rate on `order-service` increased from ~0.1% to ~18%
- Order creation latency increased from ~120ms to ~2.8s p95
- Kafka consumer lag on `order-service-payment-consumers` increased simultaneously
- `orders_db` connection utilization reached 100% of the PgBouncer pool

## Timeline

- **14:02** — Deployment of `order-service` v1.8.2 completes rollout, raising per-pod worker concurrency from 4 to 12 to reduce request queueing under load
- **14:06** — `orders_db` connection utilization begins climbing
- **14:11** — Connection utilization reaches 100%; new requests begin timing out waiting for a connection
- **14:12** — Error rate alert fires
- **14:18** — On-call confirms connection pool exhaustion via `database-topology.md` runbook procedure
- **14:24** — Deployment rolled back to v1.8.1
- **14:31** — Connection utilization returns to baseline; error rate and latency recover

## Root cause

The v1.8.2 deployment increased per-pod worker concurrency (4 → 12) to address unrelated request-queueing complaints, without a corresponding increase to the PgBouncer pool size. At 6 baseline replicas, this raised peak concurrent connection demand from ~24 to ~72 against a configured pool size of 20 per pod (well within limits before, but the *effective* demand per pod rose 3x, exceeding available headroom on the shared `core-postgres` primary).

## Resolution

The deployment was rolled back to v1.8.1. The PgBouncer pool size was subsequently increased and the worker-concurrency change was reintroduced in a later, properly-sized deployment.

## Evidence used during investigation

1. PostgreSQL connection utilization reached 100% of pool capacity
2. Order-service latency increased from 120ms → 2.8s
3. Kafka consumer lag on `order-service-payment-consumers` increased at the same time (order-service couldn't acquire connections to persist payment outcomes)
4. The most recent deployment (v1.8.2) changed worker concurrency without changing pool configuration

## Lessons learned

- Connection pool utilization should be monitored and alerted on independently of error rate, so this class of issue is caught before it becomes customer-visible.
- Any deployment that changes per-pod concurrency (worker count, thread count) must be reviewed against downstream connection pool capacity.

## Related

- `postgres-connection-pool.md`
- `database-topology.md`
- `order-service.md`
