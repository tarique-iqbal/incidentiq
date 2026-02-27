---
title: Notification Service
type: architecture
service: notification-service
topic: architecture
---

# Notification Service

## Responsibility

The Notification Service delivers push, email, and SMS notifications to customers and couriers in response to domain events. It is stateless aside from a Redis-backed dedup cache.

## Dependencies

- Redis (delivery dedup keys, shared Redis cluster)
- Kafka
- External providers: push (FCM-style), email (SES-style), SMS (Twilio-style)

## Kafka topics

Consumes:
- `order.confirmed`
- `order.cancelled`
- `payment.failed`
- `delivery.updated`

Produces: none (terminal consumer).

## Processing flow

```
Kafka event
     │
     ▼
Compute dedup key (event id + channel)
     │
     ▼
Check Redis for dedup key
     │
     ├── exists ──► skip (already sent)
     │
     └── missing ──► send via provider, write dedup key (TTL 24h)
```

## Deployment

Kubernetes deployment: `notification-service`, namespace `production`. Baseline: 5 replicas, scales with Kafka consumer lag.

## Known sensitivities

- Dedup keys must always be written with a TTL. A code path that forgets to set a TTL causes unbounded growth in the shared Redis cluster, which can evict unrelated keys (e.g. identity-service sessions) under memory pressure. See `INC-003-redis-oom.md`.
- Because it is the terminal consumer for `order.confirmed`/`order.cancelled`/`payment.failed`, consumer lag here is a lagging indicator, not a leading one — check upstream services first.
