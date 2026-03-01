---
title: "INC-003: Shared Redis Cluster Memory Exhaustion"
type: incident
service: notification-service
topic: redis-memory-pressure
severity: SEV2
date: 2026-05-10
status: resolved
---

# INC-003: Shared Redis Cluster Memory Exhaustion

## Date

2026-05-10

## Severity

SEV2

## Affected services

`notification-service` (root cause), `identity-service` (collateral impact)

## Symptoms

- Redis cluster memory usage climbed from ~55% to ~98% over 3 hours
- Eviction rate (`evicted_keys`) began climbing sharply once `maxmemory` was approached
- Customers began reporting unexpected logouts / forced re-authentication
- `identity-service` session-validation error rate increased, though `identity-service` itself had no deployment or code change

## Timeline

- **11:00** — Deployment of `notification-service` v2.3.0 adds a new "delivery ETA update" notification type
- **11:00–14:00** — Dedup keys for the new notification type are written without a TTL, growing unbounded as delivery updates stream in via `delivery.updated`
- **14:05** — Redis memory usage crosses 90%; eviction under `allkeys-lru` begins removing least-recently-used keys cluster-wide, including unrelated `identity-service` session keys
- **14:09** — Customer reports of unexpected logout begin; `identity-service` session-validation errors rise
- **14:15** — On-call investigates `identity-service` first (per the observed symptom) but finds no local cause
- **14:28** — Investigation widens to shared Redis cluster; memory/eviction graphs identify the real trigger
- **14:33** — Offending dedup key pattern identified and manually flushed as immediate mitigation
- **14:40** — Memory usage returns to baseline; `identity-service` errors stop
- Following day — code fix deployed adding the missing TTL to the new key pattern

## Root cause

The new "delivery ETA update" notification type in `notification-service` v2.3.0 wrote dedup keys without a TTL (unlike all existing notification types, which set a 24h TTL). Because `delivery.updated` is high-volume, this caused unbounded key growth in the **shared** Redis cluster. Once `maxmemory` was reached, `allkeys-lru` eviction began removing keys indiscriminately across all tenants of the cluster, including `identity-service` session keys — which is why the customer-visible symptom (forced logout) appeared in a service that had not changed at all.

## Resolution

Immediate: manually flushed the offending key pattern to relieve memory pressure. Follow-up: added the missing TTL to the new notification type's dedup-key write path, and added a memory-usage alert independent of any single service's error rate.

## Evidence used during investigation

1. Redis memory usage and eviction rate climbing over hours, well before customer impact appeared
2. `identity-service` errors with no corresponding `identity-service` deployment or local dependency failure
3. Key-pattern sampling identified the notification-service dedup keys as the dominant and still-growing share of memory
4. Correlation with the `notification-service` v2.3.0 deployment adding a new notification type

## Lessons learned

- A symptom appearing in one service does not mean the root cause is in that service — shared infrastructure (Redis, in this case) can cause cross-service collateral impact. Always check shared-dependency architecture docs (`identity-service.md`, `notification-service.md`) for what else lives on the same cluster.
- Every new Redis key-writing code path needs an explicit TTL review before merge.

## Related

- `redis-memory-pressure.md`
- `notification-service.md`
- `identity-service.md`
