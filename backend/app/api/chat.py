from fastapi import APIRouter

from ..config import get_settings
from ..rag import generator, retriever
from ..schemas import ChatRequest, ChatResponse, ErrorResponse
from .errors import VALIDATION_RESPONSE, api_error

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={**VALIDATION_RESPONSE, 503: {"model": ErrorResponse}},
)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        chunks = retriever.retrieve(
            request.message,
            filters=request.filters.model_dump(exclude_none=True),
            top_k=get_settings().retrieval_top_k,
            strategy="hybrid",
        )
    except retriever.RetrievalUnavailable as exc:
        raise api_error(503, "retrieval_unavailable", str(exc)) from exc

    if not chunks:
        return ChatResponse(answer="", language=request.language, status="no_results")

    try:
        return generator.generate_answer(request, chunks)
    except generator.GenerationUnavailable as exc:
        raise api_error(503, "generation_unavailable", str(exc)) from exc
