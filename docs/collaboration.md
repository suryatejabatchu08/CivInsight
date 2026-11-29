# Developer ownership

| Developer 1 · Knowledge and retrieval | Developer 2 · Generation and conversation |
| --- | --- |
| `backend/app/ingestion/` | `backend/app/rag/generator.py`, `prompts.py` |
| `backend/app/rag/embeddings.py`, `vector_store.py`, `retriever.py` | `backend/app/services/translation.py`, `voice.py`, `token_tracker.py` |
| `backend/app/services/storage.py`, `backend/app/api/schemes.py` | `backend/app/api/chat.py` |
| `backend/evaluation/retrieval_eval.py` | `backend/evaluation/generation_eval.py` |
| `frontend/src/pages/Home.jsx`, `Explore.jsx`, `SchemeDetails.jsx` | `frontend/src/pages/Chat.jsx` |
| `frontend/src/components/schemes/`, `frontend/src/services/schemesApi.js` | `frontend/src/components/chat/`, `frontend/src/services/chatApi.js` |

Developer 1 coordinates changes to shared files, including `backend/app/main.py`, `config.py`, `schemas.py`, dependency manifests, the benchmark runner and dataset, `frontend/src/App.jsx`, and common frontend components and styles. Developer 2 documents any additional shared configuration or dependency needs for Developer 1 to coordinate.

## Integration

The retrieval interface is synchronous and receives an English search query, optional `SchemeFilters` as a dictionary, a positive result count and one of `dense`, `sparse`, or `hybrid`. It returns a ranked `list[RetrievedChunk]` or raises `RetrievalUnavailable` when the backend cannot serve the request. An empty list means a successful query with zero hits. A chunk has `chunk_id`, `scheme_id`, `scheme_name`, `section`, `text`, `source_url`, `state`, `category`, and a finite `score`. Scores follow the retrieval strategy and are not interchangeable across strategies.

Developer 1 can develop retrieval and catalog changes independently of Groq. Preserve the documented filter semantics when mapping filters to Qdrant, for example by expanding a category substring against the known labels and applying exact payload matches. Developer 2 can exercise the retrieval shape using `APP_ENV=development` and `RETRIEVAL_MODE=mock`, then wire translation, generation, and citation handling without a Qdrant server. The synthetic chunk only exercises control flow and has no catalog counterpart.

For real retrieval, set `RETRIEVAL_MODE=qdrant`, configure Qdrant and the SQLite catalog, and run ingestion. The retrieval signature, chunk fields and error type stay compatible. Home and Scheme Details supply optional Chat draft text in the `q` query parameter. Generation may read this as the initial composer value.

Label evaluation queries against actual scheme IDs, preserve the original baseline configuration, and record corpus version, strategy, model, and metrics with each completed benchmark. Use the [API contract](api-contract.md) for client integration.
