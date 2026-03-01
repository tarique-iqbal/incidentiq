---
title: "INC-004: Payment Service CrashLoopBackOff After Secret Rotation"
type: incident
service: payment-service
topic: kubernetes-crashloop
severity: SEV1
date: 2026-04-22
status: resolved
---

# INC-004: Payment Service CrashLoopBackOff After Secret Rotation

## Date

2026-04-22

## Severity

SEV1

## Affected service

`payment-service`

## Symptoms

- All `payment-service` pods entered `CrashLoopBackOff` within minutes of each other
- `payment-service` replica count dropped from 4 to 0 healthy pods
- `order-service` order-confirmation error rate rose sharply (unable to reach `payment-service` to authorize payment)

## Timeline

- **16:00** — Scheduled rotation of the `PAYMENT_GATEWAY_API_KEY` secret runs, updating the Kubernetes secret object
- **16:00** — Secret rotation automation does not trigger a rolling restart of `payment-service` pods (gap in the automation — restart was assumed to be automatic but was not configured for this secret)
- **16:03** — Unrelated routine pod eviction (node maintenance) causes a `payment-service` pod to restart naturally, picking up the new secret mount
- **16:03** — New pod fails startup validation: the mounted secret value doesn't match what the application cached from its in-memory config at last successful start, and the application's stricter v2.1.0 startup check (deployed the prior week) treats a key format mismatch as fatal
- **16:04–16:10** — As remaining pods are naturally cycled by the cluster, each picks up the same failing state; all 4 replicas reach `CrashLoopBackOff`
- **16:12** — `order-service` error rate alert fires (unable to authorize payments)
- **16:18** — On-call finds `payment-service` pods crashlooping; `kubectl logs --previous` shows a fatal error citing `PAYMENT_GATEWAY_API_KEY` format validation failure
- **16:25** — Correct secret value confirmed and re-applied; deployment restarted
- **16:31** — All `payment-service` pods reach Ready; `order-service` error rate recovers

## Root cause

The secret rotation process updated the Kubernetes secret but did not coordinate a rolling restart, and the newly rotated value did not pass the stricter startup validation introduced in `payment-service` v2.1.0 the previous week. Pods that restarted for unrelated reasons (node maintenance) picked up a secret value the running application version had never validated, and failed startup.

## Resolution

The correct secret value was re-applied and the deployment was manually restarted. Follow-up: secret rotation automation was updated to always trigger a coordinated rolling restart immediately after rotation, so any validation failure is caught deployment-wide and immediately, rather than trickling in via unrelated pod churn.

## Evidence used during investigation

1. All `payment-service` pods in `CrashLoopBackOff` within a short window
2. `kubectl logs --previous` showing a fatal startup error referencing `PAYMENT_GATEWAY_API_KEY`
3. Timeline correlation with a secret rotation event, not a code deployment
4. `order-service` errors were a downstream consequence, not the origin — consistent with `order-service.md`'s note that order-service depends synchronously on payment-service

## Lessons learned

- Secret rotations must trigger a coordinated rolling restart, not rely on incidental pod churn to surface validation problems.
- Startup validation failures should be tested against rotation procedures in staging before being treated as fatal in production.

## Related

- `kubernetes-crashloop.md`
- `payment-service.md`
- `deployment-rollback.md`
