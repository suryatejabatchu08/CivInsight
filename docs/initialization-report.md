# CivInsight 2.0 initialization report

## Findings and cleanup

The supplied checkout and the public CivInsight repository share baseline commit `ac575be`. The local Git remote uses the older `SchemeSync-BE` URL. The tracked worktree started clean. Next.js lived in a separate ignored checkout with existing edits, which remain there. The new `frontend/` is the application entry point. [CivInsight repository](https://github.com/suryatejabatchu08/CivInsight)

Removed the tracked blockchain implementation, peer-storage and Flask app, custom file cryptography, personal document endpoints and artifacts, profile APIs, legacy entry points, and obsolete guides. The active application has no direct dependencies on Next.js, ChromaDB, LangChain, Flask, Fernet/cryptography, SQLAlchemy, or the old upload stack.

Former encryption keys and encrypted uploads were tracked at the baseline. They are removed from the proposed working tree and are still present in existing Git history. The pre-existing ignored local environment, database, and independent frontend checkout were left on disk.

## Preserved functionality

Both dataset files were relocated with identical Git content. The catalog serves 3,397 unique schemes from the 3,400-row CSV and leaves unsupplied state names, source URLs, status and verification dates unknown. The CSV mapping, translation and voice helpers, blue theme and legacy mark are available for reuse. The original RAG implementation is preserved in Git and its character chunking, dense retrieval and generation settings are recorded in the [architecture](architecture.md).

## Shared application and API

The React, JavaScript, Vite, and Tailwind shell routes Home, Explore, scheme details and Chat. FastAPI provides `POST /api/chat`, `GET /api/schemes`, `GET /api/schemes/{scheme_id}`, `GET /api/languages`, and `GET /api/health`. Shared Pydantic models define normalized records, chunks, filters, pagination, bounded history and citations. Chat supports a development-only fixture with an explicit placeholder status. Production rejects that configuration, and the default chat path returns 503 while Qdrant retrieval is unavailable. See the [API contract](api-contract.md).

## Ownership and remaining work

- Developer 1 owns knowledge ingestion, Qdrant hybrid retrieval, catalog pages and retrieval evaluation. Remaining work includes authorized source sync, SQLite metadata, token-based section splitting, embeddings, indexes, RRF, and labeled retrieval metrics.
- Developer 2 owns generation, translation, voice, Chat and generation evaluation. Remaining work includes the end-to-end translated conversation, grounded Groq answers, citations, usage and cost logging, the voice UI, and Ragas metrics.
- Developer 1 coordinates shared-file changes. The per-file ownership map and independent development instructions are in [collaboration](collaboration.md). The labeled test dataset and benchmark results are empty.

## Validation

- The Vite production build passed on Node.js 22.21.0.
- Uvicorn started locally and returned HTTP 200 from health, catalog list/detail and languages. Chat returned HTTP 503 with the default retrieval path, returned an explicitly synthetic response with the development fixture, and rejected production mock startup.
- Both dependency sets installed and passed compatibility checks on Python 3.11.5. All nine Pytest cases passed. Ragas 0.4.4 imported in the separate evaluation environment. Translation and WAV/WebM voice helper smoke checks passed with stubbed Google calls.
- Dataset digests matched the baseline. Checks found no legacy imports or common credential signatures in the proposed application files. Local environment files, generated catalog data, build output and evaluation logs are ignored.
- FastEmbed 0.9.1 lists both configured embedding models, and Qdrant client 1.20.0 exposes native RRF. The Groq SDK imported and the configured model ID matches the [Groq model documentation](https://console.groq.com/docs/model/openai/gpt-oss-20b). Live inference and evaluation require the developer modules.
