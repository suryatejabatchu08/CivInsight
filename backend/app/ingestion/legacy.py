"""Controlled character-splitting baseline based on setup_db.py at ac575be."""

import re

from ..schemas import SchemeRecord, Section
from .chunker import Chunk, point_id

_SEPARATORS = ("\n\n", "\n", " ", "")
_SIZE = 1500
_OVERLAP = 150


def _split(text: str, separators: tuple[str, ...], start: int = 0) -> list[tuple[int, int]]:
    separator = next(separator for separator in separators if separator in text)
    if separator:
        starts = [0, *(match.start() for match in re.finditer(re.escape(separator), text) if match.start())]
    else:
        starts = list(range(len(text)))
    spans = []
    window: list[tuple[int, int]] = []
    for begin, end in zip(starts, [*starts[1:], len(text)]):
        if end - begin >= _SIZE and separator:
            if window:
                spans.append((window[0][0], window[-1][1]))
                window = []
            after = separators[separators.index(separator) + 1:]
            spans.extend(_split(text[begin:end], after, start + begin))
            continue
        if window and end - (window[0][0] - start) > _SIZE:
            spans.append((window[0][0], window[-1][1]))
            while window and (
                window[-1][1] - window[0][0] > _OVERLAP or start + end - window[0][0] > _SIZE
            ):
                window.pop(0)
        window.append((start + begin, start + end))
    if window:
        spans.append((window[0][0], window[-1][1]))
    return spans


def legacy_chunks(record: SchemeRecord) -> list[Chunk]:
    text = (
        f"\nScheme Name: {record.name}\n"
        f"State/Level: {record.state or (record.scope or 'N/A').title()}\n"
        f"Category: {', '.join(record.category) or 'N/A'}\n"
    )
    sections: tuple[tuple[Section, str], ...] = (
        ("description", "Description"),
        ("eligibility", "Eligibility Criteria"),
        ("benefits", "Benefits"),
        ("application_process", "Application Process"),
        ("documents_required", "Required Documents"),
    )
    locations = {}
    for section, heading in sections:
        prefix = heading + ": "
        value = getattr(record, section)
        if value:
            locations[section] = (len(text) + len(prefix), len(text) + len(prefix) + len(value))
        text += prefix + (value or "N/A") + "\n"
    text += f"Tags: {', '.join(record.tags) or 'N/A'}\n---\n"

    chunks = []
    for begin, end in _split(text, _SEPARATORS):
        passage = text[begin:end].strip()
        if not passage:
            continue
        labels = tuple(section for section, (low, high) in locations.items() if low < end and high > begin)
        chunks.append(Chunk(
            point_id(record.scheme_id, "legacy", len(chunks)), labels[0] if labels else "description",
            passage, passage, labels,
        ))
    return chunks
