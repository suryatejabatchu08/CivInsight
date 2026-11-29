import re
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from uuid import NAMESPACE_URL, uuid5

from tokenizers import Tokenizer

from ..schemas import SchemeRecord, Section

HEADINGS: dict[Section, str] = {
    "description": "Overview",
    "eligibility": "Eligibility",
    "benefits": "Benefits",
    "application_process": "Application process",
    "documents_required": "Required documents",
}
BOUNDARIES = (
    re.compile(r"\n\s*\n"),
    re.compile(r"\n(?=\s*(?:[-*•]|\d+[.)])\s)"),
    re.compile(r"\n|(?<=[.!?।])\s+"),
    re.compile(r"\s+"),
)


@dataclass(frozen=True)
class Chunk:
    id: str
    section: Section
    text: str
    embedding_text: str
    sections: tuple[Section, ...]


def scheme_sections(record: SchemeRecord) -> dict[Section, str]:
    return {section: value for section in HEADINGS if (value := getattr(record, section))}


def point_id(scheme_id: str, section: str, position: int) -> str:
    return str(uuid5(NAMESPACE_URL, f"civinsight:chunk:v1:{scheme_id}:{section}:{position}"))


def _preferred_end(boundaries: tuple[list[int], ...], low: int, high: int) -> int:
    if not boundaries:
        return high
    positions = boundaries[0]
    index = bisect_right(positions, high) - 1
    if index >= 0 and positions[index] >= low:
        return positions[index]
    return _preferred_end(boundaries[1:], low, high)


def _windows(
    text: str, header: str, tokenizer: Tokenizer, target: int, maximum: int, overlap: int
) -> Iterator[str]:
    offsets = [end for _, end in tokenizer.encode(text, add_special_tokens=False).offsets]
    if not offsets:
        return
    boundaries = tuple([match.end() for match in pattern.finditer(text)] for pattern in BOUNDARIES)
    content_budget = max(1, target - len(tokenizer.encode(header).ids))
    start = 0
    while start < len(text):
        first = bisect_right(offsets, start)
        ideal = first + content_budget
        if ideal >= len(offsets):
            end = len(text)
        else:
            low = offsets[first + max(0, content_budget // 2 - 1)]
            end = _preferred_end(boundaries, low, offsets[ideal - 1])
        while len(tokenizer.encode(header + text[start:end].strip()).ids) > maximum:
            last = bisect_right(offsets, end - 1) - 1
            if last < first:
                raise ValueError("Chunk budget is too small for the header and a content token.")
            end = offsets[last]
        passage = text[start:end].strip()
        if passage:
            yield passage
        if end >= len(text):
            return
        included = bisect_right(offsets, end)
        rewind = included - overlap
        next_start = offsets[rewind - 1] if overlap and rewind > first else end
        start = next_start if start < next_start <= end else end


def section_chunks(
    record: SchemeRecord, tokenizer: Tokenizer, target: int, maximum: int, overlap: int
) -> list[Chunk]:
    chunks = []
    sections = scheme_sections(record) or {"description": record.name}
    for section, content in sections.items():
        name_offsets = tokenizer.encode(record.name, add_special_tokens=False).offsets
        title_budget = max(1, target // 4)
        title = record.name if len(name_offsets) <= title_budget else record.name[:name_offsets[title_budget - 1][1]]
        header = f"{title}\n{HEADINGS[section]}\n"
        seen = set()
        for text in _windows(content, header, tokenizer, target, maximum, overlap):
            if text not in seen:
                chunks.append(Chunk(point_id(record.scheme_id, section, len(seen)), section, text, header + text, (section,)))
                seen.add(text)
    return chunks
