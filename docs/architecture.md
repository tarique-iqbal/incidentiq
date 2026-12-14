# Architecture

IncidentIQ uses a hexagonal (ports and adapters) architecture. All code lives under
`src/incidentiq/`.

```mermaid
flowchart TB
    subgraph agentLayer["agent/"]
        agentGraph["graph/ — LangGraph v1 & v2"]
        agentTools["tools/ — 6 tools + registry"]
    end
    subgraph ragLayer["rag/"]
        ragIngestion["ingestion/ — load, chunk, embed, index"]
        ragRetrieval["retrieval/ — embed, search, filter, rerank"]
    end
    subgraph domainLayer["domain/"]
        domainEntities["entities & value objects"]
        domainPorts["ports/ (abstract interfaces)"]
    end
    subgraph infraLayer["infrastructure/"]
        infraPg["persistence/ — asyncpg"]
        infraQdrant["vector_store/ — Qdrant"]
        infraEmb["embeddings/ — OpenAI"]
        infraLlm["llm/ — OpenAI structured outputs"]
    end

    agentGraph --> agentTools
    agentGraph --> domainPorts
    agentTools --> ragRetrieval
    ragRetrieval --> domainPorts
    ragIngestion --> domainPorts
    infraLayer -. implements .-> domainPorts
```

| Layer | Package | Responsibility | May depend on |
|---|---|---|---|
| Domain | `domain/` | Entities, value objects, invariants, state machines, ports | Python standard library only |
| Infrastructure | `infrastructure/` | Adapters implementing ports: Postgres, Qdrant, OpenAI | Domain, config, third-party SDKs |
| RAG | `rag/` | Ingestion pipeline and retriever | Domain ports |
| Agent | `agent/` | Tools and LangGraph investigation graphs | Domain, RAG, LangGraph, Pydantic |
| Config | `config/` | Settings, constants, logging setup | Pydantic Settings |

**Dependency rule.** `domain/` imports nothing from other layers or from frameworks.
Every external system is reached through an abstract port (`ABC`) defined in
`domain/ports/`, and the adapters in `infrastructure/` implement those ports. This is
what lets every unit test run against small hand-written fakes instead of real services.

**Two kinds of interface.** Ports for core capabilities are abstract base classes in
`domain/ports/`: `IncidentRepository`, `InvestigationRepository`, `LLMPort`,
`EmbeddingPort`, `VectorStorePort`, `DocumentLoaderPort`. The live-tool clients are
`typing.Protocol`s defined next to each tool in `agent/tools/` (for example
`PrometheusClientProtocol`). They are matched structurally, so a future client does not
need to inherit from anything.

**Async throughout.** Every I/O boundary is `async`: repositories, embeddings, vector
search, LLM calls, tool runs, and graph nodes. The one exception is
`DocumentLoaderPort.load_all()`, which reads local files synchronously.
