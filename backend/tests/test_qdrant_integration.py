import os
from uuid import uuid4

import pytest

from app.config import get_settings
from app.ingestion.loader import SchemeImport
from app.ingestion.normalizer import normalize_scheme
from app.ingestion.sync import sync_records
from app.rag.retriever import retrieve, retrieval_status
from app.rag.vector_store import IndexUnavailable, VectorStore
from app.schemas import RetrievedChunk
from app.services import storage


def test_qdrant_live_dense_sparse_hybrid_and_incremental(tmp_path, monkeypatch):
    url = os.getenv("QDRANT_INTEGRATION_URL")
    if not url:
        pytest.skip("Set QDRANT_INTEGRATION_URL to run against a test Qdrant server.")
    monkeypatch.setenv("QDRANT_URL", url)
    monkeypatch.setenv("QDRANT_API_KEY", os.getenv("QDRANT_INTEGRATION_API_KEY", ""))
    monkeypatch.setenv("QDRANT_COLLECTION", f"ci_test_{uuid4().hex[:12]}")
    monkeypatch.setenv("CATALOG_DB_PATH", str(tmp_path / "catalog.sqlite3"))
    monkeypatch.setenv("RETRIEVAL_MODE", "qdrant")
    get_settings.cache_clear()
    settings = get_settings()
    store = VectorStore(settings)
    try:
        rows = [
            {"scheme_id": "central", "name": "Bicycle transport scholarship", "scope": "central",
             "category": ["Education & Learning"], "benefits": "Scholarship for bicycle transport."},
            {"scheme_id": "goa", "name": "Goa bicycle scholarship", "state": "Goa",
             "category": ["Education & Learning"], "eligibility": "Eligible school students."},
            {"scheme_id": "assam", "name": "Assam bicycle scholarship", "state": "Assam",
             "category": ["Education & Learning"], "benefits": "Scholarship for bicycle transport."},
        ]
        report = sync_records(settings, SchemeImport(list(map(normalize_scheme, rows)), 3, []), "integration")
        assert report.new == 3 and report.embeddings_generated == 3, report.error
        assert retrieval_status() == "ready"
        with storage.open_catalog(settings.catalog_db_path) as catalog:
            owner = storage.binding(catalog)["owner"]
        with pytest.raises(IndexUnavailable):
            VectorStore(settings.model_copy(update={"hnsw_m": settings.hnsw_m + 1})).ensure(owner, create=True)
        assert store.statistics()["points"] == 3
        for strategy in ("dense", "sparse", "hybrid"):
            hits = retrieve("bicycle scholarship", {"state": "goa", "category": "Education"}, strategy=strategy)
            assert {hit.scheme_id for hit in hits} == {"central", "goa"}
            assert all(isinstance(hit, RetrievedChunk) for hit in hits)
            assert len({hit.chunk_id for hit in hits}) == len(hits)
        archived = normalize_scheme({**rows[0], "status": "inactive"})
        report = sync_records(settings, SchemeImport([archived], 1, []), "integration")
        assert report.archived == 1 and report.failed == 0, report.error
        assert {hit.scheme_id for hit in retrieve("bicycle scholarship", {"state": "Goa"})} == {"goa"}
        assert store.statistics()["points"] == 2
    finally:
        if store.client.collection_exists(store.name):
            store.client.delete_collection(store.name)
        get_settings.cache_clear()
