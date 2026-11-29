# CivInsight 2.0

CivInsight is a multilingual discovery and question-answering app for Indian government schemes. Explore the searchable catalog or ask about benefits, eligibility, and how to apply. Chat retrieves ranked passages from Qdrant, generates answers with Groq, and checks the claims against their citations. It includes language and scheme filters, links to scheme details, and browser voice controls where supported.

## Local development

Use Python 3.11 and Node.js 20.19+ or 22.12+. Run the API and frontend in separate terminals from the repository root. The following commands use PowerShell.

### 1. Set up the backend

```powershell
cd backend
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.11 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Choose a mode before starting FastAPI.

**Browse only.** If you need a fresh browse-only catalog, import the bundled schemes into an unbound SQLite database. The catalog and languages API run without credentials.

```powershell
.\.venv\Scripts\python.exe -m app.ingestion.sync --catalog-only
```

**Real chat.** Start or reuse Qdrant and set the matching collection and catalog in `backend/.env`. These examples use the default local collection and catalog.

```dotenv
RETRIEVAL_MODE=qdrant
QDRANT_URL=http://127.0.0.1:6333
QDRANT_COLLECTION=civinsight_dev
CATALOG_DB_PATH=data/catalog.sqlite3
GROQ_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=
```

Fill in your Groq key locally. Set `QDRANT_API_KEY` if your Qdrant instance requires authentication. Use the [Qdrant setup guide](docs/knowledge-retrieval.md#setup-and-ingestion) to provision a server and index the catalog.

Check the readiness endpoint before starting another local Qdrant instance. Use the port from `QDRANT_URL`.

```powershell
curl.exe -fsS http://127.0.0.1:6333/readyz
```

If all shards are ready, reuse that instance. An error containing `Can't init WAL: Kind(WouldBlock)` can mean another Qdrant process already has the same storage directory open. Check the running instance before restarting.

If you already have the local 48-scheme benchmark index, use `QDRANT_URL=http://127.0.0.1:16343`, `QDRANT_COLLECTION=s`, and `CATALOG_DB_PATH=data/generation-s.db` together. That index and catalog are generated locally. For a fresh checkout, run the sync command against the configured Qdrant server to build an index from the bundled data.

```powershell
.\.venv\Scripts\python.exe -m app.ingestion.sync
```

**Synthetic chat.** Set `APP_ENV=development` and `RETRIEVAL_MODE=mock` in `backend/.env` to try the interface using synthetic evidence.

Start FastAPI from `backend/`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Open [API docs](http://localhost:8000/docs) or check [API health](http://localhost:8000/api/health). Real chat requires `"retrieval": "ready"`.

### 2. Start the frontend

```powershell
cd frontend
npm.cmd ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm.cmd run dev
```

Open the local URL printed by Vite. `VITE_API_BASE_URL` is the API origin, which defaults to `http://localhost:8000`. If you change ports, update that setting in `frontend/.env` and include the frontend's exact origin in `CORS_ORIGINS` in `backend/.env`. When serving the build, configure SPA fallback to `index.html` for routes such as `/chat` and `/schemes/:schemeId`.

### 3. Try real chat

Open [Chat](http://localhost:5173/chat). Ask “How much does PM-KISAN pay eligible families per year?” The bundled catalog supports ₹6,000 per year. Check that the answer includes a clickable citation, then follow up by asking how many installments it comes in. Use **New chat** to start a separate test.

### Validation

From `backend/`, run `python -m pytest` with the backend virtual environment active. From `frontend/`, run `npm.cmd run build`. Install the optional Ragas benchmark requirements in a separate virtual environment so its dependencies can resolve independently of the voice runtime. Run the following commands from `backend/`.

```powershell
py -3.11 -m venv evaluation/.venv
.\evaluation\.venv\Scripts\python.exe -m pip install -r evaluation/requirements.txt "fastembed==0.9.1" "huggingface-hub<2"
```

## Project references

- [Architecture and original RAG baseline](docs/architecture.md)
- [API contract](docs/api-contract.md)
- [Knowledge ingestion, Qdrant setup and retrieval evaluation](docs/knowledge-retrieval.md)
- [Chat setup, token logging and generation evaluation](docs/generation-chat.md)
- [Developer ownership and integration sequence](docs/collaboration.md)
- [Initialization report](docs/initialization-report.md)
