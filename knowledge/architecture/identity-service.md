---
title: Identity Service
type: architecture
service: identity-service
topic: architecture
---

# Identity Service

## Responsibility

The Identity Service handles authentication and user account management. It issues short-lived JWT access tokens and longer-lived refresh tokens.

## Dependencies

- PostgreSQL (`identity_db`)
- Redis (refresh-token session store, shared Redis cluster)
- Kafka

## Kafka topics

Produces:
- `user.created`
- `user.updated`

Consumes: none.

## Database

`identity_db` stores user accounts and credential hashes.

## Token flow

```
POST /auth/login
     │
     ▼
Verify credentials against identity_db
     │
     ▼
Issue access token (JWT, 15 min TTL)
     │
     ▼
Issue refresh token, store session key in Redis (7 day TTL)
```

## Deployment

Kubernetes deployment: `identity-service`, namespace `production`. Baseline: 3 replicas.

## Known sensitivities

- Refresh-token sessions live in the **same shared Redis cluster** used by restaurant-service's menu cache and notification-service's dedup keys. Memory pressure caused by another service's keys can evict identity-service session keys under the default `allkeys-lru` policy, forcing unexpected re-authentication. See `redis-memory-pressure.md` and `INC-003-redis-oom.md`.
