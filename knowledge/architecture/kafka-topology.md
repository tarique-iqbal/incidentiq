---
title: Kafka Topology
type: architecture
service: kafka
topic: topology
---

# Kafka Topology

## Cluster

3 brokers, replication factor 3, `min.insync.replicas=2`. Shared across all services.

## Topics

| Topic | Partitions | Producer | Key consumers |
|---|---|---|---|
| `order.created` | 12 | order-service | restaurant-service, payment-service |
| `order.confirmed` | 12 | order-service | notification-service |
| `order.cancelled` | 6 | order-service | notification-service |
| `payment.completed` | 12 | payment-service | order-service |
| `payment.failed` | 6 | payment-service | order-service, notification-service |
| `payment.refunded` | 3 | payment-service | order-service |
| `restaurant.accepted` | 12 | restaurant-service | order-service |
| `restaurant.rejected` | 6 | restaurant-service | order-service |
| `user.created` | 3 | identity-service | (analytics only) |
| `delivery.updated` | 12 | courier-dispatch (external) | notification-service |

## Consumer groups

| Group | Service | Topics |
|---|---|---|
| `order-service-payment-consumers` | order-service | `payment.completed`, `payment.failed` |
| `order-service-restaurant-consumers` | order-service | `restaurant.accepted`, `restaurant.rejected` |
| `payment-service-order-consumers` | payment-service | `order.created` |
| `restaurant-service-order-consumers` | restaurant-service | `order.created` |
| `notification-service-consumers` | notification-service | `order.confirmed`, `order.cancelled`, `payment.failed`, `delivery.updated` |

## Partitioning key

All order-related topics are keyed by `order_id`, guaranteeing per-order ordering within a partition. This means a single slow order (e.g. one stuck on a downstream call) cannot block other orders in different partitions, but it can create hot-partition lag if `order_id` hashing is skewed by a bulk-order client.

## Operational notes

- Consumer lag on `order-service-payment-consumers` is the most common early signal of order-service downstream problems, because it means order-service is falling behind processing payment outcomes even though new orders keep flowing in.
- Rebalances (triggered by pod restarts, deploys, or scaling events) briefly pause consumption cluster-wide for the affected group. Frequent, repeated rebalances are themselves a symptom — see `kafka-rebalance.md`.
