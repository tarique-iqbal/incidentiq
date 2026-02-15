# IncidentIQ

AI-powered production incident investigation platform. An agent (LangGraph) investigates
reported incidents by combining retrieved organizational knowledge (RAG over runbooks,
architecture docs, and historical incidents) with live tool calls against production
systems (Prometheus, Loki, Kafka, deployment history), then produces a grounded root-cause
analysis and recommended remediation for human approval.

See `notes/development_plan.md` for the phased build plan.

## Development

```bash
make install     # uv sync
make test        # run tests
make lint        # ruff check
make typecheck    # mypy
make check        # lint + typecheck + test
```
