# Agent: tools and investigation graphs

## Agent tools

Tools are how the v2 agent gathers evidence. They live in `agent/tools/`.

### Tool contract

Every tool is a class with three class attributes and one method:

| Member | Purpose |
|---|---|
| `name` | Unique identifier, used by the registry and the playbooks |
| `description` | Human-readable summary |
| `args_schema` | Pydantic model that validates the tool's arguments |
| `async run(args) -> BaseModel` | Runs the tool and returns a typed Pydantic result |

`ToolRegistry` maps names to tools. `get(name)` returns `None` for an unknown name
rather than raising. `build_default_registry()` creates all six tools from a `Retriever`
and the four live-system clients.

### The six tools

| Tool | Backed by | Arguments | Result | Today |
|---|---|---|---|---|
| `search_runbooks` | `Retriever`, filter `type=runbook` (+ optional `service`) | `query`, `service?`, `top_k` (1–10, default 3) | Matches: `source_path`, `title`, `text`, `score` | Works |
| `search_incidents` | `Retriever`, filter `type=incident` (+ optional `service`) | `query`, `service?`, `top_k` (1–10, default 3) | Matches, plus `severity` and `status` | Works |
| `query_prometheus` | `PrometheusClientProtocol.instant_query` | `promql` (non-empty) | Samples: labels + value | Interface only |
| `search_logs` | `LokiClientProtocol` | `logql` (non-empty), `limit` (1–500, default 50) | Entries: timestamp, message, labels | Interface only |
| `inspect_kafka` | `KafkaInspectorProtocol` | `consumer_group` (non-empty) | Lag per topic and partition | Interface only |
| `check_deployments` | `DeploymentClientProtocol.recent_deployments` | `service` (non-empty), `limit` (1–50, default 5) | Deployments: version, time, status | Interface only |

All six tools are read-only. None of them can change a production system.

### Timeouts and errors

The four live tools wrap their client call in `run_with_timeout()`
(`agent/tools/execution.py`):

- The call gets `DEFAULT_TOOL_TIMEOUT_SECONDS` (15 s) unless the tool was built with a
  different value. Going over raises `ToolTimeoutError`.
- Any other exception from the client is wrapped in `ToolExecutionError`, with the tool
  name in the message. `ToolTimeoutError` is a subclass of `ToolExecutionError`, so
  callers can catch both with one `except`.

