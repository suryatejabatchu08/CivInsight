import argparse
import csv
import json
import sqlite3
import sys
from dataclasses import asdict, dataclass
from itertools import islice
from pathlib import Path
from time import perf_counter

import portalocker
from qdrant_client import models
from qdrant_client.http.exceptions import UnexpectedResponse

from ..config import Settings, get_settings
from ..rag.embeddings import get_embeddings
from ..rag.vector_store import NETWORK_ERRORS, IndexUnavailable, Profile, VectorStore
from ..schemas import SchemeRecord
from ..services import storage
from .chunker import section_chunks
from .legacy import legacy_chunks
from .loader import SchemeImport, read_import


@dataclass
class SyncSummary:
    incoming: int
    new: int = 0
    modified: int = 0
    unchanged: int = 0
    archived: int = 0
    failed: int = 0
    embeddings_generated: int = 0
    processing_seconds: float = 0
    error: str | None = None


def _groups(values, size: int):
    iterator = iter(values)
    while batch := list(islice(iterator, size)):
        yield batch


def _plan(records, known, pending, summary, *, catalog_only: bool):
    changes, metadata = [], []
    for record in records:
        old = known.get(record.scheme_id)
        previous = SchemeRecord.model_validate_json(old["record"]) if old else None
        indexed_hash = old["indexed_hash"] if old else None
        previous_hash = previous.content_hash if catalog_only and previous else indexed_hash
        if previous_hash == record.content_hash and record.scheme_id not in pending:
            summary.unchanged += 1
            refreshed = record.model_copy(update={
                "last_verified_at": record.last_verified_at or previous.last_verified_at,
                "source_updated_at": record.source_updated_at or previous.source_updated_at,
            })
            if refreshed != previous:
                metadata.append(refreshed)
        else:
            if record.status == "archived":
                summary.archived += 1
            elif previous_hash is None and record.scheme_id not in pending:
                summary.new += 1
            else:
                summary.modified += 1
            changes.append(record)
    return changes, metadata


def _point(record, chunk, vectors):
    return models.PointStruct(id=chunk.id, vector=vectors, payload={
        "scheme_id": record.scheme_id,
        "scheme_name": record.name,
        "section": chunk.section,
        "sections": list(chunk.sections),
        "text": chunk.text,
        "state": record.state,
        "state_key": record.state.casefold() if record.state else None,
        "scope": record.scope,
        "category": record.category,
        "category_keys": [label.casefold() for label in record.category],
        "status": record.status,
        "source_url": str(record.source_url) if record.source_url else None,
    })


def _apply(db, store: VectorStore, changes, settings: Settings, source: str, summary: SyncSummary, prune_ids):
    embeddings = None
    completed = 0
    try:
        for batch in _groups(changes, settings.ingest_batch_size):
            storage.mark_pending(db, batch)
            rows = []
            keep = {}
            for record in batch:
                chunks = []
                if record.status != "archived":
                    if embeddings is None:
                        embeddings = get_embeddings(
                            settings.dense_embedding_model, settings.sparse_embedding_model,
                            settings.embedding_cache_path, settings.embedding_threads,
                        )
                    chunks = (
                        legacy_chunks(record) if store.profile == "legacy"
                        else section_chunks(
                            record, embeddings.tokenizer, settings.chunk_target_tokens,
                            settings.chunk_max_tokens, settings.chunk_overlap_tokens,
                        )
                    )
                    if not chunks:
                        raise ValueError(f"Scheme {record.scheme_id} has no tokenizable content.")
                keep[record.scheme_id] = [chunk.id for chunk in chunks]
                rows.extend((record, chunk) for chunk in chunks)
            for group in _groups(rows, settings.embedding_batch_size):
                vectors = embeddings.encode(
                    [chunk.embedding_text for _, chunk in group], settings.embedding_batch_size,
                    dense_only=store.profile == "legacy",
                )
                summary.embeddings_generated += len(vectors)
                store.upsert([_point(record, chunk, vector) for (record, chunk), vector in zip(group, vectors, strict=True)])
            for record in batch:
                if record.scheme_id in prune_ids:
                    store.prune(record, keep[record.scheme_id])
            storage.publish(db, batch, source, indexed=True)
            completed += len(batch)
    except Exception as exc:
        summary.failed = len(changes) - completed
        reason = f"Qdrant HTTP {exc.status_code}" if isinstance(exc, UnexpectedResponse) else type(exc).__name__
        summary.error = f"Sync stopped after {completed} updates ({reason}). Retry the same import."
        if isinstance(exc, ValueError):
            summary.error += f" {exc}"


