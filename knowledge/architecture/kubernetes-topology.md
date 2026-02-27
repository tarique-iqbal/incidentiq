---
title: Kubernetes Topology
type: architecture
service: kubernetes
topic: topology
---

# Kubernetes Topology

## Cluster

Single EKS-style cluster, split into namespaces:

| Namespace | Contents |
|---|---|
| `production` | `identity-service`, `order-service`, `restaurant-service`, `payment-service`, `notification-service` |
| `data` | Postgres, Kafka, Redis, Qdrant statefulsets |
| `monitoring` | Prometheus, Grafana, Loki, Tempo |

## Per-service resources

Each service in `production` is a `Deployment` with:

- Liveness probe: `GET /health`
- Readiness probe: `GET /ready`
- `HorizontalPodAutoscaler` targeting 70% CPU
- `PodDisruptionBudget` (minAvailable: 50%)

| Service | Baseline replicas | HPA range |
|---|---|---|
| `identity-service` | 3 | 2–6 |
| `order-service` | 6 | 4–12 |
| `restaurant-service` | 4 | 3–8 |
| `payment-service` | 4 | 3–8 |
| `notification-service` | 5 | 3–10 (also scales on Kafka lag) |

## Rollout strategy

`RollingUpdate` with `maxSurge: 1`, `maxUnavailable: 0` — new pods must pass readiness before old pods terminate. This means a bad deploy that fails readiness checks will not take the service down outright, but it will get stuck mid-rollout and reduce effective capacity, which can itself present as elevated latency/errors under load.

## Rollback

Deployments are managed by Argo CD from the `incidentiq-gitops` repository. Rollback is a revert of the desired-state commit (or `kubectl rollout undo` for an immediate manual rollback). See `deployment-rollback.md`.

## Common failure signatures

- `CrashLoopBackOff`: see `kubernetes-crashloop.md`.
- `OOMKilled`: see `kubernetes-oom.md`.
- Stuck rollout (new pods never become ready): check readiness probe failures and recent config/secret changes first.
