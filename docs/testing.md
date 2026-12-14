# Testing and quality gates

| Command | What runs |
|---|---|
| `make test` | 179 unit tests. No network, Docker, or API key needed. Runs in about 5 seconds. |
| `make test-integration` | 26 integration tests. Need Docker, and most need `INCIDENTIQ_OPENAI_API_KEY`. |
| `make lint` | Ruff (`E`, `F`, `I`, `UP`, `B`, `SIM`; line length 100) |
| `make typecheck` | mypy in strict mode on `src/` |
| `make check` | Lint, typecheck, and unit tests together |

**Unit tests** mirror the `src/` layout. They use hand-written fakes that subclass the
domain ports (`_FakeLLM(LLMPort)`, `_FakeVectorStore(VectorStorePort)`, and so on)
rather than mocking libraries. `tests/conftest.py` removes every `INCIDENTIQ_*`
environment variable before each test, so no test depends on the developer's shell.

**Integration tests** (`tests/integration/`, marker `integration`):

| File | Needs | Checks |
|---|---|---|
| `test_postgres.py` | Docker | Repository round-trips against a real Postgres container |
| `test_vector_store.py` | Docker | Indexing and search against a real Qdrant container, including chunk size and overlap |
| `test_retrieval_quality.py` | Docker + API key | Five questions, each expecting a specific runbook as the top result with real embeddings |
| `test_llm.py` | API key | Live structured-output calls for a finding, a recommendation, and a report. `classify` and `confirm` are not covered here. |
| `test_agent_graph.py` | Docker + API key | Both graphs end to end on five scenarios: Kafka lag, DB exhaustion, Redis OOM, payment crashloop, unknown. Live tools are fakes. |

The agent-graph tests check that each output is present: a classification, at least
one evidence item, at least one finding, and a recommendation (v2); or retrieved context,
findings, and a report with a summary and root cause (v1). They do not check what the
evidence says or whether the answer is correct. Measuring quality is the job of the
planned evaluation suite (Phase 13).
