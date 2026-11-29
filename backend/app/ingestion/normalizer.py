import hashlib
import json
import re
from typing import Any

from ..schemas import SchemeRecord


def _text(value: Any) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, list):
        return "\n".join(filter(None, (_text(item) for item in value))) or None
    return None


def _category_labels(value: Any) -> list[str]:
    if isinstance(value, list):
        return list(filter(None, (_text(item) for item in value)))
    if isinstance(value, str):
        # The snapshot uses comma-space between categories, and also inside this label.
        return [label.strip() for label in re.split(r",(?!\s*IT & Communications)\s+", value) if label.strip()]
    return []


def _sha256(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def normalize_scheme(row: dict[str, Any]) -> SchemeRecord:
    name = _text(row.get("name")) or _text(row.get("scheme_name"))
    # The legacy CSV's level denotes jurisdiction. It contains no state name.
    state = _text(row.get("state"))
    identity = [name.casefold() if name else None, state.casefold() if state else None]
    scheme_id = _text(row.get("scheme_id")) or _text(row.get("slug")) or f"scheme-{_sha256(identity)[:20]}"
    record = SchemeRecord(
        scheme_id=scheme_id,
        name=name,
        description=_text(row.get("description")) or _text(row.get("details")),
        eligibility=_text(row.get("eligibility")),
        benefits=_text(row.get("benefits")),
        application_process=_text(row.get("application_process")) or _text(row.get("application")),
        documents_required=_text(row.get("documents_required")) or _text(row.get("documents")),
        state=state,
        category=_category_labels(row.get("category") or row.get("schemeCategory")),
        source_url=_text(row.get("source_url")),
        status=_text(row.get("status")),
        source_updated_at=row.get("source_updated_at") or None,
        last_verified_at=row.get("last_verified_at") or None,
        content_hash="0" * 64,
    )
    hash_fields = record.model_dump(
        mode="json",
        exclude={"scheme_id", "content_hash", "source_updated_at", "last_verified_at"},
    )
    return record.model_copy(update={"content_hash": _sha256(hash_fields)})
