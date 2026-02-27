---
title: Order Service
type: architecture
service: order-service
topic: architecture
---

# Order Service

## Responsibility

The Order Service owns the order lifecycle: creation, confirmation, cancellation. It is the source of truth for orders.

## Dependencies

- PostgreSQL (`orders_db`)
- Redis (idempotency keys for order creation, 24h TTL)
- Kafka
- Restaurant Service (synchronous REST call to validate menu items and get prep time)
- Payment Service (synchronous REST call to initiate payment authorization)

## Kafka topics

Produces:
- `order.created`
- `order.confirmed`
- `order.cancelled`

Consumes:
- `payment.completed` (consumer group `order-service-payment-consumers`)
- `payment.failed` (consumer group `order-service-payment-consumers`)
- `restaurant.accepted` (consumer group `order-service-restaurant-consumers`)
- `restaurant.rejected` (consumer group `order-service-restaurant-consumers`)

## Database

`orders_db` is the source of truth for orders. Access is pooled through PgBouncer in transaction-pooling mode, default pool size 20 connections per pod.

## Request flow

```
POST /orders
     │
     ▼
Validate request
     │
     ▼
Call restaurant-service (sync) — validate items, get prep time
     │
     ▼
Insert order (status=pending) into orders_db
     │
     ▼
Publish order.created
     │
     ▼
Call payment-service (sync) — authorize payment
     │
     ├── success ──► update status=confirmed, publish order.confirmed
     │
     └── failure ──► update status=cancelled, publish order.cancelled
```

## Deployment

Kubernetes deployment: `order-service`, namespace `production`.

Baseline: 6 replicas, HPA scales 4–12 on 70% CPU target. See `kubernetes-topology.md`.

## Known sensitivities

- Order creation makes two synchronous downstream calls (restaurant-service, payment-service) in the request path. Latency or errors in either service surface directly as order-service latency/errors — check downstream health before assuming the problem is local.
- Database connection pool sizing is tied to expected concurrency; deployments that increase concurrent request handling (e.g. raising worker/thread counts) without adjusting the pool can exhaust connections. See `postgres-connection-pool.md` and `INC-001-db-connection-exhaustion.md`.
