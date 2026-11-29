# CivInsight 2.0

CivInsight is a multilingual discovery and question-answering app for Indian government schemes. The knowledge module supports searchable scheme details and dense, sparse and hybrid retrieval from reviewed data.

## Local development

Use Python 3.11 and Node.js 20.19+ or 22.12+. Run the API and frontend in separate terminals from the repository root. The following commands use PowerShell.

### FastAPI

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m app.ingestion.sync --catalog-only
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for OpenAPI or call `GET http://localhost:8000/api/health`. The browse-only catalog and languages API run without credentials. To enable real retrieval, configure Qdrant and run the sync command again without `--catalog-only`. For synthetic chat fixtures set `RETRIEVAL_MODE=mock` in `backend/.env` and restart the API. Mock mode requires `APP_ENV=development` or `test`.

### React

```powershell
cd frontend
npm.cmd ci
Copy-Item .env.example .env
npm.cmd run dev
```

Open the local URL printed by Vite. `VITE_API_BASE_URL` is the API origin, which defaults to `http://localhost:8000`. When serving the build, configure SPA fallback to `index.html` for routes such as `/schemes/:schemeId`.

### Validation

From `backend/`, run `python -m pytest` with the backend virtual environment active. From `frontend/`, run `npm.cmd run build`. Install the optional Ragas benchmark requirements in a separate virtual environment so its dependencies can resolve independently of the voice runtime. Run the following commands from `backend/`.

```powershell
python -m venv evaluation/.venv
.\evaluation\.venv\Scripts\python.exe -m pip install -r evaluation/requirements.txt
```

## Project references

- [Architecture and original RAG baseline](docs/architecture.md)
- [API contract](docs/api-contract.md)
- [Knowledge ingestion, Qdrant setup and retrieval evaluation](docs/knowledge-retrieval.md)
- [Developer ownership and integration sequence](docs/collaboration.md)
- [Initialization report](docs/initialization-report.md)
