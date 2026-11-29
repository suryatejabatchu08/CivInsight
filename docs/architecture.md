# Architecture

## Application boundaries

The Vite SPA uses React Router, Tailwind theme tokens, a common shell, and JavaScript API clients. Home, Explore, scheme details, and Chat have separate page entry points. The FastAPI app exposes language metadata, liveness, a read-only catalog, and a chat orchestration boundary.

The catalog reads the checked-in CSV or a configured local CSV or JSON export. The loader normalizes source fields into `SchemeRecord`, deduplicates identical rows by ID, and rejects conflicting records under the same ID. Explicit IDs take precedence over legacy slugs. If both are missing, the fallback ID hashes the normalized name and state. Future sync imports with durable source IDs should supply them explicitly. The lowercase SHA-256 content hash covers normalized scheme content, including source URL and status. It excludes scheme ID and source/verification timestamps. The in-process catalog is cached for the server lifetime.

The initial CSV has 3,400 source rows and 3,397 unique records. Its columns include `scheme_name`, `slug`, `details`, `eligibility`, `benefits`, `application`, `documents`, `level`, `schemeCategory`, and `tags`, plus an empty header. `level` distinguishes Central from State and carries no state names. The snapshot has no explicit source URLs, statuses, or source and verification timestamps. Missing values remain null or empty lists as appropriate.

The legacy PDF extraction script targeted Hugging Face's `shrijayan/gov_myscheme` PDF collection, which attributes its data to myScheme. The eight-entry JSON extraction is retained separately and includes list-valued eligibility fields. The checked-in CSV is the reproducible initial corpus. Its upstream revision is undocumented. [Hugging Face dataset](https://huggingface.co/datasets/shrijayan/gov_myscheme)

## Retrieval and ingestion target

- Developer 1 will implement section-aware recursive splitting with token budgets of 300 target, 450 maximum, and 40 overlap. The scaffold identifies the named text sections independently of the token splitter.
- Qdrant Cloud is the main deployment and a local Qdrant HTTP server is an option. Use HNSW and cosine similarity for 384-dimensional dense vectors, a sparse index with the IDF modifier for BM25, and payload indexes for scheme ID, section, state, and category. Use the same field encoding for index writes and query filters. [Qdrant hybrid setup](https://qdrant.tech/course/beginners/module-3/hybrid-search-in-qdrant/)
- Use `BAAI/bge-small-en-v1.5` for dense embeddings and `Qdrant/bm25` via FastEmbed for sparse embeddings. Prefetch 10 candidates per branch, fuse using native Qdrant RRF, and return five chunks by default. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) · [FastEmbed models](https://qdrant.tech/documentation/embeddings/fastembed/) · [Qdrant Query API](https://qdrant.tech/documentation/hybrid-queries/)
- Use SQLite for source revisions, hash comparisons, and sync metadata when incremental ingestion is implemented. Retain reviewed CSV and JSON imports as the fallback. Integrate official myScheme sources where authorized access is available. Set `last_verified_at` only after actual verification.

## Generation target

`retrieve(query, filters=None, top_k=5, strategy="hybrid")` exposes the frozen synchronous interface. Development may opt into a synthetic fixture with `RETRIEVAL_MODE=mock`. The default Qdrant path raises a clear availability error until implemented. Production rejects the mock at startup.

Developer 2 will translate supported user queries to English before retrieval, select context within the configured token budget, and generate a grounded reply with traceable chunk citations. Use configurable Groq model `openai/gpt-oss-20b` and the shared limits of 2,500 context tokens and 600 output tokens. The existing `deep-translator` Google Translate flow and gTTS, SpeechRecognition, and pydub helpers are available for reuse. Compressed audio conversion requires FFmpeg. The scaffold has no public voice route. Token usage will go to the terminal, with optional JSONL and cost estimates when explicit input/output prices are supplied. [Groq model documentation](https://console.groq.com/docs/model/openai/gpt-oss-20b)

## Original RAG baseline

The original backend, setup scripts, and documentation are preserved at local commit `ac575be` in paths such as `setup_db.py` and `app.py`. The old Next.js project is a separate ignored checkout. Its search, chat, microphone, and playback components provide local reference material.

- `setup_db.py` read `updated_data.csv` through pandas and serialized each scheme into one labeled document made from name, level, category, description, eligibility, benefits, application process, required documents, and tags.
- It used LangChain `RecursiveCharacterTextSplitter` with `chunk_size=1500`, `chunk_overlap=150`, and `length_function=len`. It wrote CPU `sentence-transformers/all-MiniLM-L6-v2` embeddings to local `./chroma_db`.
- The main `/query` path used the default Chroma similarity retriever with `k=5`, a LangChain conversational retrieval chain, and Groq `llama-3.3-70b-versatile` at temperature `0.3`. State was appended to query text. The route returned up to three source snippets. Conversation buffer memory was held in process by session ID.
- The source contains a custom prompt template, but the conversational chain is constructed without passing it. This matters when recreating the baseline. Use the baseline commit to inspect the exact wiring before comparing results.

Evaluation starts with an empty labeled dataset. Developer 1 will implement Python retrieval metrics and Developer 2 will integrate Ragas generation evaluation. Ragas uses an optional separate environment so it can use a newer Click version than gTTS supports. The runner exits until benchmark inputs and implementations are available.
