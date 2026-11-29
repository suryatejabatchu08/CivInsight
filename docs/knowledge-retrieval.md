# Knowledge and retrieval

## Source acquisition

| Source | Findings |
| --- | --- |
| Bundled CSV | Reproducible initial corpus. It contains 3,400 rows and 3,397 distinct schemes. The CSV has no named-state, source URL, status, or verification date columns. Its `level` column provides Central or State jurisdiction. |
| Hugging Face | The historical extractor used the PDF collection attributed to myScheme. The separately preserved eight-row JSON extraction and the checked-in 3,400-row CSV have different formats. The CSV's upstream revision is undocumented. [Dataset card](https://huggingface.co/datasets/shrijayan/gov_myscheme) |
| Official myScheme / API Setu | The citizen portal provides scheme discovery and application guidance. API Setu lists a myScheme service collection and grants API access after publisher approval. No approved credentials were available for this implementation. [Portal](https://www.myscheme.gov.in/) · [API collection](https://directory.apisetu.gov.in/api-collection/myscheme) · [Subscription process](https://docs.apisetu.gov.in/document-central/explore-apisetu/Overview.html) |
| data.gov.in | The Open Government Data platform supplies department-published datasets and APIs. The investigation found no documented equivalent feed with nationwide scheme descriptions, eligibility and application details. [Data portal](https://www.data.gov.in/) · [OGD implementation guidelines](https://www.data.gov.in/sites/default/files/NDSAP%20Implementation%20Guidelines%202.4.pdf) |

Acquisition requires obtaining a reviewed export or authorized API access. Synchronization only processes the records in the supplied file and updates the local catalog and vectors. There is no automatic discovery of new schemes. A future API Setu adapter should feed reviewed records through the same normalization boundary.

## Setup and ingestion

Use the [repository setup](../README.md) and a Qdrant Cloud endpoint or a local Qdrant server supporting collection metadata and the Query API. Validation used 1.19.2.

```powershell
docker run --name civinsight-qdrant -p 127.0.0.1:6333:6333 -v civinsight-qdrant:/qdrant/storage qdrant/qdrant:v1.19.2
```

From `backend/`, activate its virtual environment and configure `QDRANT_URL` in `.env`. For Cloud, use the cluster HTTPS URL and populate `QDRANT_API_KEY`. For a local server use `http://127.0.0.1:6333`. Each collection requires a distinct SQLite catalog. The default development pair is `civinsight_dev` and `data/catalog.sqlite3`.

```powershell
python -m app.ingestion.sync --dry-run
python -m app.ingestion.sync
python -m app.ingestion.sync --stats

python -m app.ingestion.sync --input data/verified-schemes.json --source 'Reviewed departmental export' --dry-run
python -m app.ingestion.sync --input data/verified-schemes.json --source 'Reviewed departmental export'
python -m app.ingestion.sync --input data/verified-schemes.csv --source 'Reviewed CSV export'
```

An optional `--catalog-only` run populates an unbound SQLite catalog for browsing without Qdrant. Running normal sync later indexes those records. The catalog cannot accept browse-only updates after it binds to a vector collection.

Verified imports are UTF-8 JSON arrays or CSV files with a header. Supply stable `scheme_id` values or source `slug` values, and use complete records for the schemes being updated. The normalization accepts `name` / `scheme_name`, `description` / `details`, `application_process` / `application`, `documents_required` / `documents`, and `category` / `schemeCategory`. Use a JSON list for section bullets or category labels with ambiguous comma punctuation. The legacy CSV handles its comma-space delimiters and known compound labels. Use `state` for a named state or UT, `scope` for `central` / `state`, `source_url` for an explicit HTTP(S) link, and ISO dates or datetimes for source and verification timestamps. Set `last_verified_at` only when a reviewer actually verified the source. The SQLite provenance label and ingestion time are stored separately. A source-label change alone does not trigger embedding.

Exact duplicates within an import collapse by scheme ID. Conflicts and malformed records reject the import before writes. The CLI reports the raw incoming count, classified unique records, failures, embedded chunks and processing time. Only new or changed content is embedded. Archived, inactive, discontinued and closed source states normalize to `archived`. Explicit archive updates clear the scheme's vectors. Leave omitted schemes alone. Other statuses, including missing status, are preserved.

One process holds the catalog lock while synchronizing. A per-batch pending journal is committed before vector writes, and SQLite publishes approved records and their indexed hashes after Qdrant confirms the upserts and stale-point deletions. Retrieval excludes IDs recorded as pending. A failed sync exits nonzero. Retry the same file to repair its pending changes. Successfully completed batches stay committed. SQLite and Qdrant are separate stores, so a request already in flight can overlap a write. Use one writer and catalog per collection. A missing or incompatible collection with an existing index binding requires an explicit rebuild into a new collection and SQLite file. The sync command never drops an existing collection.

## Chunking and indexing

Eligibility, benefits, application steps, documents and overview become independently retrievable passages. Within each long section, the splitter first tries paragraphs, lists and sentences, then whitespace or token offsets. An overlap of about 40 tokens preserves nearby conditions without mixing sections. The embedded text starts with the title and section, and the checked 450-token cap includes the header and special tokens. The initial target is 300 tokens. Very long titles may be shortened in the embedding prefix. Full scheme names and readable passages stay in the payload. The controlled baseline uses the original 1,500-character target and 150-character overlap on normalized, labeled scheme text.

FastEmbed embeds passages and queries locally using `BAAI/bge-small-en-v1.5` (384 dimensions) and `Qdrant/bm25`. The sparse index applies Qdrant's IDF modifier. Dense search measures cosine similarity. Hybrid search sends the top 10 dense and sparse candidates to native Qdrant Reciprocal Rank Fusion and returns five chunks by default. Candidate and result counts are configurable. Fusion uses ranks and its scores do not express confidence. Deterministic UUIDv5 IDs give the same point a single place in fused results while allowing several sections per scheme. [FastEmbed model catalog](https://qdrant.tech/documentation/embeddings/fastembed/) · [Qdrant hybrid search](https://qdrant.tech/documentation/hybrid-queries/)

HNSW builds a layered graph of nearby dense vectors. Approximate search follows promising neighbors and can trade some recall for latency. Exact search scores every eligible vector. `HNSW_M=16` controls graph connectivity and memory, `HNSW_EF_CONSTRUCT=100` controls candidate exploration during construction, and `HNSW_EF=64` controls query-time graph exploration. Larger settings can improve recall at the cost of build time, memory or search time. Qdrant may use a plain scan for a small segment or a selective filter. Check the server's reported indexed-vector count with `--stats`. The dense graph indexes numeric vectors, the sparse inverted index finds matching BM25 terms, and keyword payload indexes filter scheme ID, state, category, status, scope and section. [Qdrant indexing](https://qdrant.tech/documentation/concepts/indexing/)

## Client integration

`retrieve(query, filters=None, top_k=5, strategy="hybrid")` accepts English retrieval text and returns ranked `RetrievedChunk` values. `dense`, `sparse` and `hybrid` are supported. Send `state` or `category` in the existing filter object. A state filter includes Central records and records with that explicit state. Category matches a case-insensitive substring of a catalog label. An empty list is a real zero-hit result. Catch `RetrievalUnavailable` for unavailable or mismatched infrastructure. Mock mode remains explicit and unavailable in production.

```python
from app.rag.retriever import retrieve

chunks = retrieve(
    "Which schemes subsidise higher education?",
    filters={"category": "Education"},
    top_k=5,
    strategy="hybrid",
)
```

Browse uses committed SQLite scheme records. The public API accepts `GET /api/schemes?q=credit&page=1&page_size=12&category=Agriculture`, `GET /api/schemes/{scheme_id}`, and `GET /api/scheme-filters`. `active_only=true` selects explicitly active records. The bundled snapshot provides no active status, so this filter yields no results on the unchanged snapshot. State options come from catalog records with named states. The Home and Details chat links pass a suggested draft as `/chat?q=...`. Chat can read it as initial text when the generation branch wires that feature.

## Controlled evaluation

The separate `evaluation/knowledge_cases.json` labels 15 queries by scheme ID and section. Labels were manually checked against the bundled passages. They measure retrieval against this corpus rather than verifying present-day eligibility, benefit amounts or application rules. State-specific cases use text evidence when named-state metadata is missing. One explicit state-filter case measures inclusion of an eligible Central record.

Build two evaluation collections and SQLite files using identical input and the same BGE model. Use the section collection for B and C so retrieval strategy is the only difference. A uses legacy-style character boundaries with BGE. The historical Chroma / MiniLM pipeline is a separate legacy end-to-end baseline.

```powershell
$env:QDRANT_COLLECTION = 'civinsight_eval_legacy'
$env:CATALOG_DB_PATH = 'data/eval-legacy.sqlite3'
python -m app.ingestion.sync --profile legacy
$env:QDRANT_COLLECTION = 'civinsight_eval_section'
$env:CATALOG_DB_PATH = 'data/eval-section.sqlite3'
python -m app.ingestion.sync
python -m evaluation.retrieval_eval --legacy-collection civinsight_eval_legacy --legacy-catalog data/eval-legacy.sqlite3
```

Metrics macro-average answerable cases. Each query retrieves K chunks. Scheme units collapse by scheme ID at first appearance. Section units collapse by (scheme ID, section), with legacy chunks credited for sections they overlap in document order. Score the first K deduplicated units. Hit Rate is 1 when any expected unit is found. Precision divides relevant units returned by K, including unused slots. Recall divides by the number of labeled units. MRR is the reciprocal of the first relevant rank and zero on misses. Empty label sets are excluded from accuracy metrics and included in latency. Warmed wall-clock latency includes embedding, catalog and Qdrant calls. P95 is reported only for at least 20 timed queries. The runner prints and exports measurements with corpus and case hashes.

### Measured sample

On 29 November 2026, local Qdrant 1.19.2 served all 15 queries against two indexes made from the same 150 schemes. The sample contains all 14 distinct labeled schemes and the 136 other scheme IDs with the lowest SHA-256 digests of their UTF-8 IDs. This holds the corpus fixed across runs. The legacy collection held 569 points and the section collection held 853. The full 3,397-scheme SQLite browse catalog was loaded separately. [Raw benchmark JSON](../backend/evaluation/knowledge_benchmark.json)

| Run | Unit | Hit Rate@5 | Precision@5 | Recall@5 | MRR@5 | Mean latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A · Legacy dense | Scheme | 0.933 | 0.187 | 0.933 | 0.900 | 38.0 ms |
| A · Legacy dense | Section | 0.800 | 0.160 | 0.800 | 0.689 | 38.0 ms |
| B · Section dense | Scheme | 0.933 | 0.187 | 0.933 | 0.933 | 38.4 ms |
| B · Section dense | Section | 0.933 | 0.187 | 0.933 | 0.778 | 38.4 ms |
| C · Section hybrid | Scheme | 1.000 | 0.200 | 1.000 | 0.967 | 38.3 ms |
| C · Section hybrid | Section | 0.933 | 0.187 | 0.933 | 0.789 | 38.3 ms |

Each query has one labeled relevant unit, so precision has a ceiling of 0.200 at K=5. P95 was omitted for the 15-query sample. Qdrant reported zero indexed vectors for the legacy collection and 853 for the section collection. That counter aggregates dense and sparse indexes, so it cannot establish that a query used HNSW. The sample comparisons apply to this corpus and these labels. Full vector ingestion and full-corpus evaluation remain to be run on the target deployment. [Qdrant collection statistics](https://qdrant.tech/documentation/manage-data/collections/#approximate-point-and-vector-counts)

### Verification

The Vite production build, live browse API smoke test and 17 backend tests passed. Tests included a local Qdrant integration with real FastEmbed vectors, native RRF, metadata filters, an incompatible-configuration check and archive deletion. Reimporting the 150-scheme sample reported 150 unchanged records and generated zero embeddings.

Run the independent Qdrant integration test with `QDRANT_INTEGRATION_URL` set to a test server. It uses and cleans up a uniquely named test collection.

```powershell
$env:QDRANT_INTEGRATION_URL = 'http://127.0.0.1:6333'
python -m pytest
```
