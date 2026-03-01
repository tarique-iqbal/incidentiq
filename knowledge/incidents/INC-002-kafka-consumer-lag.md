---
title: "INC-002: Order Service Kafka Consumer Lag"
type: incident
service: order-service
topic: kafka-consumer-lag
severity: SEV2
date: 2026-06-02
status: resolved
---

# INC-002: Order Service Kafka Consumer Lag

## Date

2026-06-02

## Severity

SEV2

## Affected service

`order-service` (consumer group `order-service-payment-consumers`)

## Symptoms

- Consumer lag on `payment.completed` climbed steadily from ~200 messages to over 40,000 over 25 minutes
- Order confirmation notifications delayed by several minutes
- No increase in `order-service` HTTP error rate — the request path itself was unaffected

## Timeline

- **09:40** — Deployment of `order-service` v1.7.4 adds a new join query against `orders_db` inside the `payment.completed` consumer handler, to enrich the confirmation event with restaurant prep-time data
- **09:44** — Consumer lag begins climbing
- **09:52** — Lag alert fires
- **10:03** — On-call identifies the new join query as significantly slower than the previous handler logic (avg processing time per message: 8ms → 340ms)
- **10:15** — Consumer replica count temporarily doubled as a stopgap
- **10:20** — Lag stabilizes, then begins draining
- **11:05** — Root-cause fix (moving the enrichment query out of the hot path, caching prep-time data instead) deployed; replica count reverted to baseline

## Root cause

A new synchronous database join was added directly inside the Kafka consumer's message-handling loop, increasing average per-message processing time by ~40x. Throughput of the consumer group fell below the production rate on `payment.completed`, causing lag to accumulate.

## Resolution

Short-term: doubled consumer replicas to restore throughput while lag drained. Long-term: the enrichment data was moved to a cached lookup populated asynchronously, removing the synchronous join from the consumer's hot path.

## Evidence used during investigation

1. Consumer lag on `order-service-payment-consumers` climbing steadily with no corresponding drop in producer throughput
2. Per-message processing time increased sharply at a timestamp matching a deployment
3. No HTTP error rate impact, ruling out a request-path or database-connection-pool problem

## Lessons learned

- Consumer handler code changes should be load-tested for per-message latency impact before deploy, not just correctness.
- Prefer async/cached enrichment over synchronous joins inside hot consumer loops.

## Related

- `kafka-consumer-lag.md`
- `kafka-topology.md`
- `order-service.md`
