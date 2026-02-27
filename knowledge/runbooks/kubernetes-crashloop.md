---
title: Kubernetes CrashLoopBackOff
type: runbook
service: kubernetes
topic: crashloop
severity: critical
---

# Kubernetes CrashLoopBackOff

## Symptoms

- Pod status `CrashLoopBackOff`
- Restart count climbing
- Reduced effective replica count for the deployment (fewer pods actually serving traffic)
- Possible cascading latency/error-rate increase if enough replicas are affected

## Possible causes

1. Missing or invalid required environment variable/secret (common after secret rotation — see `INC-004-kubernetes-crashloop.md`)
2. Application failing to connect to a required dependency at startup (database, Kafka, Redis) and exiting instead of retrying
3. A bad deploy with a code-level startup exception
4. Readiness/liveness probe misconfigured (too aggressive timeout) causing Kubernetes to kill an otherwise-healthy but slow-starting pod
5. Resource limits too low, causing the container to be OOMKilled immediately at startup (see `kubernetes-oom.md`)

## Investigation

### Step 1: Check pod logs from the previous (crashed) container

`kubectl logs <pod> --previous` — the exit reason is almost always visible in the last lines before crash.

### Step 2: Check recent changes

Cross-reference against recent deploys and, importantly, recent secret/configmap changes — a secret rotation without a coordinated rolling restart is a common trigger in this system.

### Step 3: Check dependency health

If the log shows a connection failure, check whether the target dependency (Postgres, Kafka, Redis) is actually healthy, or whether this service simply can't reach it (network policy, DNS, credentials).

### Step 4: Check resource limits vs. actual usage

If the container is being OOMKilled rather than exiting cleanly, see `kubernetes-oom.md`.

## Remediation

- Restore the missing/correct configuration (env var, secret) and roll the deployment
- Roll back the deployment if a code change is the cause
- Fix the dependency the service can't reach, or fix the service's connection-retry behavior so it doesn't crash on transient startup failures
- Adjust probe timeouts if the pod is healthy but slow to start

## Escalation

Escalate immediately if the affected service is `order-service`, `payment-service`, or `identity-service` and replica count has dropped below 50% of baseline.

## Related

- `kubernetes-topology.md`
- `kubernetes-oom.md`
- `deployment-rollback.md`
- `INC-004-kubernetes-crashloop.md`
