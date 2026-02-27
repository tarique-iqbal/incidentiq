---
title: Kubernetes OOMKilled
type: runbook
service: kubernetes
topic: oom
severity: high
---

# Kubernetes OOMKilled

## Symptoms

- Pod status shows `OOMKilled` as the last termination reason
- Restart count climbing (can present as `CrashLoopBackOff` if it repeats — see `kubernetes-crashloop.md`)
- Memory usage graph shows a climb to the configured limit immediately before each restart

## Possible causes

1. Memory limit set too low for actual workload (common after a traffic increase without a corresponding limit review)
2. A memory leak introduced in a recent deploy
3. An unbounded in-memory cache or buffer (e.g. batching too many messages before processing)
4. A large request/response payload processed in memory without streaming

## Investigation

### Step 1: Confirm OOMKilled vs. other crash reasons

Check `kubectl describe pod` for `Last State: Terminated, Reason: OOMKilled`, and compare timing against the configured memory limit.

### Step 2: Check memory usage trend before the kill

A steady climb over minutes/hours suggests a leak or unbounded cache; a sudden spike suggests a large single payload or burst of concurrent large requests.

### Step 3: Check recent deployments

A recent deploy is the most common trigger for a new leak or a new unbounded in-memory structure.

### Step 4: Compare limit against baseline usage

If the service has always run close to its memory limit, this may simply be a sizing problem rather than a regression.

## Remediation

- Increase the memory limit if the workload genuinely needs it (verify node capacity first)
- Roll back the deployment if a leak or unbounded structure was newly introduced
- Add bounds/TTLs to any in-memory cache implicated
- Stream large payloads instead of buffering them fully in memory

## Escalation

Escalate if increasing the memory limit does not stabilize the service — this indicates an unbounded leak rather than a sizing issue.

## Related

- `kubernetes-crashloop.md`
- `kubernetes-topology.md`
