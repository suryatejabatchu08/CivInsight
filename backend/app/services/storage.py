import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from ..schemas import CatalogFilters, SchemeFilters, SchemePage, SchemeRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS catalog (
    scheme_id TEXT PRIMARY KEY,
    name_key TEXT NOT NULL,
    description_key TEXT NOT NULL,
    state_key TEXT,
    scope TEXT,
    status TEXT,
    record TEXT NOT NULL,
    indexed_hash TEXT,
    source TEXT NOT NULL,
    ingested_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS catalog_order ON catalog(name_key, scheme_id);
CREATE TABLE IF NOT EXISTS pending (scheme_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS catalog_index (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    target TEXT NOT NULL,
    owner TEXT NOT NULL
);
"""


@contextmanager
def open_catalog(path: Path, *, write: bool = False) -> Iterator[sqlite3.Connection]:
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        database = str(path)
    else:
        database = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(database, uri=not write)) as db:
        db.row_factory = sqlite3.Row
        db.create_function("casefold", 1, str.casefold, deterministic=True)
        if write:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(_SCHEMA)
        yield db


def binding(db: sqlite3.Connection) -> sqlite3.Row | None:
    return db.execute("SELECT target, owner FROM catalog_index WHERE singleton = 1").fetchone()


def bind_index(db: sqlite3.Connection, target: str) -> str:
    current = binding(db)
    if current is not None:
        if current["target"] != target:
            raise ValueError("This catalog belongs to another index. Use a new catalog and collection for migration.")
        return current["owner"]
    owner = str(uuid4())
    with db:
        db.execute("INSERT INTO catalog_index VALUES (1, ?, ?)", (target, owner))
    return owner


def known_schemes(db: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    return {row["scheme_id"]: row for row in db.execute("SELECT scheme_id, record, indexed_hash FROM catalog")}


def pending_ids(db: sqlite3.Connection) -> set[str]:
    return {row[0] for row in db.execute("SELECT scheme_id FROM pending")}


def mark_pending(db: sqlite3.Connection, records: list[SchemeRecord]) -> None:
    with db:
        db.executemany("INSERT OR IGNORE INTO pending VALUES (?)", [(record.scheme_id,) for record in records])


def publish(
    db: sqlite3.Connection, records: list[SchemeRecord], source: str, *, indexed: bool,
) -> None:
    if not records:
        return
    now = datetime.now(timezone.utc).isoformat()
    with db:
        db.executemany(
            """
            INSERT INTO catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(scheme_id) DO UPDATE SET
                name_key=excluded.name_key, description_key=excluded.description_key,
                state_key=excluded.state_key, scope=excluded.scope, status=excluded.status,
                record=excluded.record, indexed_hash=excluded.indexed_hash,
                source=excluded.source, ingested_at=excluded.ingested_at
            """,
            [
                (
                    record.scheme_id, record.name.casefold(), (record.description or "").casefold(),
                    record.state.casefold() if record.state else None, record.scope, record.status,
                    record.model_dump_json(), record.content_hash if indexed else None, source, now,
                )
                for record in records
            ],
        )
        if indexed:
            db.executemany("DELETE FROM pending WHERE scheme_id = ?", [(record.scheme_id,) for record in records])


def get_scheme(db: sqlite3.Connection, scheme_id: str) -> SchemeRecord | None:
    row = db.execute("SELECT record FROM catalog WHERE scheme_id = ?", (scheme_id,)).fetchone()
    return SchemeRecord.model_validate_json(row[0]) if row else None


def list_schemes(
    db: sqlite3.Connection,
    filters: SchemeFilters,
    term: str | None,
    active_only: bool,
    page: int,
    page_size: int,
) -> SchemePage:
    conditions = ["1 = 1"]
    args = []
    if filters.state:
        conditions.append("(state_key = ? OR scope = 'central')")
        args.append(filters.state.casefold())
    if filters.category:
        conditions.append(
            """EXISTS (SELECT 1 FROM json_each(catalog.record, '$.category')
                       WHERE instr(casefold(value), ?) > 0)"""
        )
        args.append(filters.category.casefold())
    if term:
        conditions.append("(instr(name_key, ?) > 0 OR instr(description_key, ?) > 0)")
        args.extend([term.casefold()] * 2)
    if active_only:
        conditions.append("status = 'active'")
    where = " AND ".join(conditions)
    with db:
        db.execute("BEGIN")
        total = db.execute(f"SELECT count(*) FROM catalog WHERE {where}", args).fetchone()[0]
        offset = (page - 1) * page_size
        rows = []
        if offset < total:
            rows = db.execute(
                f"SELECT record FROM catalog WHERE {where} ORDER BY name_key, scheme_id LIMIT ? OFFSET ?",
                [*args, page_size, offset],
            ).fetchall()
    return SchemePage(
        items=[SchemeRecord.model_validate_json(row[0]) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


def category_labels(db: sqlite3.Connection, term: str = "") -> list[str]:
    rows = db.execute(
        "SELECT DISTINCT casefold(value) FROM catalog, json_each(record, '$.category') "
        "WHERE instr(casefold(value), ?) > 0",
        (term.casefold(),),
    )
    return sorted(row[0] for row in rows)


def catalog_filters(db: sqlite3.Connection) -> CatalogFilters:
    states = db.execute(
        "SELECT min(json_extract(record, '$.state')) FROM catalog WHERE state_key IS NOT NULL "
        "GROUP BY state_key ORDER BY state_key"
    )
    categories = db.execute(
        "SELECT min(value) FROM catalog, json_each(record, '$.category') "
        "GROUP BY casefold(value) ORDER BY casefold(value)"
    )
    return CatalogFilters(states=[row[0] for row in states], categories=[row[0] for row in categories])
