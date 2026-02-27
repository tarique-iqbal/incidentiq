---
title: Redis Memory Pressure
type: runbook
service: redis
topic: memory-pressure
severity: high
---

# Redis Memory Pressure

## Symptoms

- Redis memory usage approaching `maxmemory`
- Increased eviction rate (`evicted_keys` counter climbing)
- Unrelated services experiencing unexpected cache misses or session invalidation
- Possible `OOM command not allowed` errors if `maxmemory-policy` is `noeviction`

## Possible causes

1. A key pattern written without a TTL, growing unbounded (most common cause in this system — see `notification-service.md`)
2. A sudden increase in cache key cardinality (e.g. restaurant-service menu cache during a promotional traffic spike)
3. `maxmemory` set too low relative to actual working set across all services sharing the cluster
4. A large value (e.g. an oversized cached object) written repeatedly

## Investigation

### Step 1: Check memory usage and eviction rate

Query current memory usage against `maxmemory`, and the eviction counter trend.

### Step 2: Identify which key pattern is growing

Sample keys by prefix/pattern to find which service's keyspace is consuming the most memory. Remember Redis is **shared** across identity-service (sessions), restaurant-service (menu cache), and notification-service (dedup keys) — see `database-topology.md`-equivalent sharing note in each service's architecture doc.

### Step 3: Check for missing TTLs

For the offending key pattern, confirm whether writes are setting a TTL. A missing TTL on a high-write-volume key pattern is the most common root cause here.

### Step 4: Check eviction policy impact on other tenants

Under `allkeys-lru`, one service's unbounded growth can evict another service's keys (e.g. identity-service sessions), causing that service to fail in an apparently unrelated way.

## Remediation

- Fix the code path to set a TTL on the offending key pattern
- Delete the offending keys manually if immediate relief is needed
- Increase `maxmemory` as a short-term mitigation while the code fix rolls out
- Consider splitting shared-tenant workloads onto separate Redis instances if this recurs

## Escalation

Escalate if `identity-service` session keys are being evicted — this causes customer-visible forced re-authentication.

## Related

- `notification-service.md`
- `identity-service.md`
- `INC-003-redis-oom.md`
