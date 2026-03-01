---
title: "INC-005: Payment Gateway Timeouts Cascading to Order Service"
type: incident
service: payment-service
topic: high-error-rate
severity: SEV1
date: 2026-03-18
status: resolved
---

# INC-005: Payment Gateway Timeouts Cascading to Order Service

## Date

2026-03-18

## Severity

SEV1

## Affected services

`payment-service` (proximate), `order-service` (cascaded)

## Symptoms

- `payment-service` call latency to the external PaymentGateway increased from ~300ms to 15s+ (effectively hanging)
- `payment-service` HTTP error rate to `order-service` increased as calls timed out
- `order-service` order-creation latency increased in lockstep, then error rate rose as its own request timeout was hit
- `payment.failed` events increased sharply

## Timeline

- **19:10** — External PaymentGateway begins degrading (confirmed later via their public status page)
- **19:12** — `payment-service` call latency to PaymentGateway starts climbing
- **19:14** — `order-service` latency alert fires (order creation is synchronous on the payment-service call)
- **19:16** — `order-service` error rate alert fires as its request timeout (10s) is exceeded by the now 15s+ payment-service calls
- **19:20** — On-call identifies `payment-service` → PaymentGateway latency as the proximate cause; PaymentGateway status page confirms an active incident on their end
- **19:22** — No circuit breaker or fast-fail timeout exists between `payment-service` and PaymentGateway, so `payment-service` continues holding connections open for the full call duration, exhausting its own worker capacity
- **19:35** — `payment-service` worker pool saturated; even orders that could have failed fast are queueing
- **20:05** — PaymentGateway incident resolved on their end; latency and error rate recover within several minutes

## Root cause

`payment-service` had no timeout or circuit breaker configured for calls to the external PaymentGateway. When PaymentGateway degraded, `payment-service` workers held connections open for the full (very long) call duration instead of failing fast, which saturated `payment-service`'s own capacity and caused the failure to cascade synchronously to `order-service`, which itself had no independent short-circuit for a slow payment-service.

## Resolution

Immediate: no direct mitigation was possible on the SwiftEats side — impact was bounded by waiting for the upstream PaymentGateway incident to resolve. Follow-up: an explicit client-side timeout (5s) and circuit breaker were added to `payment-service`'s PaymentGateway client, so a future upstream degradation fails fast instead of exhausting worker capacity, and `order-service` was given a faster independent timeout on its call to `payment-service`.

## Evidence used during investigation

1. `payment-service` → PaymentGateway call latency climbing sharply with no corresponding local deployment
2. `order-service` latency/error rate rising in lockstep with `payment-service`'s degradation, consistent with the synchronous dependency documented in `order-service.md` and `payment-service.md`
3. PaymentGateway's own public status page confirming an external incident
4. No circuit breaker present in `payment-service`'s PaymentGateway client configuration

## Lessons learned

- Every synchronous external dependency needs an explicit timeout and circuit breaker; without one, an upstream degradation becomes a capacity-exhaustion incident on our side.
- This gap was flagged as a general hardening item, not just a payment-service-specific fix — other services with external dependencies should be audited similarly.

## Related

- `payment-service.md`
- `order-service.md`
- `high-error-rate.md`
- `high-api-latency.md`
