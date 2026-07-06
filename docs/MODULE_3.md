# Module 3 — RAG Knowledge Base

A retrieval-augmented knowledge system over packaging-machine manuals. An operator
question is embedded and matched against chunked manual sections in Qdrant;
`search_manuals(query)` returns the relevant passages with metadata and a
similarity score. Built with Qdrant, Sentence Transformers and LangChain.

## Pipeline & folder structure

```
docs/manuals/                      # the corpus (Markdown machine manuals)
├── cartoner_cx200.md
├── rotary_filler_rf500.md
└── palletizer_pl900.md

app/rag/
├── config.py            # RagSettings: model, chunk_size/overlap, top_k, collection
├── loader.py            # ManualLoader  -> LangChain Documents + metadata   (LOADER)
├── splitter.py          # ManualSplitter: markdown-header + recursive split (SPLITTER)
├── embeddings.py        # Embedder protocol + SentenceTransformerEmbedder   (EMBEDDINGS)
├── vector_store.py      # QdrantVectorStore: create/upsert/search           (VECTOR STORE)
├── retriever.py         # ManualRetriever: embed query -> search -> DTOs    (RETRIEVER)
├── pipeline.py          # builders that wire the concrete/production objects
└── ingest.py            # run_ingestion(): load->split->embed->upsert (CLI)

app/services/knowledge_service.py  # search_manuals(query) entrypoint
app/schemas/rag.py                 # RetrievedChunk DTO (text + metadata + score)
tests/test_rag.py                  # end-to-end pipeline tests (in-memory Qdrant)
```

Data flow:

```
Manuals ─ManualLoader→ Documents ─ManualSplitter→ chunks
        ─Embedder→ vectors ─QdrantVectorStore.upsert→ Qdrant collection
Query ─Embedder→ vector ─QdrantVectorStore.search→ hits ─ManualRetriever→ RetrievedChunk[]
```

The layers mirror the rest of the app: the retriever/service depend on the
`Embedder` *protocol* and the `QdrantVectorStore`, not on torch or a live server,
so the whole pipeline is unit-testable with an in-memory Qdrant and a fake
embedder.

## Design choices explained

### Chunk size — 800 characters
Chunks must fit the embedding model's input window and stay semantically focused.
`all-MiniLM-L6-v2` truncates input beyond ~256 tokens (roughly 1000–1200
characters). 800 characters sits safely below that limit (no silent truncation)
while still holding a complete manual sub-section such as a single fault block.
Smaller chunks (e.g. 200 chars) fragment procedures and hurt answer quality;
larger chunks dilute the embedding with unrelated text and lower retrieval
precision.

### Overlap — 120 characters (~15%)
Adjacent chunks share 120 characters so a sentence or fault description that lands
on a boundary is still fully present in at least one chunk. ~10–20% is the common
sweet spot: enough to preserve cross-boundary context without materially
duplicating the corpus or biasing similarity.

### Embedding model — sentence-transformers/all-MiniLM-L6-v2
A 384-dimensional, 22M-parameter bi-encoder. Chosen because it is fast on CPU (no
GPU required), memory-light, and a strong general-purpose semantic-search model
for short technical passages. Embeddings are **L2-normalized**, so cosine
similarity reduces to a dot product and aligns with Qdrant's `COSINE` distance.
The model name and dimension are configurable via `RAG_EMBEDDING_MODEL` /
`RAG_EMBEDDING_DIM`, so upgrading to a larger model later is a config change, not
a code change.

### Retriever strategy — dense top-k cosine with optional filtering
* **Dense semantic retrieval** (bi-encoder + cosine) rather than keyword search,
  so a paraphrased question ("bottles aren't filling enough") matches manual
  wording ("underfill detected") without shared keywords.
* **top-k = 4** by default: enough passages for an LLM to synthesize a grounded
  answer while staying within the prompt budget and excluding low-relevance noise.
* **Score threshold** (optional) drops weak matches below a configurable cosine
  floor.
* **Metadata filtering** at the vector-store level scopes a search to one machine
  family (`machine_type="Filler"`), combining structured filters with semantic
  search.

