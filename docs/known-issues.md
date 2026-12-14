# Known issues and limitations

These are real behaviors of the current code, not style notes. Each says what happens and
why it matters.

## v2 never retrieves a runbook (bug)

`build_tool_args` passes `service = incident.service` to `search_runbooks`. Incidents use
application service names (`order-service`), but runbooks are tagged with component
names (`kafka`, `postgres`, …). Because the filter is exact-match, the search always
returns no runbooks. Every playbook runs `search_runbooks` first, so the v2 agent works
without runbooks in every scenario. The integration tests do not notice, because an
empty result still counts as evidence. Introduced in Phase 8 (the LangGraph agent).

Fix options: stop passing `service` for `search_runbooks` and rely on semantic search
across all runbooks (simplest), or map each application service to the components it
depends on (more precise, but the mapping must be kept in sync with the docs). Either way,
an integration check that the runbook evidence has at least one match would stop this
from coming back.

## Evidence is not judged for quality

- An empty result is stored as normal evidence; no flag marks it as empty.
- A failed tool produces evidence that reads `"<tool> failed"`, which the LLM then sees
  as part of "evidence collected".
- Nothing checks that the root-cause finding actually relies on the evidence.
  `Finding.supporting_evidence` exists in the domain, but the LLM schema has no such
  field, so findings from the agent always have it empty.

## The LLM can turn off human approval

`RecommendationSchema` exposes `requires_approval` to the model, with a default of
`True`. The model is allowed to return `false`, and the adapter passes that through. For
a system whose safety rests on human approval, that flag should probably be set by code,
not by the model.

## Some failures stop the whole run

LLM errors, embedder or Qdrant errors inside the RAG tools, and a missing argument
builder are not caught ([agent.md: failure handling](agent.md#failure-handling)). There are no retries at the application level and
no checkpointing, so one transient failure loses the whole investigation.

## Prompts can grow without limit

Evidence content is the full JSON of each tool result, including whole chunk texts.
Nothing trims it, and `MAX_TOKEN_BUDGET` is defined but not enforced. Today the evidence
is small (at most two tools), but longer plans or bigger results could exceed the
model's context window.

## Retrieval reaches less of the corpus than intended

- No v2 tool searches architecture docs; only v1's unfiltered search can return them.
- `search_incidents` runs only when no playbook keyword matches the classification.
- The reranker is never used outside unit tests.

## Classification is fragile

The classifier's reply is free text and is not checked. If the model adds anything
extra (quotes, a sentence, a different spelling), the substring matching still usually
works, but a reply that mentions two categories gets whichever keyword comes first in
the playbook table, not the best fit.

## Ingestion leaves stale chunks

Ingestion only adds and overwrites. Chunks from deleted documents, or from the tail of
a document that got shorter, stay in the collection and can still be retrieved.

## Unused pieces

`configure_logging`, `DEFAULT_REQUEST_TIMEOUT_SECONDS`, `MAX_TOKEN_BUDGET`, and the API
host and port settings exist but nothing uses them yet. They are there for later phases.
