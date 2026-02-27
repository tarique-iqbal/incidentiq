---
title: High API Latency
type: runbook
service: platform
topic: latency
severity: high
---

# High API Latency

## Symptoms

- p95/p99 request latency elevated above baseline for one or more endpoints
- May or may not be accompanied by an elevated error rate (see `high-error-rate.md`)
- Customer-visible slowness in the mobile app for the affected flow

## Possible causes

1. Downstream synchronous dependency is slow (e.g. order-service calling restaurant-service or payment-service)
2. Database query latency increased (see `postgres-high-cpu.md`, `postgres-connection-pool.md`)
3. Reduced effective replica count due to crashlooping/OOMKilled pods, concentrating load on fewer pods
4. A recent deployment introduced a slower code path (e.g. N+1 query, missing cache)
5. Cold cache after a Redis failover, causing a burst of cache-miss traffic to the database

## Investigation

### Step 1: Identify which service/endpoint is elevated

Check latency by service and endpoint to localize the problem before assuming it's systemic.

### Step 2: Check for downstream vs. local cause

For services with synchronous dependencies (order-service → restaurant-service/payment-service, see `system-overview.md`), check whether the downstream service's own latency is elevated first — don't assume the problem originates where it's observed.

### Step 3: Check database and cache health

Elevated database query latency or a cold cache are common root causes; check `postgres-high-cpu.md` and Redis hit rate.

### Step 4: Check pod health and replica count

Fewer healthy pods than baseline means each remaining pod absorbs more load, raising latency even with unchanged total traffic.

### Step 5: Check recent deployments

Correlate the onset time against recent deploys to the affected service and its synchronous dependencies.

## Remediation

- Roll back the triggering deployment if one is identified (see `deployment-rollback.md`)
- Fix or scale the actual bottleneck (database, downstream service, pod count)
- Warm caches proactively after known cache-invalidating events (e.g. Redis failover)

## Escalation

Escalate if latency continues degrading after the apparent root cause is addressed, or if it's on the order-placement critical path (order-service, payment-service, restaurant-service) for more than 10 minutes.

## Related

- `high-error-rate.md`
- `postgres-high-cpu.md`
- `deployment-rollback.md`
- `INC-006-deployment-regression.md`
