"""Developer 1 owns section-aware recursive splitting with a token budget."""

from ..schemas import SchemeRecord, Section


def scheme_sections(record: SchemeRecord) -> dict[Section, str]:
    sections: tuple[Section, ...] = (
        "description", "eligibility", "benefits", "application_process", "documents_required",
    )
    return {
        section: value for section in sections if (value := getattr(record, section))
    }