### Section-aware chunking
Splitting is two-stage: `MarkdownHeaderTextSplitter` first breaks each manual on
its `#/##/###` headers (keeping a whole fault block together and recording the
header path), then `RecursiveCharacterTextSplitter` enforces the character budget
on any oversized section. Every chunk carries `source`, `machine_type`, `model`,
a `section_label` (e.g. "Troubleshooting > Fault E-205: Glue temperature out of
range") and a global `chunk_index` for citation.

## `search_manuals(query)` — the API

```python
from app.services import KnowledgeService

results = knowledge_service.search_manuals(
    "glue temperature out of range fault",
    top_k=3,                 # optional override
    machine_type="Cartoner", # optional metadata filter
)
# -> list[RetrievedChunk]: text, source, machine_type, model, section, chunk_index, score
```

## Run it

```bash
docker compose up -d qdrant                 # start the vector DB
python -m app.rag.ingest                    # load->split->embed->upsert (downloads the model once)
python -c "from app.rag.pipeline import build_knowledge_service as b; \
[print(round(c.score,3), c.source, '|', c.section) for c in b().search_manuals('why is my carton seal weak')]"
```

## Testing

```bash
pytest -v tests/test_rag.py
```

The suite runs the **entire** pipeline against an in-memory Qdrant
(`QdrantClient(":memory:")`) with a deterministic hashed-bag-of-words
`FakeEmbedder` — no server, no torch, no model download. It verifies chunk
counts, chunk-size bounds and metadata, that the right manual is retrieved,
metadata/score presence, descending score order, and the `machine_type` filter.
The fake embedder captures lexical overlap; the real model additionally captures
paraphrase — hence test queries use words present in the target section.

## Example queries and expected outputs

Real output from the pipeline over the seed corpus (30 chunks). Scores shown are
from the lexical fake embedder used in tests; the production model yields
different absolute values but the same ranking behaviour.

Query: **"glue temperature out of range fault"**
```json
{
  "source": "cartoner_cx200.md",
  "machine_type": "Cartoner",
  "model": "CX-200",
  "section": "Troubleshooting > Fault E-205: Glue temperature out of range",
  "score": 0.3278,
  "text": "### Fault E-205: Glue temperature out of range The hot-melt tank is outside the 155 to 165 degree Celsius window..."
}
```

Query: **"underfill bottles below target volume"**
```json
{
  "source": "rotary_filler_rf500.md",
  "machine_type": "Filler",
  "model": "RF-500",
  "section": "Troubleshooting > Fault F-120: Underfill detected",
  "score": 0.2887,
  "text": "### Fault F-120: Underfill detected Filled bottles are below target volume. Air in the piston is the usual cause..."
}
```

Query: **"how do I fix a dropped case gripper vacuum"**
```json
{
  "source": "palletizer_pl900.md",
  "machine_type": "Palletizer",
  "model": "PL-900",
  "section": "Troubleshooting > Fault P-150: Gripper vacuum loss",
  "score": 0.4588,
  "text": "### Fault P-150: Gripper vacuum loss The vacuum gripper dropped a case. Check vacuum pump pressure..."
}
```

Each result carries the source manual, machine type/model, section label and a
cosine similarity — everything an agent needs to answer *and* cite.

## How this plugs into later modules

Module 4 wraps `search_manuals` as a `search_manuals` MCP tool alongside the
Module 2 machine-data tools. The LangGraph agent then combines *live data*
("machine 5 is overheating") with *manual knowledge* ("Fault E-205 says check the
thermocouple") to give grounded, cited answers.

## Git commit message

```
feat: Module 3 — RAG knowledge base for machine manuals

Add a Qdrant + Sentence Transformers + LangChain retrieval pipeline: manual
loader (LangChain Documents), section-aware splitter (markdown-header +
recursive, 800/120), Embedder protocol with a SentenceTransformer impl,
Qdrant vector store (cosine, metadata filter), ManualRetriever and
KnowledgeService.search_manuals returning chunks + metadata + score. Include
a sample manual corpus, an ingestion CLI, and end-to-end tests on in-memory
Qdrant with a fake embedder (no server/torch needed).
```
