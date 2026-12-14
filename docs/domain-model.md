# Domain model

All domain types live in `domain/`. They are plain dataclasses with validation in
`__post_init__`. Invalid data raises a subclass of `DomainError`
(`domain/exceptions.py`) at construction time, so an invalid object can never exist.

## Value objects

All value objects are frozen (immutable) and compared by value.

| Type | Holds | Validation and behavior |
|---|---|---|
| `IncidentId` | `uuid.UUID` | `generate()` makes a UUID4. `from_string()` raises `ValueError` on a malformed UUID. |
| `InvestigationId` | `uuid.UUID` | Defined in `investigation.py`. `generate()` makes a UUID4. |
| `ServiceName` | `str` | Must be lowercase kebab-case: `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`. `order-service` is valid; `Order_Service` raises `InvalidServiceNameError`. |
| `Severity` | `SeverityLevel` (`SEV1`–`SEV4`) | Lower number means more severe. `from_label("sev1")` is case- and whitespace-insensitive. `is_more_severe_than()` compares levels. Ordered, so severities sort. |
| `Confidence` | `float` | Must be within `[0.0, 1.0]`, otherwise `InvalidConfidenceError`. Prints as a percentage (`0.91` → `91%`). Ordered. |

## Entities

| Type | Mutable | Required content | Notes |
|---|---|---|---|
| `Incident` | Yes | Non-blank `title` | `description` may be empty. Starts `OPEN`. |
| `Investigation` | Yes | — | Starts `PENDING`. Collects evidence, findings, and one recommendation. |
| `Evidence` | No | Non-blank `summary` and `content` | Has a `source` (`EvidenceSource`) and a UTC `collected_at` timestamp. |
| `Finding` | No | Non-blank `description` | Has a `Confidence` and an optional tuple of `supporting_evidence`. |
| `Recommendation` | No | Non-blank `action` and `rationale` | `requires_approval` defaults to `True`. |
| `InvestigationReport` | No | Non-blank `summary` and `root_cause` | Holds findings, an optional recommendation, and a UTC `generated_at`. Produced only by the v1 graph. |

`EvidenceSource` has six values, one per tool: `runbook`, `incident_history`, `metrics`,
`logs`, `kafka`, `deployment`.

## Incident lifecycle

```mermaid
stateDiagram-v2
    [*] --> open
    open --> investigating
    open --> closed
    investigating --> resolved
    investigating --> open
    resolved --> closed
    resolved --> investigating
    closed --> [*]
```

- Any transition not shown raises `InvalidStateTransitionError`. `closed` is final.
- Moving to `resolved` stamps `resolved_at` with the current UTC time. Moving back to
  `investigating` (a reopen) clears it.
- Convenience methods: `start_investigating()`, `resolve()`, `close()`, and the
  `is_closed` property.

## Investigation lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> in_progress: start()
    in_progress --> completed: complete(recommendation)
    in_progress --> failed: fail()
    completed --> [*]
    failed --> [*]
```

- `start()` stamps `started_at`. `complete()` and `fail()` stamp `completed_at`.
  `complete()` also stores the recommendation, which may be `None`.
- `add_evidence()` and `add_finding()` raise `InvalidStateTransitionError` unless the
  investigation is `in_progress`. Evidence cannot be added before an investigation starts
  or after it ends.
- `completed` and `failed` are both terminal (`is_terminal`). A failed investigation
  cannot be retried; a new one has to be created.

The agent graphs do not use these entities' lifecycle methods yet. They keep their own
state ([agent.md](agent.md)) and return plain domain objects. Linking the two is the job of the
investigation application service, which is not built yet.
