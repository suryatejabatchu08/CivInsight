import logging
import sqlite3

from qdrant_client import models

from ..config import Settings, get_settings
from ..schemas import RetrievalStrategy, RetrievedChunk, SchemeFilters
from ..services import storage
from .embeddings import get_embeddings
from .vector_store import NETWORK_ERRORS, IndexUnavailable, Profile, VectorStore, query_filter

STRATEGIES: frozenset[RetrievalStrategy] = frozenset({"dense", "sparse", "hybrid"})
logger = logging.getLogger(__name__)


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


def _owner(db, store: VectorStore) -> str:
    bound = storage.binding(db)
    if not bound or bound["target"] != store.target:
        raise IndexUnavailable("The configured catalog and Qdrant index are not bound. Run ingestion first.")
    return bound["owner"]


def retrieval_status() -> str:
    settings = get_settings()
    if settings.retrieval_mode == "mock":
        return "mock"
    try:
        store = VectorStore(settings)
        with storage.open_catalog(settings.catalog_db_path) as db:
            store.ensure(_owner(db, store))
    except (IndexUnavailable, sqlite3.Error, OSError, *NETWORK_ERRORS):
        return "unavailable"
    return "ready"


def search_points(
    settings: Settings, query: str, filters: SchemeFilters, top_k: int, strategy: str, *,
    profile: Profile = "section", exact: bool = False,
):
    store = VectorStore(settings, profile)
    with storage.open_catalog(settings.catalog_db_path) as db:
        store.ensure(_owner(db, store))
        categories = storage.category_labels(db, filters.category) if filters.category else []
        pending = storage.pending_ids(db)
    if filters.category and not categories:
        return []

    where = query_filter(filters, categories, pending)
    embed = get_embeddings(
        settings.dense_embedding_model, settings.sparse_embedding_model,
        settings.embedding_cache_path, settings.embedding_threads,
    )
    dense_params = models.SearchParams(hnsw_ef=settings.hnsw_ef, exact=exact)
    args = {"collection_name": store.name, "limit": top_k, "query_filter": where, "with_payload": True}
    if strategy == "dense":
        args.update(query=embed.dense_query(query), using="dense", search_params=dense_params)
    elif strategy == "sparse":
        args.update(query=embed.sparse_query(query), using="sparse")
    else:
        candidates = max(settings.retrieval_candidate_k, top_k)
        args.update(
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            prefetch=[
                models.Prefetch(
                    query=embed.dense_query(query), using="dense", filter=where,
                    params=dense_params, limit=candidates,
                ),
                models.Prefetch(query=embed.sparse_query(query), using="sparse", filter=where, limit=candidates),
            ],
        )
    return store.client.query_points(**args).points


def retrieve(
    query: str, filters: dict | None = None, top_k: int = 5, strategy: str = "hybrid"
) -> list[RetrievedChunk]:
    """Return ranked chunks for an English query. Qdrant scores are strategy-specific."""
    if not query.strip() or top_k < 1 or strategy not in STRATEGIES:
        raise ValueError("Provide a query, a positive top_k and a supported retrieval strategy.")
    requested = SchemeFilters.model_validate(filters if filters is not None else {})
    settings = get_settings()
    if settings.retrieval_mode == "mock":
        return [_MOCK_CHUNK.model_copy(deep=True)] if requested.matches(_MOCK_CHUNK.state, _MOCK_CHUNK.category) else []
    try:
        points = search_points(settings, query.strip(), requested, top_k, strategy)
        return [
            RetrievedChunk.model_validate({**(point.payload or {}), "chunk_id": str(point.id), "score": point.score})
            for point in points
        ]
    except IndexUnavailable as exc:
        raise RetrievalUnavailable(str(exc)) from exc
    except (sqlite3.Error, OSError, ValueError, RuntimeError, *NETWORK_ERRORS) as exc:
        logger.warning("Retrieval failed (%s)", type(exc).__name__)
        raise RetrievalUnavailable("The scheme index is unavailable. Check Qdrant and the catalog.") from exc
