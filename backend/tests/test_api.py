from pathlib import Path
from typing import get_args

import httpx
import pytest
from pydantic import ValidationError

from app.config import DATA_DIR, Settings, get_settings
from app.ingestion.loader import load_schemes
from app.ingestion.normalizer import normalize_scheme
from app.main import app
from app.rag.retriever import retrieve
from app.schemas import LanguageCode, RetrievedChunk
from app.services import storage


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(monkeypatch, catalog_path):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("RETRIEVAL_MODE", "qdrant")
    monkeypatch.setenv("CATALOG_DB_PATH", str(catalog_path))
    monkeypatch.setenv("QDRANT_URL", "")
    get_settings.cache_clear()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as test_client:
        yield test_client
    get_settings.cache_clear()


@pytest.fixture(scope="module")
def catalog_path(tmp_path_factory):
    path = tmp_path_factory.mktemp("catalog") / "schemes.sqlite3"
    with storage.open_catalog(path, write=True) as db:
        storage.publish(db, load_schemes(DATA_DIR / "source" / "updated_data.csv"), "snapshot", indexed=False)
    return path


@pytest.mark.anyio
async def test_health_languages_and_default_chat_failure(client):
    health = await client.get("/api/health")
    assert health.json() == {
        "status": "ok", "version": "2.0.0", "retrieval": "unavailable",
    }
    languages = (await client.get("/api/languages")).json()
    assert {language["code"] for language in languages} == set(get_args(LanguageCode))
    response = await client.post("/api/chat", json={"message": "Find a scholarship"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "retrieval_unavailable"


def test_production_rejects_mock_retrieval():
    with pytest.raises(ValidationError, match="Mock retrieval"):
        Settings(app_env="production", retrieval_mode="mock")


@pytest.mark.anyio
async def test_opt_in_mock_has_clear_status_and_valid_citations(client, monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MODE", "mock")
    get_settings.cache_clear()
    request = {
        "message": "Suggest scholarships for engineering students",
        "language": "en",
        "filters": {"state": "telangana", "category": "Education"},
        "history": [],
    }
    health = await client.get("/api/health")
    assert health.json()["retrieval"] == "mock"
    response = await client.post("/api/chat", json=request)
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "placeholder"
    assert payload["sources"][0]["source_url"] is None
    assert payload["sources"][0]["scheme_id"] == "scheme-001"

    request["filters"]["state"] = "Assam"
    no_results = (await client.post("/api/chat", json=request)).json()
    assert no_results == {"answer": "", "language": "en", "sources": [], "status": "no_results"}

    for strategy in ["dense", "sparse", "hybrid"]:
        assert isinstance(retrieve("scholarship", strategy=strategy)[0], RetrievedChunk)
    with pytest.raises(ValueError):
        retrieve("scholarship", strategy="unsupported")


@pytest.mark.parametrize(
    "body",
    [
        {"message": " "},
        {"message": "Find schemes", "language": "xx"},
        {"message": "Find schemes", "history": [{"role": "user", "content": "test"}] * 9},
        {"message": "Find schemes", "filters": {"unknown": "field"}},
    ],
)
@pytest.mark.anyio
async def test_chat_validation_envelope(client, body):
    response = await client.post("/api/chat", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


@pytest.mark.anyio
async def test_catalog_pagination_filters_and_unknown_source_fields(client):
    listing = (await client.get("/api/schemes", params={"page_size": 1})).json()
    assert listing["total"] == 3397
    first = listing["items"][0]
    assert len(first["content_hash"]) == 64
    assert first["state"] is None
    assert first["source_url"] is None
    assert first["status"] is None
    assert first["source_updated_at"] is None
    assert first["last_verified_at"] is None
    assert (await client.get(f"/api/schemes/{first['scheme_id']}")).json() == first

    filters = {"category": " Education ", "page": 2, "page_size": 2}
    filtered = (await client.get("/api/schemes", params=filters)).json()
    assert filtered["page"] == 2
    assert len(filtered["items"]) == 2
    assert all(any("education" in label.casefold() for label in item["category"]) for item in filtered["items"])
    unknown_state = await client.get("/api/schemes", params={"state": "Telangana"})
    assert unknown_state.json()["total"] == 541
    assert all(item["scope"] == "central" for item in unknown_state.json()["items"])
    assert (await client.get("/api/schemes", params={"active_only": True})).json()["total"] == 0
    facets = (await client.get("/api/scheme-filters")).json()
    assert facets["states"] == [] and "Education & Learning" in facets["categories"]
    assert (await client.get("/api/schemes", params={"page_size": 101})).status_code == 422
    assert (await client.get("/api/schemes/does-not-exist")).status_code == 404


def test_json_import_and_metadata_only_update_stable_hash(tmp_path):
    catalog = Path(tmp_path) / "schemes.json"
    catalog.write_text(
        '[{"scheme_name":"Example","level":"State","eligibility":["First","Second"],'
        '"schemeCategory":"Science, IT & Communications, Education & Learning"}]',
        encoding="utf-8",
    )
    record = load_schemes(catalog)[0]
    assert record.state is None
    assert record.eligibility == "- First\n- Second"
    assert record.category == ["Education & Learning", "Science, IT & Communications"]

    verified = normalize_scheme({**record.model_dump(mode="json"), "last_verified_at": "2025-01-30"})
    assert verified.scheme_id == record.scheme_id
    assert verified.last_verified_at.isoformat() == "2025-01-30"
    assert verified.content_hash == record.content_hash