The two RAG tools do **not** use `run_with_timeout`. An exception from the embedder or
Qdrant escapes them as-is, which the agent does not catch ([failure handling](#failure-handling)).

## Investigation graphs

There are two LangGraph graphs, built in `agent/graph/graph.py`. Each node is a small
class whose dependencies (LLM, retriever, registry) are passed to its constructor. A node
receives the current state and returns only the keys it changes.

### v1: linear pipeline

`build_investigation_graph(retriever, llm)`. State: `InvestigationState`.

```mermaid
flowchart LR
    S([START]) --> R[retrieve_context] --> A[analyze] --> G[generate_report] --> E([END])
```

| Node | Does | LLM calls |
|---|---|---|
| `retrieve_context` | Retrieves the top 5 chunks for `"{title}\n{description}"`, with **no filters**, so runbooks, architecture docs, and incidents all compete | 0 (1 embedding) |
| `analyze` | Sends the incident (title, description, service, severity) and the chunk texts; asks for one most-likely-cause finding with a confidence | 1 |
| `generate_report` | Sends the incident, chunk texts, and findings; asks for a full report with summary, root cause, findings, and an optional recommendation | 1 |

Output: `findings` (one finding from `analyze`) and `report`. The report's own `findings`
list is generated again by the LLM inside the report; it is not the `analyze` finding
copied over.

### v2: agent with a tool loop

`build_agent_graph(llm, tool_registry)`. State: `AgentState`.

```mermaid
flowchart TB
    S([START]) --> C[classify_incident]
    C --> P[plan_investigation]
    P --> X[execute_tools]
    X --> V[evaluate_evidence]
    V -->|"not sufficient AND plan not empty AND iteration < 10"| X
    V -->|otherwise| RC[root_cause_analysis]
    RC --> RE[recommendation]
    RE --> E([END])
```

**State (`AgentState`):**

| Key | Type | Set by |
|---|---|---|
| `incident` | `Incident` | Caller (`initial_agent_state`) |
| `classification` | `str` | `classify_incident` |
| `planned_tools` | `list[str]` | `plan_investigation`; `execute_tools` removes one per run |
| `evidence` | `list[Evidence]` | `execute_tools` appends one per run |
| `findings` | `list[Finding]` | `root_cause_analysis` |
| `recommendation` | `Recommendation \| None` | `recommendation` |
| `iteration` | `int` | `execute_tools` adds 1 per run |
| `sufficient` | `bool` | `evaluate_evidence` |

**Nodes:**

1. **`classify_incident`** asks the LLM for a short lowercase, hyphenated label such as
   `kafka-consumer-lag`, `database-connection-exhaustion`, `redis-memory-pressure`,
   `kubernetes-crashloop`, `deployment-regression`, or `unknown`, and nothing else. The
   reply is stored as-is; it is not checked against that list.
2. **`plan_investigation`** maps the label to an ordered tool list ([playbooks](#playbooks-and-tool-arguments-playbookpy)). No LLM
   call.
3. **`execute_tools`** removes the **first** planned tool, builds its arguments, runs it,
   and appends one `Evidence` item. Exactly one tool runs per pass.
4. **`evaluate_evidence`** sends the incident title, classification, and all evidence so
   far, and asks a yes/no question: is this enough to determine the root cause?
5. **`root_cause_analysis`** sends the incident, classification, and all evidence, and
   asks for one root-cause finding with a confidence.
6. **`recommendation`** sends the incident title and the findings (description and
   confidence), and asks for a remediation action with a rationale. **The evidence is
   not included in this prompt.**

### Playbooks and tool arguments (`playbook.py`)

`plan_for_classification()` lowercases the label and checks these keywords **in this
order**. The first keyword found anywhere in the label wins:

| Keyword in label | Plan |
|---|---|
| `kafka` | `search_runbooks` → `inspect_kafka` |
| `database`, `postgres`, `redis`, `latency` | `search_runbooks` → `query_prometheus` |
| `kubernetes`, `crashloop`, `deployment` | `search_runbooks` → `check_deployments` |
| `error` | `search_runbooks` → `search_logs` |
| *(no match)* | `search_runbooks` → `search_incidents` |

Because order matters, a label like `kafka-deployment-error` gets the Kafka plan.
Matching is by substring, so `redis-memory-pressure` matches `redis`, and a label such
as `payment-timeout` falls through to the default plan.

`build_tool_args()` builds each tool's arguments from the incident alone. The LLM never
chooses arguments:

| Tool | Arguments built |
|---|---|
| `search_runbooks` | `query = "{title}. {description}"`, `service = incident.service` |
| `search_incidents` | Same query, `service = incident.service` |
| `query_prometheus` | `promql = up{service="<service>"}` |
| `search_logs` | `logql = {service="<service>"}` |
| `inspect_kafka` | `consumer_group = "<service>-consumers"` |
| `check_deployments` | `service = incident.service` |

The PromQL and LogQL queries are placeholders: they check whether the service is up and
fetch its logs, not anything specific to the incident.

`EVIDENCE_SOURCE_BY_TOOL` maps each tool to the `EvidenceSource` recorded on its
evidence.

### Termination

`route_after_evaluate_evidence()` sends the graph to `root_cause_analysis` as soon as
**any** of these is true:

1. `sufficient` is `True` (the LLM said the evidence is enough),
2. `iteration >= MAX_AGENT_ITERATIONS` (10), or
3. `planned_tools` is empty.

Otherwise it loops back to `execute_tools`. Every pass through `execute_tools` increases
`iteration` by one, even when the plan is already empty, so the loop always ends.

**In practice the loop is bounded by plan length, not the cap.** Every playbook has two
tools, so a run executes one or two tools:

| Evidence after tool 1 | Tools run | LLM calls in the run |
|---|---|---|
| Judged sufficient | 1 | 4: classify, confirm, finding, recommendation |
| Judged insufficient | 2 | 5: classify, confirm ×2, finding, recommendation |

The 10-iteration cap is a safety net for longer or dynamic plans in the future.

### Failure handling

| Failure | Where | Behavior |
|---|---|---|
| Planned tool not in the registry | `execute_tools` | Records an `Evidence` saying the tool is not registered. The run continues. |
| Live tool timeout or client error | `execute_tools` | `ToolExecutionError` is caught. Records an `Evidence` with summary `"<tool> failed"` and the error text. The run continues. |
| Tool runs but finds nothing | `execute_tools` | Recorded as normal evidence whose content is an empty result, e.g. `{"matches":[]}`. Nothing marks it as empty. |
| Embedder or Qdrant error inside a RAG tool | `execute_tools` | **Not caught.** The graph raises and the run is lost. |
| Registered tool with no argument builder | `build_tool_args` | `ValueError`, **not caught**. The graph raises. |
| Any LLM error (`LLMResponseError`, SDK error, `DomainError` from the response) | Any LLM node | **Not caught.** The graph raises. |

Nothing is checkpointed, so a failed run cannot resume; it must start again from the
beginning.

### Unknown evidence source

If a tool name is missing from `EVIDENCE_SOURCE_BY_TOOL`, its evidence is labeled
`runbook` by default. This cannot happen with the six built-in tools.
