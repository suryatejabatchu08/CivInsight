import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Query

from ..config import get_settings
from ..schemas import CatalogFilters, ErrorResponse, FilterValue, SchemeFilters, SchemeId, SchemePage, SchemeRecord
from ..services import storage
from .errors import VALIDATION_RESPONSE, api_error

router = APIRouter(tags=["schemes"])
CATALOG_UNAVAILABLE = {503: {"model": ErrorResponse}}


@contextmanager
def _catalog() -> Iterator[sqlite3.Connection]:
    try:
        with storage.open_catalog(get_settings().catalog_db_path) as catalog:
            yield catalog
    except (OSError, sqlite3.Error, ValueError) as exc:
        raise api_error(503, "catalog_unavailable", "The scheme catalog is unavailable. Import the catalog first.") from exc


@router.get("/schemes", response_model=SchemePage, responses={**VALIDATION_RESPONSE, **CATALOG_UNAVAILABLE})
def list_schemes(
    state: FilterValue | None = None,
    category: FilterValue | None = None,
    q: Annotated[FilterValue | None, Query(description="Search names and descriptions.")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    active_only: bool = False,
) -> SchemePage:
    with _catalog() as catalog:
        return storage.list_schemes(catalog, SchemeFilters(state=state, category=category), q, active_only, page, page_size)


@router.get("/scheme-filters", response_model=CatalogFilters, responses=CATALOG_UNAVAILABLE)
def catalog_filters() -> CatalogFilters:
    with _catalog() as catalog:
        return storage.catalog_filters(catalog)


@router.get(
    "/schemes/{scheme_id}",
    response_model=SchemeRecord,
    responses={**VALIDATION_RESPONSE, 404: {"model": ErrorResponse}, **CATALOG_UNAVAILABLE},
)
def scheme_details(scheme_id: SchemeId) -> SchemeRecord:
    with _catalog() as catalog:
        scheme = storage.get_scheme(catalog, scheme_id)
    if scheme is None:
        raise api_error(404, "scheme_not_found", "No scheme was found for this ID.")
    return scheme
