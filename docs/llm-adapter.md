# LLM adapter

`OpenAIAdapter` (`infrastructure/llm/openai_adapter.py`) implements `LLMPort`. It turns
prompts into domain objects using OpenAI's chat completions API.

| `LLMPort` method | Returns | How |
|---|---|---|
| `generate_finding(prompt)` | `Finding` | Structured output (`chat.completions.parse`) with `FindingSchema` |
| `generate_recommendation(prompt)` | `Recommendation` | Structured output with `RecommendationSchema` |
| `generate_investigation_report(prompt)` | `InvestigationReport` | Structured output with `InvestigationReportSchema` |
| `classify(prompt)` | `str` | Plain completion; the text is stripped of surrounding whitespace |
| `confirm(prompt)` | `bool` | Structured output with a one-field `{answer: bool}` schema |

**Structured outputs.** The schemas in `structured_output.py` are Pydantic models that
the OpenAI SDK turns into a JSON schema the model must follow. Each has `to_domain()`,
which builds the real domain object, so domain validation runs on every LLM response. A
`FindingSchema` confidence outside `[0, 1]` is rejected by the schema itself.

**Each call is a single user message.** There is no system prompt, no conversation
history, and no temperature setting, so the model's defaults apply.

**Failure behavior:**

- If a structured response has no parsed content (for example the model refused), the
  adapter raises `LLMResponseError`. If a `classify()` response has no text, it raises
  the same error.
- If the parsed content breaks a domain rule (for example a blank `action`), the domain
  constructor raises its `DomainError`.
- Network and API errors from the OpenAI SDK pass through unchanged. The adapter adds no
  retries or timeouts of its own; only the SDK's built-in defaults apply.
- None of these are caught by the graph nodes. An LLM failure stops the whole
  investigation ([agent.md: failure handling](agent.md#failure-handling)).

**Model and keys.** `OpenAIAdapter.from_settings()` uses `INCIDENTIQ_LLM_MODEL` (default
`gpt-4o-mini`) and `INCIDENTIQ_OPENAI_API_KEY`. Embeddings come from
`OpenAIEmbeddingAdapter` with `INCIDENTIQ_EMBEDDING_MODEL` (default
`text-embedding-3-small`).
