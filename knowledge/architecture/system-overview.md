---
title: System Overview
type: architecture
service: platform
topic: overview
---

# System Overview

## Company

**SwiftEats** is a food-delivery platform. Customers order from local restaurants through a mobile app; orders are prepared by restaurants and delivered by couriers.

## Services

| Service | Responsibility | Datastore |
|---|---|---|
| `identity-service` | Authentication, user accounts, JWT issuance | `identity_db` |
| `order-service` | Order lifecycle, source of truth for orders | `orders_db` |
| `restaurant-service` | Restaurant menus, availability, prep time | `restaurants_db` |
| `payment-service` | Payment authorization, capture, refunds | `payments_db` |
| `notification-service` | Push, email, SMS delivery to customers/couriers | stateless (Redis for dedup) |

See individual architecture docs for each service.

## High-level flow

```
Customer
   │
   ▼
identity-service (auth)
   │
   ▼
order-service ──────► restaurant-service (menu validation, prep time)
   │
   ▼
payment-service ──────► external PaymentGateway
   │
   ▼
Kafka (order.*, payment.*, restaurant.*)
   │
   ▼
notification-service ──────► push / email / SMS
```

## Shared infrastructure

- **PostgreSQL**: one shared cluster (`core-postgres`), each service owns its own logical database. See `database-topology.md`.
- **Kafka**: shared cluster, topic per domain event. See `kafka-topology.md`.
- **Redis**: shared cluster used for caching (restaurant menus), idempotency keys (order creation), and notification dedup.
- **Kubernetes**: all services run in the `production` namespace on a shared EKS-style cluster. See `kubernetes-topology.md`.

## Observability stack

- Metrics: Prometheus + Grafana
- Logs: Loki
- Traces: Tempo

## Design principle: services own their data

No service queries another service's database directly. Cross-service communication happens either synchronously over REST (order-service → restaurant-service, order-service → payment-service) or asynchronously via Kafka (everything downstream of order confirmation). This is the first thing to check when a cross-service investigation starts: is the interaction sync (a timeout/latency problem cascades immediately) or async (a lag/backlog problem cascades with delay)?
