---
title: Payment Service
type: architecture
service: payment-service
topic: architecture
---

# Payment Service

## Responsibility

The Payment Service authorizes, captures, and refunds payments on behalf of orders. It is the only service permitted to talk to the external payment processor.

## Dependencies

- PostgreSQL (`payments_db`)
- Kafka
- External `PaymentGateway` (third-party payment processor, called over HTTPS)

## Kafka topics

Produces:
- `payment.completed`
- `payment.failed`
- `payment.refunded`

Consumes:
- `order.created` (used to reconcile authorization requests against created orders; consumer group `payment-service-order-consumers`)

## Database

`payments_db` stores payment attempts, authorizations, captures, and refunds. Never stores raw card data — only tokens returned by PaymentGateway.

## Request flow

```
order-service
     │  (sync REST) POST /payments/authorize
     ▼
payment-service
     │
     ▼
PaymentGateway (external)
     │
     ├── approved ──► persist authorization, publish payment.completed
     │
     └── declined/timeout ──► publish payment.failed
```

## Deployment

Kubernetes deployment: `payment-service`, namespace `production`. Baseline: 4 replicas.

## Known sensitivities

- Calls to PaymentGateway are synchronous and in the request path of order creation (via order-service). No circuit breaker is currently configured — if PaymentGateway degrades, payment-service call latency rises directly, and that latency propagates to order-service. See `INC-005-payment-timeout.md`.
- Requires `PAYMENT_GATEWAY_API_KEY` at startup; the pod fails readiness checks without it. Secret rotation must be coordinated with a rolling restart. See `INC-004-kubernetes-crashloop.md`.
