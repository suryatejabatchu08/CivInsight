import csv
import json
from dataclasses import dataclass
from pathlib import Path

from ..schemas import SchemeRecord
from .normalizer import normalize_scheme


@dataclass
class SchemeImport:
    records: list[SchemeRecord]
    incoming: int
    errors: list[str]


def read_import(path: Path) -> SchemeImport:
    """Validate the entire export before a sync can apply any records."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        match path.suffix.lower():
            case ".csv":
                rows = csv.DictReader(stream, strict=True)
                if not rows.fieldnames or not {"name", "scheme_name"}.intersection(rows.fieldnames):
                    raise ValueError(f"{path.name} requires a name or scheme_name column.")
                return _normalize_rows(rows, path)
            case ".json":
                rows = json.load(stream)
                if not isinstance(rows, list):
                    raise ValueError(f"{path.name} must contain a JSON array.")
                return _normalize_rows(rows, path)
            case _:
                raise ValueError(f"Unsupported scheme file format: {path.suffix}")


def load_schemes(path: Path) -> list[SchemeRecord]:
    batch = read_import(path)
    if batch.errors:
        raise ValueError(batch.errors[0])
    return batch.records


def _normalize_rows(rows, path: Path) -> SchemeImport:
    records: dict[str, SchemeRecord] = {}
    errors = []
    incoming = 0
    for incoming, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or None in row:
            errors.append(f"{path.name} record {incoming} has an invalid structure.")
            continue
        try:
            record = normalize_scheme(row)
        except ValueError as exc:
            locations = ", ".join(".".join(map(str, issue["loc"])) for issue in exc.errors()) if hasattr(exc, "errors") else "record"
            errors.append(f"{path.name} record {incoming} has invalid fields ({locations}).")
            continue
        previous = records.get(record.scheme_id)
        if previous is not None and previous != record:
            errors.append(f"{path.name} contains conflicting records for {record.scheme_id}.")
            continue
        records[record.scheme_id] = record
    return SchemeImport(
        sorted(records.values(), key=lambda record: (record.name.casefold(), record.scheme_id)),
        incoming,
        errors,
    )
