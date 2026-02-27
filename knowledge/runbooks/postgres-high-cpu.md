---
title: PostgreSQL High CPU
type: runbook
service: postgres
topic: high-cpu
severity: high
---

# PostgreSQL High CPU

## Symptoms

- Primary (or a read replica) CPU utilization sustained above 80–90%
- Query latency increasing across multiple services sharing the cluster
- `pg_stat_activity` shows many concurrently running queries

## Possible causes

1. A new or changed query missing an index, causing sequential scans on a large table
2. A sudden increase in query volume (traffic spike, retry storm from an upstream service)
3. Autovacuum running on a large table concurrently with peak load
4. A reporting/analytics query run ad hoc against the primary instead of a read replica

## Investigation

### Step 1: Identify top queries by CPU/time

Check `pg_stat_statements` (or the equivalent metrics dashboard) for the queries consuming the most total execution time in the incident window.

### Step 2: Check query plans

For the top offending query, check whether it is doing a sequential scan where an index scan would be expected. Compare against the table's known indexes.

### Step 3: Check for a correlated deploy

A new query pattern shipped in a recent deploy is a common trigger — cross-reference with `check_deployments`.

### Step 4: Check autovacuum activity

Autovacuum on a large table can itself consume significant CPU; check if one is in progress.

## Remediation

- Add the missing index (may require a maintenance window for very large tables)
- Roll back the triggering deployment if a new query pattern is the cause
- Move ad hoc/reporting queries to a read replica
- Tune autovacuum scheduling for large tables if it collides with peak traffic windows

## Escalation

Escalate if CPU remains elevated after the offending query is identified and no safe immediate mitigation exists — this may require a maintenance-window index build.

## Related

- `database-topology.md`
- `postgres-connection-pool.md`
