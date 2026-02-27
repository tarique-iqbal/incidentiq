---
title: Database Topology
type: architecture
service: postgres
topic: topology
---

# Database Topology

## Cluster

`core-postgres`: one primary + 2 read replicas, PostgreSQL 15. Shared cluster; each service owns its own logical database and credentials.

| Database | Owning service |
|---|---|
| `orders_db` | order-service |
| `payments_db` | payment-service |
| `restaurants_db` | restaurant-service |
| `identity_db` | identity-service |

`notification-service` is stateless and does not own a database.

## Connection pooling

Every service connects through a **PgBouncer** sidecar in transaction-pooling mode. Default pool size is 20 server-side connections per pod. Application-level pool (per pod) is typically 10–15 client connections into PgBouncer.

```
Service pod
   │
   ▼
PgBouncer sidecar (transaction pooling, pool_size=20)
   │
   ▼
core-postgres primary (writes) / read replica (reads, where used)
```

## Cross-service data access rule

No service queries another service's database directly, and no service is granted credentials to another service's database. All cross-service data needs go through synchronous REST calls or Kafka events. This is enforced by network policy, not just convention.

## Capacity notes

- `max_connections` on the primary is fixed cluster-wide. Because PgBouncer pools per-service, a single service that raises its pool size (e.g. via a deploy that increases pod replica count or per-pod pool size) can consume a disproportionate share of primary connections and starve other services. See `postgres-connection-pool.md` and `INC-001-db-connection-exhaustion.md`.
- Read replicas are available but not all services use them yet; `orders_db` and `restaurants_db` reads are currently served entirely from the primary.
