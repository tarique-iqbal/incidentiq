# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Python 3.14, managed with `uv`. All commands go through the Makefile or `uv run`.

```bash
make install            # uv sync
make test               # unit tests only (pytest addopts default to -m 'not integration')
make test-integration   # integration tests; needs Docker (testcontainers spins up Postgres/Qdrant)
make lint               # ruff check .
make fmt                # ruff format + ruff check --fix
make typecheck          # mypy --strict on src/
make check              # lint + typecheck + test; run before committing

uv run pytest tests/unit/agent/graph/test_routing.py              # one file
uv run pytest tests/unit/agent/graph/test_routing.py::test_name   # one test
uv run pytest -m integration tests/integration/test_agent_graph.py
```

- `asyncio_mode = "auto"`: async tests need no decorator.
- Integration tests that call OpenAI (LLM and embeddings) are skipped unless
  `INCIDENTIQ_OPENAI_API_KEY` is set. `tests/conftest.py` clears every `INCIDENTIQ_*` env var
  before each test, so tests that need settings must set them explicitly.
- Configuration is `config/settings.py` (Pydantic Settings, `INCIDENTIQ_` prefix, reads `.env`;
  see `.env.example`). Operational limits such as `MAX_AGENT_ITERATIONS` and
  `DEFAULT_TOOL_TIMEOUT_SECONDS` live in `config/constants.py`.

## Code style

- Ruff: line length 100, rules `E,F,I,UP,B,SIM`. mypy is `strict` for `src/`; tests may skip
  annotations. Use modern syntax (PEP 695 generics like `def f[T](...)`, `X | None`).
- Modules start with `from __future__ import annotations`.
- Unit tests use hand-written fakes that subclass the domain ports (`_FakeLLM(LLMPort)`,
  `_FakeVectorStore(VectorStorePort)`, etc.), not mocks. Tests mirror the `src/` layout.

## Architecture

Hexagonal (ports and adapters), all under `src/incidentiq/`:

- **`domain/`**: framework-independent entities (`Incident`, `Investigation`, `Finding`,
  `Evidence`, `Recommendation`, `InvestigationReport`), value objects, and abstract **ports**
  (`domain/ports/`: repositories, `LLMPort`, `EmbeddingPort`, `VectorStorePort`,
  `DocumentLoaderPort`). Nothing in `domain/` imports infrastructure or frameworks.
- **`infrastructure/`**: adapters that implement the ports: asyncpg Postgres repositories,
  Qdrant vector store, OpenAI embeddings, and the OpenAI LLM adapter (structured outputs
  parsed into domain models).
- **`rag/`**: `ingestion/` (markdown loader with YAML frontmatter → token-aware chunker →
  metadata → Qdrant) and `retrieval/` (`Retriever`: embed → vector search with metadata
  filters → optional lexical rerank over `top_k * rerank_multiplier` candidates).
- **`agent/`**: tools and the LangGraph graphs (details below).

**The core design rule:** static knowledge (how to investigate a kind of problem) comes
from RAG over `knowledge/`. Live system state comes from tool calls. Keep the two separate.

### Knowledge corpus

`knowledge/{runbooks,architecture,incidents}/*.md` are hand-written docs for a fictional
food-delivery platform. Each starts with YAML frontmatter (`title`, `type`, `service`,
`topic`, `severity`). The frontmatter is copied into every chunk's metadata, and retrieval
filters on those fields. Retrieval-quality integration tests depend on this content, so
edits to it can break them.

### Agent tools (`agent/tools/`)

Each tool is a class with `ClassVar`s `name`, `description`, `args_schema` (a Pydantic
model) and `async run(args) -> BaseModel`. `ToolRegistry` looks tools up by name, and
`build_default_registry` wires all six tools. The RAG tools (`search_runbooks`,
`search_incidents`) wrap `Retriever`. The live tools (`query_prometheus`, `search_logs`,
`inspect_kafka`, `check_deployments`) depend on `*ClientProtocol` interfaces that have no real
implementation yet; those live clients are future work. Infrastructure calls go through
`run_with_timeout`, which turns timeouts and exceptions into `ToolTimeoutError` or
`ToolExecutionError`.

### LangGraph graphs (`agent/graph/`)

The graph is split across files: `state.py` (TypedDict state + `initial_*_state`),
`nodes.py` (callable node classes; dependencies are injected through `__init__`), `edges.py`
(wiring), `routing.py` (conditional routing), `playbook.py` (tool plans), and `graph.py`
(the `build_*` functions).

- **v1** `build_investigation_graph(retriever, llm)`: linear retrieve_context → analyze →
  generate_report.
- **v2** `build_agent_graph(llm, tool_registry)`: classify_incident (LLM free-text label) →
  plan_investigation (keyword match in `playbook.py` maps the label to an ordered tool list)
  → execute_tools (pops **one** tool per iteration; tool args are built deterministically
  from the incident by `build_tool_args`) → evaluate_evidence (LLM yes/no via
  `LLMPort.confirm`) → loops back to execute_tools, or goes on to root_cause_analysis →
  recommendation.
  `route_after_evaluate_evidence` stops the loop when evidence is sufficient, the plan is
  empty, or `iteration >= MAX_AGENT_ITERATIONS`. That cap is what guarantees termination.
- Nodes never raise on tool failure. An unregistered tool or a `ToolExecutionError` is
  recorded as an `Evidence` item describing the failure.
- Adding a tool means updating the registry, `EVIDENCE_SOURCE_BY_TOOL`, `build_tool_args`,
  and any playbook entries in `playbook.py`.

## Project status

The domain, persistence, RAG, LLM adapter, tools, and both agent graphs are built. Not built
yet: the application service that connects the agent to the domain, FastAPI, live
Prometheus/Loki/Kafka/deployment clients, human approval, evals, observability, the Kafka
worker, Docker Compose, and CI. The README checklist is the source of truth. `notes/` is
gitignored and holds local planning docs (development plan and phase order).
