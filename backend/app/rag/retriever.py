from ..config import get_settings
from ..schemas import RetrievalStrategy, RetrievedChunk, SchemeFilters

STRATEGIES: frozenset[RetrievalStrategy] = frozenset({"dense", "sparse", "hybrid"})


class RetrievalUnavailable(RuntimeError):
    """The configured retrieval service cannot serve a search."""


_MOCK_CHUNK = RetrievedChunk(
    chunk_id="example-education-eligibility",
    scheme_id="scheme-001",
    scheme_name="Example scheme",
    section="eligibility",
    text="Synthetic eligibility passage for integration testing.",
    state="Telangana",
    category=["Education & Learning"],
    score=1.0,
)


def retrieval_status() -> str:
    return "mock" if get_settings().retrieval_mode == "mock" else "unavailable"


def retrieve(
    query: str,
    filters: dict | None = None,
    top_k: int = 5,
    strategy: str = "hybrid",
) -> list[RetrievedChunk]:
    """Return ranked chunks for an English query. Synthetic data requires explicit opt-in."""
    if not query.strip() or top_k < 1 or strategy not in STRATEGIES:
        raise ValueError("Provide a query, a positive top_k and a supported retrieval strategy.")
    scheme_filters = SchemeFilters.model_validate(filters if filters is not None else {})
    if get_settings().retrieval_mode != "mock":
        raise RetrievalUnavailable("Qdrant retrieval is not implemented in this scaffold.")
    if scheme_filters.matches(_MOCK_CHUNK.state, _MOCK_CHUNK.category):
        return [_MOCK_CHUNK.model_copy(deep=True)]
    return []
