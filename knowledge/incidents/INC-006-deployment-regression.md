---
title: "INC-006: Order Service N+1 Query Regression"
type: incident
service: order-service
topic: deployment-rollback
severity: SEV2
date: 2026-08-05
status: resolved
---

# INC-006: Order Service N+1 Query Regression

## Date

2026-08-05

## Severity

SEV2

## Affected service

`order-service`

## Symptoms

- `order-service` p95 latency on `GET /orders/{id}/history` increased from ~90ms to ~1.9s
- `orders_db` query volume increased roughly 15x with no corresponding increase in request volume
- HTTP 5xx rate on the same endpoint rose to ~6% as some requests began exceeding the client timeout

## Timeline

- **13:00** — `order-service` v1.9.0 deployed, refactoring order-history serialization to include per-item restaurant names
- **13:04** — `orders_db` query volume begins climbing
- **13:06** — Latency alert fires on `GET /orders/{id}/history`
- **13:10** — On-call confirms the deployment window matches symptom onset
- **13:14** — Query logs show the new serialization code fetching each order item's restaurant name via a separate query per item, instead of a single batched join — a textbook N+1 pattern
- **13:20** — Deployment rolled back to v1.8.9 per `deployment-rollback.md`
- **13:28** — Latency and error rate return to baseline
- **Next day** — Fixed version (v1.9.1) deployed with a batched join replacing the per-item queries

## Root cause

The v1.9.0 refactor introduced a per-order-item database query to fetch restaurant names for display, executed in a loop instead of as a single batched join. For orders with many line items, this multiplied database load and pushed p95 latency past the client timeout for a meaningful share of requests.

## Resolution

Rolled back to v1.8.9 immediately to restore baseline latency. The fix (a single batched join, matching the pattern used elsewhere in the codebase) was validated with a load test against realistic order-item counts before redeploying as v1.9.1.

## Evidence used during investigation

1. Latency regression on one specific endpoint, tightly correlated with the v1.9.0 deployment timestamp
2. `orders_db` query volume increase disproportionate to request volume — the signature of an N+1 pattern rather than a general slowdown
3. No change in downstream dependency health (restaurant-service, payment-service unaffected), narrowing the cause to `order-service` itself

## Lessons learned

- Query-volume-per-request should be tracked as a first-class metric per endpoint, not just latency — it would have caught this pattern in canary before full rollout.
- New serialization/enrichment code touching per-item data should be reviewed specifically for N+1 risk.

## Related

- `deployment-rollback.md`
- `high-api-latency.md`
- `high-error-rate.md`
- `order-service.md`
