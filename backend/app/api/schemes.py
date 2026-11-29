from typing import Annotated

from fastapi import APIRouter, Query

from ..config import get_settings
from ..schemas import ErrorResponse, FilterValue, SchemeFilters, SchemeId, SchemePage, SchemeRecord
from ..services.storage import load_catalog
from .errors import VALIDATION_RESPONSE, api_error

router = APIRouter(tags=["schemes"])


def _catalog() -> dict[str, SchemeRecord]:
    try:
        return load_catalog(get_settings().schemes_data_path)
    except (OSError, ValueError) as exc:
        raise api_error(503, "catalog_unavailable", "The scheme catalog could not be loaded.") from exc


@router.get(
    "/schemes",
    response_model=SchemePage,
    responses={**VALIDATION_RESPONSE, 503: {"model": ErrorResponse}},
)
def list_schemes(
    state: FilterValue | None = None,
    category: FilterValue | None = None,
    q: Annotated[FilterValue | None, Query(description="Search names and descriptions.")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> SchemePage:
    filters = SchemeFilters(state=state, category=category)
    term = q.casefold() if q else ""
    matches = [
        scheme for scheme in _catalog().values()
        if filters.matches(scheme.state, scheme.category)
        and (not term or term in scheme.name.casefold() or term in (scheme.description or "").casefold())
    ]
    offset = (page - 1) * page_size
    return SchemePage(items=matches[offset:offset + page_size], page=page, page_size=page_size, total=len(matches))


@router.get(
    "/schemes/{scheme_id}",
    response_model=SchemeRecord,
    responses={**VALIDATION_RESPONSE, 404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def scheme_details(scheme_id: SchemeId) -> SchemeRecord:
    scheme = _catalog().get(scheme_id)
    if scheme is None:
        raise api_error(404, "scheme_not_found", "No scheme was found for this ID.")
    return scheme