def sync_records(
    settings: Settings, imported: SchemeImport, source: str, *,
    dry_run: bool = False, catalog_only: bool = False, profile: Profile = "section",
) -> SyncSummary:
    started = perf_counter()
    summary = SyncSummary(imported.incoming)
    path = settings.catalog_db_path
    try:
        if imported.errors:
            summary.failed = len(imported.errors)
            summary.error = "Import rejected before writing. " + " ".join(imported.errors[:5])
        elif dry_run:
            if path.exists():
                with storage.open_catalog(path) as db:
                    _plan(imported.records, storage.known_schemes(db), storage.pending_ids(db), summary, catalog_only=False)
            else:
                _plan(imported.records, {}, set(), summary, catalog_only=False)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with portalocker.Lock(str(path) + ".lock", timeout=0), storage.open_catalog(path, write=True) as db:
                known = storage.known_schemes(db)
                pending = storage.pending_ids(db)
                changes, metadata = _plan(
                    imported.records, known, pending, summary, catalog_only=catalog_only,
                )
                if catalog_only:
                    if storage.binding(db) is not None:
                        raise ValueError("Catalog-only writes require an unbound database.")
                    storage.publish(db, changes + metadata, source, indexed=False)
                else:
                    store = VectorStore(settings, profile)
                    owner = storage.bind_index(db, store.target)
                    had_writes = any(row["indexed_hash"] for row in known.values())
                    store.ensure(owner, create=not had_writes, prepare_indexes=True)
                    prune_ids = pending | {key for key, row in known.items() if row["indexed_hash"]}
                    _apply(db, store, changes, settings, source, summary, prune_ids)
                    if not summary.error:
                        storage.publish(db, metadata, source, indexed=True)
    except (OSError, sqlite3.Error, ValueError, IndexUnavailable, portalocker.LockException, *NETWORK_ERRORS) as exc:
        summary.failed = len(imported.records)
        if isinstance(exc, portalocker.LockException):
            summary.error = "Another ingestion job has the catalog lock."
        elif isinstance(exc, NETWORK_ERRORS):
            reason = f"HTTP {exc.status_code}" if isinstance(exc, UnexpectedResponse) else type(exc).__name__
            summary.error = f"Qdrant request failed ({reason}). Check connectivity, credentials, and collection."
        else:
            summary.error = str(exc)
    summary.processing_seconds = round(perf_counter() - started, 3)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Import a reviewed scheme export and incrementally maintain Qdrant.")
    parser.add_argument("--input", type=Path, help="Verified CSV or JSON. Defaults to SCHEMES_DATA_PATH.")
    parser.add_argument("--source", help="Provenance label for imported records.")
    parser.add_argument("--profile", choices=("section", "legacy"), default="section")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate and classify records without writing.")
    mode.add_argument("--catalog-only", action="store_true", help="Populate an unbound browse catalog without embeddings.")
    mode.add_argument("--stats", action="store_true", help="Inspect the configured Qdrant collection.")
    args = parser.parse_args()
    settings = get_settings()
    if args.stats:
        try:
            print(json.dumps(VectorStore(settings, args.profile).statistics(), indent=2))
        except (IndexUnavailable, *NETWORK_ERRORS) as exc:
            print(f"Collection statistics unavailable ({type(exc).__name__}).", file=sys.stderr)
            return 1
        return 0

    path = args.input or settings.schemes_data_path
    started = perf_counter()
    try:
        imported = read_import(path)
    except (OSError, ValueError, csv.Error) as exc:
        summary = SyncSummary(0, failed=1, error=f"Could not parse {path.name} ({type(exc).__name__}).")
    else:
        summary = sync_records(
            settings, imported, args.source or path.name, dry_run=args.dry_run,
            catalog_only=args.catalog_only, profile=args.profile,
        )
    summary.processing_seconds = round(perf_counter() - started, 3)
    print(json.dumps(asdict(summary), indent=2))
    return int(summary.error is not None)


if __name__ == "__main__":
    sys.exit(main())
