---
title: Kafka Consumer Lag
type: runbook
service: kafka
topic: consumer-lag
severity: high
---

# Kafka Consumer Lag

## Symptoms

- Consumer lag continuously increasing on one or more consumer groups
- Message processing latency increasing
- Kafka partitions and brokers otherwise healthy
- Downstream effects appearing with a delay (e.g. `order.confirmed` notifications arriving late)

## Possible causes

1. Slow downstream database query in the consumer's processing path
2. Insufficient consumer instances for current partition count / throughput
3. Expensive per-message processing (e.g. a new synchronous external call added to the handler)
4. Partition imbalance — a hot key sending disproportionate traffic to one partition
5. Repeated consumer group rebalances preventing steady-state consumption (see `kafka-rebalance.md`)

## Investigation

### Step 1: Identify the affected consumer group

Query Kafka consumer group offsets vs. log-end offsets to find which group and which partitions are lagging. Check `kafka-topology.md` for which service owns the group.

### Step 2: Check consumer throughput vs. producer throughput

Compare records consumed/sec against records produced/sec for the topic. If production rate spiked, this may be a load problem, not a regression.

### Step 3: Check downstream database latency

Most consumer-lag incidents in this system trace back to the consumer's database write/read path (e.g. order-service writing payment outcomes to `orders_db`). Check query latency on the relevant database.

### Step 4: Check recent deployments

A recent deploy to the consuming service is a common trigger — either a slower code path or a reduced replica count.

## Remediation

- Increase consumer replicas (bounded by partition count — see `kafka-topology.md`)
- Investigate and fix the slow downstream query
- Reduce per-message processing time; move non-critical work out of the hot path
- Increase partition count only if throughput, not per-message latency, is the bottleneck

## Escalation

Escalate if lag continues increasing after scaling consumers and no downstream root cause is found within 15 minutes.

## Related

- `kafka-topology.md`
- `kafka-rebalance.md`
- `INC-002-kafka-consumer-lag.md`
