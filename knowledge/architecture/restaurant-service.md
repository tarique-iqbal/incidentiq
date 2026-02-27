---
title: Restaurant Service
type: architecture
service: restaurant-service
topic: architecture
---

# Restaurant Service

## Responsibility

The Restaurant Service manages restaurant profiles, menus, item availability, and estimated prep time.

## Dependencies

- PostgreSQL (`restaurants_db`)
- Redis (menu read cache, 60s TTL)
- Kafka

## Kafka topics

Produces:
- `restaurant.accepted`
- `restaurant.rejected`

Consumes:
- `order.created` (consumer group `restaurant-service-order-consumers`) — used to notify the restaurant's tablet/POS integration of a new order

## Database

`restaurants_db` stores restaurants, menu items, and availability state.

## Request flow

```
order-service
     │ (sync REST) GET /restaurants/{id}/menu/validate
     ▼
restaurant-service
     │
     ├── cache hit (Redis, 60s TTL) ──► return
     │
     └── cache miss ──► query restaurants_db, populate cache, return
```

Asynchronously, once an order is created:

```
order.created (Kafka)
     │
     ▼
restaurant-service consumer
     │
     ▼
Notify restaurant POS
     │
     ├── accepted ──► publish restaurant.accepted
     └── rejected ──► publish restaurant.rejected
```

## Deployment

Kubernetes deployment: `restaurant-service`, namespace `production`. Baseline: 4 replicas.

## Known sensitivities

- The menu-validation endpoint is in order-service's synchronous request path. A cold Redis cache (e.g. after a Redis failover) causes a burst of `restaurants_db` reads that can raise restaurant-service latency and, transitively, order-service latency.
