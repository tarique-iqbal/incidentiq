# RAG: knowledge corpus, ingestion, and retrieval

## Knowledge corpus

`knowledge/` holds 25 hand-written markdown documents about a fictional food-delivery
platform. They are the only content the RAG layer can retrieve.

| Folder | Count | Content |
|---|---|---|
| `runbooks/` | 10 | Step-by-step procedures: Kafka consumer lag and rebalance, Postgres connection pool and high CPU, Redis memory pressure, Kubernetes crashloop and OOM, high API latency, high error rate, deployment rollback |
| `architecture/` | 9 | System overview, per-service docs (order, payment, restaurant, identity, notification), and Kafka, database, and Kubernetes topology |
| `incidents/` | 6 | Postmortems `INC-001`–`INC-006`: DB connection exhaustion, Kafka lag, Redis OOM, Kubernetes crashloop, payment timeout, deployment regression |

Every document starts with YAML frontmatter, for example:

```yaml
---
title: Kafka Consumer Lag
type: runbook
service: kafka
topic: consumer-lag
severity: high
---
```

The frontmatter is copied onto every chunk and drives retrieval filters ([filters](#filters-filterspy)).
**The `service` field means different things in different folders**, and this matters
for filtering:

| Doc type | `service` values used | Meaning |
|---|---|---|
| `runbook` | `kafka`, `kubernetes`, `postgres`, `redis`, `platform` | Infrastructure component |
| `incident` | `order-service`, `payment-service`, `notification-service` | Application service affected |
| `architecture` | A mix of both | The service or component described |

The retrieval-quality integration test expects specific runbooks to rank first for
specific questions, so editing the corpus can break that test.

## RAG ingestion

Ingestion turns the knowledge corpus into searchable vectors. It is implemented in
`rag/ingestion/` and runs as one call to `IngestionPipeline.run()`.

```mermaid
flowchart LR
    A["knowledge/**/*.md"] --> B[MarkdownDocumentLoader]
    B -->|"RawDocument: path, frontmatter, body"| C[TokenChunker]
    C -->|chunks| D[build_chunk_metadata]
    D --> E[EmbeddingPort.embed]
    E --> F[VectorStorePort.ensure_collection]
    F --> G[VectorStorePort.upsert]
```

### Loading (`loader.py`)

- `MarkdownDocumentLoader(root)` reads every `*.md` file under `root`, recursively, in
  sorted path order, so the order is the same on every run.
- Frontmatter is recognized only if the file's **first line** is `---`. The loader then
  looks for the next `---` line and parses everything between them with
  `yaml.safe_load`.
- No opening `---`, or no closing `---`: the whole file is the body and the frontmatter
  is `{}`.
- Frontmatter that parses to something other than a mapping (for example a YAML list)
  raises `ValueError`, which stops the whole ingestion run.
- The document's `path` is relative to `root`, for example `runbooks/kafka-consumer-lag.md`.

### Chunking (`chunker.py`)

`TokenChunker` splits text into windows measured in tokens, using tiktoken's
`cl100k_base` encoding.

- Defaults come from settings: 400 tokens per chunk, 50 tokens of overlap. Overlap must
  be smaller than chunk size, which both the chunker and `Settings` enforce.
- Empty or whitespace-only text produces no chunks.
- Text of at most `chunk_size` tokens becomes exactly one chunk: the stripped original
  text, not re-decoded tokens.
- Longer text is cut into windows starting every `chunk_size − overlap` tokens (350 by
  default). The last window may be shorter. Each window is decoded back to text.
- Cuts happen at token boundaries only. They ignore sentences, markdown headings, and
  code blocks, so a chunk can start or end mid-sentence.

### Metadata and IDs (`metadata.py`, `pipeline.py`)

Each chunk's payload is the document's frontmatter plus four fields:

| Field | Value |
|---|---|
| `source_path` | Document path relative to the knowledge root |
| `chunk_index` | Position of this chunk within its document, from 0 |
| `total_chunks` | Number of chunks in the document |
| `text` | The chunk text itself |

If frontmatter contains a key with one of these names, the pipeline's value wins.

Each chunk ID is a UUID5 derived from `"{source_path}::{chunk_index}"` under a fixed
namespace. The same document and chunk position always get the same ID.

### Embedding and indexing behavior

- All chunks from all documents are embedded in **one** `embed()` call.
- The vector dimension is taken from the first returned vector, and
  `ensure_collection()` creates the Qdrant collection (cosine distance) only if it does
  not already exist.
- Points are written with `upsert`, so **re-running ingestion is idempotent**: unchanged
  chunks are overwritten in place, with no duplicates.
- Ingestion never deletes anything. If a document is removed, or shrinks so it produces
  fewer chunks, its old chunks stay in the collection and can still be retrieved.
- `run()` returns the number of chunks indexed. With no non-empty documents, it returns
  `0` and does not touch the vector store.

## RAG retrieval

`Retriever.retrieve(question, filters=None, top_k=None)` in `rag/retrieval/retriever.py`
returns the chunks most relevant to a question.

### Algorithm

1. Embed the question (one `embed()` call).
2. Choose the number of candidates. With a reranker: `top_k × rerank_multiplier`
   (defaults 5 × 3 = 15). Without one: `top_k`.
3. Search the vector store for that many nearest chunks, with the metadata filters
   applied **inside** the search, not afterwards.
4. If a reranker is configured, reorder the candidates.
5. Return the first `top_k` results.

`top_k` passed to `retrieve()` overrides the default set in the constructor.

### Filters (`filters.py`)

`RetrievalFilters` has three optional fields, `type`, `service`, and `topic`. Each field
that is set becomes an **exact-match** condition on the chunk payload, and all set fields
must match (logical AND). Fields left as `None` are not filtered. There is no partial,
case-insensitive, or "any of" matching.

### Reranking (`reranker.py`)

The `Reranker` blends the vector similarity score with plain keyword overlap:

```
combined = (1 − w) × vector_score + w × keyword_overlap
keyword_overlap = |query terms ∩ chunk terms| / |query terms|
```

- `w` is `keyword_weight`, default `0.3`, and must be within `[0, 1]`.
- Terms are lowercase alphanumeric runs (`[a-z0-9]+`), compared as sets, so repeated
  words count once.
- Results are sorted by combined score, highest first.

**Note:** the reranker is optional and nothing outside the unit tests constructs one. The
integration tests, and therefore every end-to-end run today, use pure vector search.
