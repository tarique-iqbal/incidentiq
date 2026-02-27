---
title: High Error Rate
type: runbook
service: platform
topic: error-rate
severity: critical
---

# High Error Rate

## Symptoms

- HTTP 5xx rate elevated above baseline for one or more services
- May be accompanied by elevated latency (see `high-api-latency.md`) or may occur independently (e.g. fast failures)
- Possible correlated Kafka consumer errors if the affected service also processes events

## Possible causes

1. A downstream synchronous dependency is failing (e.g. payment-service unable to reach PaymentGateway)
2. Database connection pool exhaustion (see `postgres-connection-pool.md`)
3. A recent deployment introduced a bug (unhandled exception, broken serialization, missing config)
4. Reduced replica count due to crashlooping pods, causing capacity-related failures under load
5. A downstream dependency change (e.g. restaurant-service schema/response change) that the calling service doesn't handle

## Investigation

### Step 1: Identify the error signature

Distinguish between "fast failures" (errors returned quickly, suggesting an explicit rejection or validation failure) and "slow failures" (errors after a delay, suggesting a timeout on a downstream call or database).

### Step 2: Check downstream dependency health

For a fast-failing synchronous dependency (e.g. PaymentGateway outage), the error will typically show up first as `payment.failed` events or payment-service 5xxs before propagating to order-service.

### Step 3: Check database connection/pool state

Connection pool exhaustion presents as errors that spike sharply and correlate with connection utilization approaching 100%.

### Step 4: Check recent deployments

Cross-reference the onset time against recent deploys — a new bug is one of the most common causes of a sudden error-rate step change.

### Step 5: Check pod/replica health

Confirm the deployment has its expected replica count; a reduced count concentrates load and can produce capacity-related errors (timeouts, connection pool exhaustion) even without a code change.

## Remediation

- Roll back the triggering deployment (see `deployment-rollback.md`)
- Fix or fail over the failing downstream dependency
- Resolve connection pool exhaustion per `postgres-connection-pool.md`
- Restore expected replica count if pods are crashlooping (see `kubernetes-crashloop.md`)

## Escalation

Escalate immediately (SEV1) if the affected service is on the order-placement critical path (order-service, payment-service, restaurant-service, identity-service) and error rate exceeds 5% of traffic.

## Related

- `high-api-latency.md`
- `postgres-connection-pool.md`
- `deployment-rollback.md`
- `INC-001-db-connection-exhaustion.md`
- `INC-005-payment-timeout.md`
- `INC-006-deployment-regression.md`
