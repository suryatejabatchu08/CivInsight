from fastapi import APIRouter

from ..config import get_settings
from ..rag import generator, retriever
from ..schemas import ChatRequest, ChatResponse, ErrorResponse
from ..services.translation import TranslationUnavailable
from .errors import VALIDATION_RESPONSE, api_error

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={**VALIDATION_RESPONSE, 503: {"model": ErrorResponse}},
)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        return generator.run_chat(request, get_settings()).response
    except retriever.RetrievalUnavailable as exc:
        raise api_error(503, "retrieval_unavailable", "The scheme search is temporarily unavailable.") from exc
    except TranslationUnavailable as exc:
        raise api_error(503, "generation_unavailable", "Translation is temporarily unavailable. Try again or choose English.") from exc
    except generator.GenerationUnavailable as exc:
        error = api_error(503, "generation_unavailable", str(exc))
        if exc.retry_after:
            error.headers = {"Retry-After": exc.retry_after}
        raise error from exc
