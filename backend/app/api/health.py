from fastapi import APIRouter

from ..rag.retriever import retrieval_status
from ..schemas import HealthResponse, Language
from ..services.translation import SUPPORTED_LANGUAGES

router = APIRouter(tags=["service"])
API_VERSION = "2.0.0"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(version=API_VERSION, retrieval=retrieval_status())


@router.get("/languages", response_model=list[Language])
def languages() -> list[Language]:
    return [Language(code=code, name=name) for code, name in SUPPORTED_LANGUAGES.items()]
