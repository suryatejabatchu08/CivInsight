import json
from uuid import UUID

import portalocker
import pytest
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from app.config import Settings
from app.ingestion import sync
from app.ingestion.chunker import section_chunks
from app.ingestion.loader import SchemeImport, read_import
from app.ingestion.normalizer import normalize_scheme
from app.rag.vector_store import query_filter
from app.rag import vector_store
from app.schemas import SchemeFilters
from app.services import storage
from evaluation.retrieval_eval import metrics


def tokenizer():
    encoder = Tokenizer(WordLevel({"[UNK]": 0}, unk_token="[UNK]"))
    encoder.pre_tokenizer = Whitespace()
    return encoder


def test_normalization_preserves_content_and_stable_identity():
    row = {
        "slug": "actual-slug", "scheme_name": " A scheme ",
        "eligibility": "<p>At least 18</p><ol start='3'><li>Income below ₹ 100,000</li><li>Proof required</li></ol>",
        "level": "Central", "schemeCategory": "Science, IT & Communications, Education & Learning",
        "source_updated_at": "2025-05-04", "status": "Inactive",
    }
    record = normalize_scheme(row)
    assert record.scheme_id == "actual-slug" and record.status == "archived"
    assert record.scope == "central" and record.state is None
    assert record.source_url is None and record.last_verified_at is None
    assert "3. Income below ₹ 100,000" in record.eligibility
    assert "4. Proof required" in record.eligibility
    refreshed = normalize_scheme({**row, "last_verified_at": "2026-01-02"})
    assert refreshed.content_hash == record.content_hash
    assert normalize_scheme({**row, "status": "active"}).content_hash != record.content_hash
    first = normalize_scheme({"name": "A Test", "state": "Goa", "benefits": "Benefit"})
    second = normalize_scheme({"name": " A Test ", "state": "Goa", "benefits": "Changed"})
    assert first.scheme_id == second.scheme_id and first.content_hash != second.content_hash


def test_import_rejects_conflicts_and_malformed_rows(tmp_path):
    path = tmp_path / "verified.json"
    row = {"scheme_id": "record", "name": "A name"}
    path.write_text(json.dumps([row, row, {**row, "name": "Changed"}, 3]), encoding="utf-8")
    report = read_import(path)
    assert report.incoming == 4 and len(report.records) == 1 and len(report.errors) == 2
    settings = Settings(catalog_db_path=tmp_path / "catalog.sqlite3")
    assert sync.sync_records(settings, report, "reviewed", catalog_only=True).failed == 2
    assert not settings.catalog_db_path.exists()


def test_chunks_enforce_budget_and_preserve_long_sections():
    encoder = tokenizer()
    words = [f"condition{i}" for i in range(320)]
    record = normalize_scheme({"scheme_id": "scheme", "name": "A scheme", "eligibility": " ".join(words), "benefits": "A benefit"})
    chunks = section_chunks(record, encoder, 48, 56, 8)
    assert len(chunks) > 2
    assert all(len(encoder.encode(chunk.embedding_text).ids) <= 56 for chunk in chunks)
    assert all(UUID(chunk.id).version == 5 for chunk in chunks)
    assert [chunk.id for chunk in chunks] == [chunk.id for chunk in section_chunks(record, encoder, 48, 56, 8)]
    eligibility = {word for chunk in chunks if chunk.section == "eligibility" for word in chunk.text.split()}
    assert set(words) == eligibility
    assert [chunk.text for chunk in chunks if chunk.section == "benefits"] == ["A benefit"]


def test_sqlite_filters_include_central_exclude_unknown_state_and_respect_active(tmp_path):
    rows = [
        {"scheme_id": "central", "name": "Central", "scope": "central", "status": "active", "category": ["Education"]},
        {"scheme_id": "goa", "name": "Goa", "state": "Goa", "category": ["Education & Learning"]},
        {"scheme_id": "unknown", "name": "Unnamed", "level": "State", "category": ["Education"]},
    ]
    with storage.open_catalog(tmp_path / "catalog.sqlite3", write=True) as db:
        storage.publish(db, list(map(normalize_scheme, rows)), "reviewed", indexed=False)
        filters = SchemeFilters(state="GOA", category="educ")
        matches = storage.list_schemes(db, filters, None, False, 1, 5)
        assert [item.scheme_id for item in matches.items] == ["central", "goa"]
        active = storage.list_schemes(db, filters, None, True, 1, 5)
        assert [item.scheme_id for item in active.items] == ["central"]
        assert storage.catalog_filters(db).states == ["Goa"]
        query = query_filter(filters, storage.category_labels(db, "educ"), {"pending"})
    assert [condition.key for condition in query.must[0].should] == ["state_key", "scope"]
    assert query.must[1].match.any == ["education", "education & learning"]
    assert query.must_not[1].match.any == ["pending"]


