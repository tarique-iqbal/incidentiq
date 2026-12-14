# Configuration

`config/settings.py` defines `Settings` with Pydantic Settings. Every field is read from
an environment variable with the `INCIDENTIQ_` prefix, or from `.env`. Unknown variables
are ignored.

| Variable | Default | Validation |
|---|---|---|
| `INCIDENTIQ_ENV` | `development` | One of `development`, `staging`, `production`, `test` |
| `INCIDENTIQ_LOG_LEVEL` | `INFO` | Standard logging level name |
| `INCIDENTIQ_API_HOST` | `0.0.0.0` | — |
| `INCIDENTIQ_API_PORT` | `8000` | 1–65535 |
| `INCIDENTIQ_POSTGRES_DSN` | `postgresql://incidentiq:incidentiq@localhost:5432/incidentiq` | — |
| `INCIDENTIQ_OPENAI_API_KEY` | empty | — |
| `INCIDENTIQ_EMBEDDING_MODEL` | `text-embedding-3-small` | — |
| `INCIDENTIQ_LLM_MODEL` | `gpt-4o-mini` | — |
| `INCIDENTIQ_QDRANT_URL` | `http://localhost:6333` | — |
| `INCIDENTIQ_QDRANT_COLLECTION` | `incidentiq-knowledge` | — |
| `INCIDENTIQ_CHUNK_SIZE_TOKENS` | `400` | ≥ 1 |
| `INCIDENTIQ_CHUNK_OVERLAP_TOKENS` | `50` | ≥ 0 and less than chunk size |

`config/constants.py` holds fixed limits that are not configurable through the
environment:

| Constant | Value | Used by |
|---|---|---|
| `MAX_AGENT_ITERATIONS` | 10 | v2 routing |
| `DEFAULT_TOOL_TIMEOUT_SECONDS` | 15 | Live tools |
| `DEFAULT_REQUEST_TIMEOUT_SECONDS` | 30 | Nothing yet |
| `MAX_TOKEN_BUDGET` | 50,000 | Nothing yet |

`config/logging.py` has `configure_logging(settings)`, but nothing calls it and no module
writes logs yet.
