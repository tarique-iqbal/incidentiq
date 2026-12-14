# IncidentIQ

AI-powered production incident investigation platform. An agent (LangGraph) investigates
reported incidents by combining retrieved organizational knowledge (RAG over runbooks,
architecture docs, and historical incidents) with live tool calls against production
systems (Prometheus, Loki, Kafka, deployment history), then produces a grounded root-cause
analysis and recommended remediation for human approval.

## How it works

Given an incident report (title, description, affected service, severity), IncidentIQ
gathers evidence from two kinds of source and asks an LLM to reason over it:

- **Static organizational knowledge**: runbooks, architecture docs, and past incident
  postmortems, retrieved with RAG from a Qdrant vector store.
- **Live system state**: metrics (Prometheus), logs (Loki), Kafka consumer lag, and
  deployment history, fetched through tool calls.

The output is a root-cause finding with a confidence score and a remediation
recommendation. Recommendations are meant to be approved by a human before anyone acts
on them; the agent never executes remediation itself.

**Current state.** IncidentIQ is a library with a test suite. There is no API, CLI, or
worker yet, so the full pipeline runs only through the integration tests. The live tools
have typed interfaces but no real clients; tests supply fakes. See the roadmap below and
[docs/known-issues.md](docs/known-issues.md).

## Architecture

Hexagonal / ports-and-adapters: `domain/` holds framework-independent entities, value
objects, and ports; `infrastructure/` adapts them to Postgres, Qdrant, and OpenAI; `rag/`
and `agent/` build the retrieval and investigation layers on top. Static knowledge and
live state are deliberately kept separate.

## Roadmap

- [x] **Project foundation**: `uv`, Pydantic Settings, pytest, Ruff, mypy (strict).
- [x] **Domain model**: `Incident`, `Investigation`, `Finding`, `Evidence`,
      `Recommendation`, value objects, and repository ports — framework-independent.
- [x] **Persistence**: PostgreSQL repositories behind the domain ports (`asyncpg`).
- [x] **Knowledge documents**: hand-authored runbooks, architecture docs, and
      incident postmortems for a fictional food-delivery platform (`knowledge/`).
- [x] **RAG ingestion**: markdown loader, token-aware chunker, metadata builder,
      and an ingestion pipeline into Qdrant.
- [x] **RAG retrieval**: embed → vector search with metadata filters → optional lexical
      rerank.
- [x] **LLM adapter**: OpenAI structured outputs for `Finding`, `Recommendation`,
      and `InvestigationReport`, behind an `LLMPort`.
- [x] **Agent tools**: `search_runbooks`, `search_incidents` (RAG-backed) plus
      `query_prometheus`, `search_logs`, `inspect_kafka`, `check_deployments` (typed
      interfaces awaiting their live-infra clients), all behind a tool registry.
- [x] **LangGraph investigation agent**: a v1 linear pipeline (retrieve → analyze
      → report) and the v2 agent — classify incident → select a tool playbook → execute
      tools in a loop → LLM-judged evidence sufficiency → root cause analysis →
      recommendation, with a hard iteration cap guaranteeing termination.
- [ ] **Investigation application service**: connect the graphs to the domain entities
      and repositories. Graph output is not saved yet.
- [ ] **FastAPI**: HTTP interface.
- [ ] **Live Prometheus / Loki / Kafka / deployment clients**: all live data is fake today.
- [ ] **Human-in-the-loop approval**: `Recommendation.requires_approval` exists, but
      there is no approval step yet.
- [ ] **LLM/RAG evaluation suite**: measure correctness and groundedness. Today's tests
      check only that outputs exist, plus a five-question retrieval check.
- [ ] **Observability**: logging, metrics, tracing.
- [ ] **Kafka event-driven worker**: react to incident events.
- [ ] **Production hardening**: retries, rate limits, token budget, graceful shutdown.
- [ ] **Docker Compose / local environment**: integration tests start their own
      containers today.
- [ ] **CI/CD**: quality gates run only locally with `make check` today.

## Documentation

Detailed behavior and technical docs live in [`docs/`](docs/). They were checked against
the code as of 2026-12-13 (commit `93a8fb7`).

| Document | Covers |
|---|---|
| [architecture.md](docs/architecture.md) | Layers, dependency rule, ports, async boundaries |
| [domain-model.md](docs/domain-model.md) | Value objects, entities, validation, incident and investigation lifecycles |
| [rag.md](docs/rag.md) | Knowledge corpus, ingestion (load, chunk, embed, index), retrieval (filters, rerank) |
| [llm-adapter.md](docs/llm-adapter.md) | `LLMPort` methods, structured outputs, failure behavior |
| [agent.md](docs/agent.md) | The six tools, the v1 and v2 graphs, playbooks, termination, failure handling |
| [persistence.md](docs/persistence.md) | Postgres schema and repository behavior |
| [configuration.md](docs/configuration.md) | Environment settings and fixed constants |
| [testing.md](docs/testing.md) | Unit and integration tests, quality gates |
| [known-issues.md](docs/known-issues.md) | Real behavior problems in the current code |

## Development

```bash
make install            # uv sync
make test               # unit tests (no external services needed)
make test-integration   # integration tests (requires Docker: Postgres + Qdrant containers)
make lint               # ruff check
make typecheck          # mypy --strict
make check              # lint + typecheck + test
```

Copy `.env.example` to `.env` and fill in `INCIDENTIQ_POSTGRES_DSN`, `INCIDENTIQ_QDRANT_URL`,
and `INCIDENTIQ_OPENAI_API_KEY` as needed. A handful of integration tests make live LLM and
embedding calls and are automatically skipped unless `INCIDENTIQ_OPENAI_API_KEY` is set.
