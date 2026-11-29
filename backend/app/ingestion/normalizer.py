import hashlib
import json
import re
import unicodedata
from typing import Any

from bs4 import BeautifulSoup

from ..schemas import SchemeRecord

HTML = re.compile(r"</?(?:[a-z][\w-]*)(?:\s[^<]*?)?\s*/?>", re.I)
ARCHIVED = {"archived", "discontinued", "inactive", "closed"}


def _text(value: Any) -> str | None:
    if isinstance(value, list):
        return "\n".join(f"- {item}" for item in filter(None, map(_text, value))) or None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if not isinstance(value, str):
        return None
    value = unicodedata.normalize("NFC", value).replace("\ufeff", "").replace("\xa0", " ")
    if HTML.search(value) or re.search(r"&(?:#\d+|#x[\da-f]+|[a-z][a-z0-9]+);", value, re.I):
        doc = BeautifulSoup(value, "html.parser")
        for element in doc.select("script, style, template"):
            element.decompose()
        for item in doc.find_all("li"):
            ordered = item.parent.name == "ol"
            start = item.parent.get("start", "1")
            first = int(start) if start.lstrip("-").isdigit() else 1
            marker = f"{first + len(item.find_previous_siblings('li'))}. " if ordered else "- "
            item.insert_before("\n" + marker)
            item.append("\n")
        for block in doc.select("p, br, div, blockquote, h1, h2, h3, tr"):
            block.append("\n")
            if block.name != "br":
                block.insert_before("\n")
        for cell in doc.select("td, th"):
            cell.append(" ")
        value = doc.get_text().replace("\xa0", " ")
    value = "\n".join(re.sub(r"[^\S\n]+", " ", line).strip() for line in value.splitlines())
    return re.sub(r"\n{3,}", "\n\n", value).strip() or None


def _labels(value: Any, separator: str) -> list[str]:
    parts = re.split(separator, value) if isinstance(value, str) else (value if isinstance(value, list) else [])
    labels = {label.casefold(): label for label in filter(None, map(_text, parts))}
    return [labels[key] for key in sorted(labels)]


def _sha256(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def normalize_scheme(row: dict[str, Any]) -> SchemeRecord:
    name = _text(row.get("name")) or _text(row.get("scheme_name"))
    state = _text(row.get("state"))
    scope_label = (_text(row.get("scope")) or _text(row.get("level")) or "").casefold()
    scope = {"central": "central", "national": "central", "state": "state"}.get(scope_label)
    status = (_text(row.get("status")) or "").casefold() or None
    if status in ARCHIVED:
        status = "archived"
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
        scope=scope,
        category=_labels(row.get("category") or row.get("schemeCategory"), r",(?!\s*IT & Communications)\s+"),
        tags=_labels(row.get("tags"), r",\s*"),
        source_url=_text(row.get("source_url")),
        status=status,
        source_updated_at=_text(row.get("source_updated_at")),
        last_verified_at=_text(row.get("last_verified_at")),
        content_hash="0" * 64,
    )
    hash_fields = record.model_dump(
        mode="json",
        exclude={"scheme_id", "content_hash", "source_updated_at", "last_verified_at"},
    )
    return record.model_copy(update={"content_hash": _sha256(hash_fields)})
