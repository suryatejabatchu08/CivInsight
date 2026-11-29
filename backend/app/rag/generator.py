from ..config import get_settings
from ..schemas import ChatRequest, ChatResponse, Citation, RetrievedChunk


class GenerationUnavailable(RuntimeError):
    """Answer generation cannot serve this request."""


def generate_answer(request: ChatRequest, chunks: list[RetrievedChunk]) -> ChatResponse:
    """Developer 2 replaces this stub with grounded Groq generation."""
    if get_settings().retrieval_mode != "mock":
        raise GenerationUnavailable("Groq generation is not implemented in this scaffold.")

    return ChatResponse(
        answer="Chat preview. The source below is synthetic.",
        language=request.language,
        sources=[
            Citation(
                citation_id=index,
                scheme_id=chunk.scheme_id,
                scheme_name=chunk.scheme_name,
                section=chunk.section,
                source_url=chunk.source_url,
            )
            for index, chunk in enumerate(chunks, start=1)
        ],
        status="placeholder",
    )
