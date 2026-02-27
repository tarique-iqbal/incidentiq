---
title: Deployment Rollback
type: runbook
service: kubernetes
topic: rollback
severity: high
---

# Deployment Rollback

## When to roll back

Roll back when a deployment is the identified or strongly suspected root cause of a live incident (elevated error rate, elevated latency, crashlooping pods, or a resource-usage regression) and a forward fix is not immediately available.

## Preconditions to check first

1. Confirm the timeline: did the symptom onset correlate with the deployment's rollout completion time?
2. Identify the last known-good version for the affected service.
3. Confirm the rollback target does not itself reintroduce a previously-fixed issue.

## Procedure

Deployments are managed by Argo CD from the `incidentiq-gitops` repository — the `production` cluster state is declarative and driven from there.

```
Identify last known-good commit in incidentiq-gitops
             │
             ▼
Revert the desired-state commit for the affected service
             │
             ▼
Argo CD detects drift and syncs the cluster to the reverted state
             │
             ▼
Kubernetes performs a RollingUpdate back to the previous image
             │
             ▼
Confirm pods reach Ready and readiness probes pass
             │
             ▼
Confirm error rate / latency / lag return to baseline
```

For an immediate manual mitigation ahead of the gitops revert (e.g. during an active SEV1), `kubectl rollout undo deployment/<name> -n production` can be used, but the `incidentiq-gitops` commit should still be reverted afterward so Argo CD doesn't re-apply the bad version on its next sync.

## Verification after rollback

- Confirm replica count matches baseline (see `kubernetes-topology.md`)
- Confirm the specific metric that triggered the incident (error rate, latency, consumer lag, connection count) has returned to baseline
- Watch for at least 15 minutes before declaring the incident resolved — some regressions (e.g. connection pool exhaustion, memory growth) take time to manifest and time to recover from

## Related

- `kubernetes-topology.md`
- `high-error-rate.md`
- `high-api-latency.md`
- `INC-006-deployment-regression.md`
