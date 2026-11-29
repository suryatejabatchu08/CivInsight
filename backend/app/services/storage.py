from functools import lru_cache
from pathlib import Path

from ..ingestion.loader import load_schemes
from ..schemas import SchemeRecord


@lru_cache(maxsize=1)
def load_catalog(path: Path) -> dict[str, SchemeRecord]:
    """Read the bundled or configured export once per process, in catalog order."""
    return {record.scheme_id: record for record in load_schemes(path)}

# Developer 1 owns the SQLite ingestion metadata and durable sync state.