class Embedder:
    tokenizer = tokenizer()

    def encode(self, texts, batch_size, *, dense_only=False):
        return [{"dense": [1.0] * 384} for _ in texts]


class Index:
    target = "test"
    profile = "section"
    points = {}
    fail = False

    def ensure(self, *args, **kwargs):
        pass

    def upsert(self, points):
        for point in points:
            self.points[point.id] = point

    def prune(self, record, keep):
        if self.fail:
            raise RuntimeError("interrupted")
        for point_id, point in list(self.points.items()):
            if point.payload["scheme_id"] == record.scheme_id and point_id not in keep:
                del self.points[point_id]


def test_sync_retries_an_interruption_and_prunes_obsolete_chunks(tmp_path, monkeypatch):
    store = Index()
    store.points = {}
    monkeypatch.setattr(sync, "VectorStore", lambda *args: store)
    monkeypatch.setattr(sync, "get_embeddings", lambda *args: Embedder())
    settings = Settings(catalog_db_path=tmp_path / "catalog.sqlite3", chunk_target_tokens=40, chunk_max_tokens=50,
                        chunk_overlap_tokens=8)
    row = {"scheme_id": "scheme", "name": "Scheme", "benefits": "A benefit"}
    original = normalize_scheme({**row, "eligibility": " ".join(f"term{i}" for i in range(300))})
    modified = normalize_scheme({**row, "eligibility": "One condition"})

    def ingest(record):
        return sync.sync_records(settings, SchemeImport([record], 1, []), "verified export")

    initial = ingest(original)
    assert initial.new == 1 and initial.embeddings_generated > 2
    unchanged = ingest(original)
    assert unchanged.unchanged == 1 and unchanged.embeddings_generated == 0
    store.fail = True
    failed = ingest(modified)
    assert failed.failed == 1
    with storage.open_catalog(settings.catalog_db_path) as db:
        assert storage.get_scheme(db, "scheme") == original
        assert storage.pending_ids(db) == {"scheme"}
    store.fail = False
    retry = ingest(modified)
    assert retry.modified == 1 and retry.failed == 0 and len(store.points) == 2
    archived = ingest(normalize_scheme({**row, "status": "discontinued"}))
    assert archived.archived == 1 and archived.embeddings_generated == 0 and not store.points
    with storage.open_catalog(settings.catalog_db_path) as db:
        assert storage.get_scheme(db, "scheme").status == "archived"
        assert not storage.pending_ids(db)


def test_metrics_deduplicate_and_define_denominators():
    result = metrics(["a", "a", "b", "c"], {"b", "d"}, 3)
    assert result == {"hit_rate": 1.0, "precision": 1/3, "recall": 0.5, "mrr": 0.5}
    assert metrics([], {"a"}, 5) == dict.fromkeys(("hit_rate", "precision", "recall", "mrr"), 0.0)
    assert metrics(["a"], set(), 5) is None


def test_overlapping_sync_exits_without_creating_catalog(tmp_path):
    settings = Settings(catalog_db_path=tmp_path / "catalog.sqlite3")
    imported = SchemeImport([normalize_scheme({"name": "Reviewed scheme"})], 1, [])
    with portalocker.Lock(str(settings.catalog_db_path) + ".lock", timeout=0):
        summary = sync.sync_records(settings, imported, "reviewed", catalog_only=True)
    assert summary.failed == 1 and "catalog lock" in summary.error
    assert not settings.catalog_db_path.exists()


@pytest.mark.parametrize(("url", "port"), [
    ("https://cluster.example.test", 443),
    ("https://cluster.example.test:8443", 8443),
    ("http://localhost", 6333),
])
def test_qdrant_client_uses_endpoint_port(monkeypatch, url, port):
    monkeypatch.setattr(vector_store, "QdrantClient", lambda **kwargs: kwargs)
    vector_store.qdrant_client.cache_clear()
    try:
        assert vector_store.qdrant_client(url, None, 10)["port"] == port
    finally:
        vector_store.qdrant_client.cache_clear()
