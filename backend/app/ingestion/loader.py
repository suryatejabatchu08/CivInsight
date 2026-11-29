import csv
import json
from pathlib import Path

from .normalizer import normalize_scheme
from ..schemas import SchemeRecord


def load_schemes(path: Path) -> list[SchemeRecord]:
    """Load the bundled snapshot or a verified local CSV/JSON export."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        match path.suffix.lower():
            case ".csv":
                return _normalize_rows(csv.DictReader(stream), path)
            case ".json":
                rows = json.load(stream)
                if not isinstance(rows, list):
                    raise ValueError(f"{path.name} must contain a JSON array.")
                return _normalize_rows(rows, path)
            case _:
                raise ValueError(f"Unsupported scheme file format: {path.suffix}")


def _normalize_rows(rows, path: Path) -> list[SchemeRecord]:
    records: dict[str, SchemeRecord] = {}
    for position, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"{path.name} record {position} must be an object.")
        try:
            record = normalize_scheme(row)
        except ValueError as exc:
            raise ValueError(f"{path.name} record {position} is invalid.") from exc
        previous = records.get(record.scheme_id)
        if previous is not None and previous != record:
            raise ValueError(f"{path.name} has conflicting records for {record.scheme_id}.")
        records[record.scheme_id] = record
    return sorted(records.values(), key=lambda record: (record.name.casefold(), record.scheme_id))
