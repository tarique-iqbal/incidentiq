# IncidentIQ

AI-powered production incident investigation platform. An agent (LangGraph) investigates
reported incidents by combining retrieved organizational knowledge (RAG over runbooks,
architecture docs, and historical incidents) with live tool calls against production
systems (Prometheus, Loki, Kafka, deployment history), then produces a grounded root-cause
analysis and recommended remediation for human approval.

## Status

Built so far, in order:

- [x] **Project foundation**: `uv`, Pydantic Settings, pytest, Ruff, mypy (strict).
- [x] **Domain model**: `Incident`, `Investigation`, `Finding`, `Evidence`,
      `Recommendation`, value objects, and repository ports — framework-independent.
- [x] **Persistence**: PostgreSQL repositories behind the domain ports (`asyncpg`).
- [x] **Knowledge documents**: hand-authored runbooks, architecture docs, and
      incident postmortems for a fictional food-delivery platform (`knowledge/`).
- [x] **RAG ingestion**: markdown loader, token-aware chunker, metadata builder,
      and an ingestion pipeline into Qdrant.
- [x] **RAG retrieval**: embed → search → metadata filter → lexical rerank.
- [x] **LLM adapter**: OpenAI structured outputs for `Finding`, `Recommendation`,
      and `InvestigationReport`, behind an `LLMPort`.
- [x] **Agent tools**: `search_runbooks`, `search_incidents` (RAG-backed) plus
      `query_prometheus`, `search_logs`, `inspect_kafka`, `check_deployments` (typed
      interfaces awaiting their live-infra clients), all behind a tool registry.
- [x] **LangGraph investigation agent**: a v1 linear pipeline (retrieve → analyze
      → report) and the v2 agent — classify incident → select a tool playbook → execute
      tools in a loop → LLM-judged evidence sufficiency → root cause analysis →
      recommendation, with a hard iteration cap guaranteeing termination.

Not yet built:

- [ ] Investigation application service (wires the agent to the domain/API)
- [ ] FastAPI
- [ ] Live Prometheus / Loki / Kafka / deployment clients
- [ ] Human-in-the-loop approval
- [ ] LLM/RAG evaluation suite
- [ ] Observability (metrics, tracing)
- [ ] Kafka event-driven worker
- [ ] Production hardening
- [ ] Docker Compose / local environment
- [ ] CI/CD

## Architecture

Hexagonal / ports-and-adapters: `domain/` holds framework-independent entities, value
objects, and ports; `infrastructure/` adapts them to Postgres, Qdrant, and OpenAI; `rag/`
and `agent/` build the retrieval and investigation layers on top. Static knowledge (how to
investigate a class of problem) is retrieved via RAG; live system state is fetched via tool
calls — the two are deliberately kept separate.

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
