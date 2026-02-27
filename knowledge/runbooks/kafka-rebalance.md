---
title: Kafka Consumer Group Rebalance Storms
type: runbook
service: kafka
topic: rebalance
severity: medium
---

# Kafka Consumer Group Rebalance Storms

## Symptoms

- Frequent `JoinGroup`/`SyncGroup` events in consumer logs
- Consumer lag spikes that correlate with rebalance events rather than throughput
- Processing pauses cluster-wide for the affected consumer group during each rebalance
- Consumers appear to repeatedly leave and rejoin the group

## Possible causes

1. Consumer pods crashing or being OOMKilled and restarting repeatedly (see `kubernetes-crashloop.md`, `kubernetes-oom.md`)
2. `session.timeout.ms` too low relative to actual processing time per poll, causing the broker to evict slow consumers
3. A rolling deploy replacing many consumer pods at once
4. HPA scaling the consumer deployment up/down aggressively under fluctuating load
5. `max.poll.interval.ms` exceeded because a single poll batch takes too long to process

## Investigation

### Step 1: Correlate rebalance events with pod lifecycle events

Check Kubernetes events for the consumer deployment for restarts, OOMKills, or scaling events in the same window.

### Step 2: Check consumer configuration

Compare `session.timeout.ms`, `max.poll.interval.ms`, and `max.poll.records` against actual per-batch processing time.

### Step 3: Check HPA activity

If the HPA is scaling the deployment frequently (flapping), every scale event triggers a rebalance.

## Remediation

- Fix the underlying pod instability (crashloop/OOM) rather than tuning around it
- Increase `session.timeout.ms` and `max.poll.interval.ms` if processing genuinely needs more time
- Smooth HPA behavior with a longer stabilization window if it is flapping
- Avoid restarting all consumer pods simultaneously during deploys (use rolling updates with `maxUnavailable: 0`, per `kubernetes-topology.md`)

## Escalation

Escalate if rebalances continue after pod stability is restored — this suggests a Kafka broker-side issue.

## Related

- `kafka-consumer-lag.md`
- `kubernetes-crashloop.md`
