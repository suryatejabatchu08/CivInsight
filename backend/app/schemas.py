from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
FilterValue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
SchemeId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]+$", max_length=160)]
LanguageCode = Literal["en", "hi", "te", "ta", "ml", "kn", "bn", "mr", "gu", "pa", "ur", "or", "as"]
Section = Literal["description", "eligibility", "benefits", "application_process", "documents_required"]
RetrievalStrategy = Literal["dense", "sparse", "hybrid"]


class SchemeRecord(BaseModel):
    scheme_id: SchemeId
    name: NonBlank
    description: str | None = None
    eligibility: str | None = None
    benefits: str | None = None
    application_process: str | None = None
    documents_required: str | None = None
    state: str | None = None
    scope: Literal["central", "state"] | None = None
    category: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    source_url: HttpUrl | None = None
    status: str | None = None
    source_updated_at: date | datetime | None = None
    last_verified_at: date | datetime | None = None
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class RetrievedChunk(BaseModel):
    chunk_id: NonBlank
    scheme_id: SchemeId
    scheme_name: NonBlank
    section: Section
    text: NonBlank
    source_url: HttpUrl | None = None
    state: str | None = None
    category: list[str] = Field(default_factory=list)
    score: float = Field(allow_inf_nan=False)


class SchemeFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: FilterValue | None = None
    category: FilterValue | None = None

    def matches(self, state: str | None, categories: list[str], scope: str | None = None) -> bool:
        if self.state and scope != "central" and (state is None or state.casefold() != self.state.casefold()):
            return False
        if self.category:
            return any(self.category.casefold() in category.casefold() for category in categories)
        return True


class HistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: Message


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Message
    language: LanguageCode = "en"
    filters: SchemeFilters = Field(default_factory=SchemeFilters)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=8)


class Citation(BaseModel):
    citation_id: int = Field(ge=1)
    scheme_id: SchemeId
    scheme_name: NonBlank
    section: Section
    source_url: HttpUrl | None = None


class ChatResponse(BaseModel):
    answer: str
    language: LanguageCode
    sources: list[Citation] = Field(default_factory=list)
    status: Literal["success", "no_results", "placeholder"]


class SchemePage(BaseModel):
    items: list[SchemeRecord]
    page: int
    page_size: int
    total: int


class CatalogFilters(BaseModel):
    states: list[str]
    categories: list[str]


class Language(BaseModel):
    code: LanguageCode
    name: str


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str
    retrieval: Literal["mock", "unavailable", "ready"]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
