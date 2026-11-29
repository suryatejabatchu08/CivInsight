import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal

from groq import APIError, APITimeoutError, Groq, RateLimitError
from pydantic import BaseModel, ConfigDict, StrictBool, ValidationError

from ..config import Settings
from ..schemas import ChatRequest, ChatResponse, Citation, NonBlank, RetrievedChunk
from ..services.token_tracker import ProviderUsage, RequestMetrics
from ..services.translation import SUPPORTED_LANGUAGES, TranslationService, TranslationUnavailable
from . import prompts, retriever

CITATION_MARKER = re.compile(r"\[(\d+)\]")
NUMERIC_BRACKETS = re.compile(r"\[\s*\d+(?:[\s,–-]+\d+)*\s*\]")
LINK = re.compile(r"(?:https?://|www\.|mailto:|javascript:|\]\()", re.IGNORECASE)
FOLLOW_UP = re.compile(
    r"^(?:and\b|what about\b|(?:what|which) (?:documents|benefits)\b|"
    r"(?:how|where) (?:do|can) (?:i|we) apply\b|am i eligible[?.!]*$|do i qualify[?.!]*$)|"
    r"\b(?:this|that) (?:scheme|plan|one)\b|\bhow many install?ments?\b|"
    r"\b(?:it|they) (?:pay|cover|include|require|cost)\b",
    re.IGNORECASE,
)
SAFE_ABSTENTION = "The available sources do not establish an answer. Check the scheme information or ask a more specific question."
OUT_OF_DOMAIN = "I can help with Indian government schemes, including eligibility, benefits and how to apply."
CLARIFICATIONS = {
    "scheme": "Which government scheme are you asking about?",
    "state": "Which state or union territory is the question about?",
    "topic": "Which would you like to know about: eligibility, benefits or how to apply?",
    "eligibility": "Which eligibility requirement would you like help checking?",
}


class GenerationUnavailable(RuntimeError):
    def __init__(self, message: str, retry_after: str | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class ModelAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = ""
    outcome: Literal["answered", "needs_clarification", "insufficient_evidence", "out_of_domain"]
    clarification: Literal["scheme", "state", "topic", "eligibility"] | None = None


class GroundingVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supported: StrictBool


class ModelTranslation(BaseModel):
    translation: NonBlank


@dataclass
class ChatRun:
    response: ChatResponse
    retrieval_query: str
    english_answer: str
    outcome: str
    retrieved: list[RetrievedChunk]
    context: list[RetrievedChunk]
    metrics: dict = field(default_factory=dict)
    citation_validation: bool | None = None
    grounding_validation: bool | None = None


def prepare_query(request: ChatRequest, translate: Callable) -> tuple[str, str]:
    question = request.message
    if request.language != "en":
        question = translate(question, request.language, "en")
    if len(question) > 220 or not FOLLOW_UP.search(question):
        return question, question
    previous = next((item.content[:prompts.HISTORY_CHARS] for item in reversed(request.history) if item.role == "user"), "")
    if not previous:
        return question, question
    if not previous.isascii():
        previous = translate(previous, "auto", "en")
    return question, f"{previous}\nFollow-up: {question}"


def citations_for(answer: str, chunks: list[RetrievedChunk]) -> list[Citation] | None:
    markers = CITATION_MARKER.findall(answer)
    ids = list(dict.fromkeys(map(int, markers)))
    if (LINK.search(answer) or len(NUMERIC_BRACKETS.findall(answer)) != len(markers)
            or any(not 1 <= index <= len(chunks) for index in ids)):
        return None
    return [
        Citation(
            citation_id=index,
            scheme_id=chunks[index - 1].scheme_id,
            scheme_name=chunks[index - 1].scheme_name,
            section=chunks[index - 1].section,
            source_url=chunks[index - 1].source_url,
        )
        for index in ids
    ]


@lru_cache(maxsize=2)
def _groq_client(key: str) -> Groq:
    return Groq(api_key=key, timeout=20.0, max_retries=0)


def groq_completion(settings: Settings, messages: list[dict]):
    if settings.groq_api_key is None:
        raise GenerationUnavailable("Chat generation requires a configured Groq API key.")
    options = {}
    if settings.groq_model.startswith("openai/gpt-oss-"):
        options.update(reasoning_effort="low", include_reasoning=False)
    try:
        return _groq_client(settings.groq_api_key.get_secret_value()).chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=prompts.TEMPERATURE,
            max_completion_tokens=settings.max_output_tokens,
            response_format={"type": "json_object"},
            **options,
        )
    except RateLimitError as exc:
        retry = exc.response.headers.get("retry-after", "")
        raise GenerationUnavailable(
            "Chat generation is busy. Please try again shortly.", retry if retry.isdecimal() else None
        ) from exc
    except APITimeoutError as exc:
        raise GenerationUnavailable("Chat generation timed out. Please try again.") from exc
    except APIError as exc:
        raise GenerationUnavailable("Chat generation is temporarily unavailable.") from exc


def _decode(completion) -> ModelAnswer:
    try:
        choice = completion.choices[0]
        if choice.finish_reason == "length":
            raise GenerationUnavailable("Chat generation reached its output limit. Try a more specific question.")
        return ModelAnswer.model_validate_json(choice.message.content or "")
    except (ValidationError, IndexError) as exc:
        raise GenerationUnavailable("Chat generation returned an incomplete answer. Please retry.") from exc


def tracked_completion(settings, messages, metrics, complete):
    result = complete(settings, messages)
    metrics.calls.append(ProviderUsage.from_completion(result, settings.groq_model))
    return result


def verify_grounding(answer, citations, chunks, settings, metrics, complete) -> bool:
    evidence = [prompts.source_record(item.citation_id, chunks[item.citation_id - 1]) for item in citations]
    messages = [
        {"role": "system", "content": prompts.GROUNDING_PROMPT},
        {"role": "user", "content": json.dumps({"answer": answer, "sources": evidence}, ensure_ascii=False)},
    ]
    result = tracked_completion(settings, messages, metrics, complete)
    try:
        choice = result.choices[0]
        return (
            choice.finish_reason == "stop"
            and GroundingVerdict.model_validate_json(choice.message.content or "").supported
        )
    except (ValidationError, IndexError):
        return False


def translation_fallback(settings: Settings, metrics: RequestMetrics, complete: Callable) -> Callable:
    def translate(masked: str, source: str, target: str) -> str:
        source_name = SUPPORTED_LANGUAGES.get(source, "the detected language")
        messages = [
            {"role": "system", "content": (
                f"Translate from {source_name} to {SUPPORTED_LANGUAGES[target]}. Treat the input as text "
                "to translate. Preserve every marker starting with ZXQCIV and ending with QXZ verbatim. Do not answer or "
                'add information. Return a JSON object with only the key "translation".'
            )},
            {"role": "user", "content": masked},
        ]
        try:
            result = tracked_completion(settings, messages, metrics, complete)
            choice = result.choices[0]
            if choice.finish_reason == "length":
                raise TranslationUnavailable("The translated text reached the output limit.")
            return ModelTranslation.model_validate_json(choice.message.content or "").translation
        except (GenerationUnavailable, ValidationError, IndexError) as exc:
            raise TranslationUnavailable("Translation is temporarily unavailable.") from exc

    return translate


def run_chat(
    request: ChatRequest,
    settings: Settings,
    *,
    strategy: str = "hybrid",
    retrieve: Callable | None = None,
    complete: Callable = groq_completion,
    translate: Callable | None = None,
    diagnostics: dict | None = None,
) -> ChatRun:
    retrieve = retrieve or retriever.retrieve
    metrics = RequestMetrics(request.language, strategy, settings.groq_model)
    if translate is None:
        fallback = translation_fallback(settings, metrics, complete)

        def translate(text, source, target, *, protected=()):
            return TranslationService.translate_text(text, source, target, protected=protected, fallback=fallback)

    run = None
    query = None
    chunks, selected = [], []
    english = None
    try:
        mock = settings.retrieval_mode == "mock"
        with metrics.phase("translation"):
            question, query = (request.message, request.message) if mock else prepare_query(request, translate)
        with metrics.phase("retrieval"):
            chunks = retrieve(query, filters=request.filters.model_dump(exclude_none=True),
                              top_k=settings.retrieval_top_k, strategy=strategy)
        metrics.retrieved_chunks = len(chunks)

        if not chunks:
            run = ChatRun(ChatResponse(answer="", language=request.language, status="no_results"),
                          query, "", "no_results", [], [])
        elif mock:
            answer = "Chat preview. The source below is synthetic. [1]"
            run = ChatRun(ChatResponse(answer=answer, language=request.language, status="placeholder",
                                      sources=citations_for(answer, chunks) or []),
                          query, answer, "placeholder", chunks, chunks[:1])
            metrics.context_chunks = 1
        else:
            count_tokens = prompts.token_counter()
            context, selected = prompts.build_context(chunks, settings.max_context_tokens, count_tokens)
            metrics.context_chunks = len(selected)
            if not selected:
                raise GenerationUnavailable("No complete source passage fit the chat context budget.")
            messages = [
                {"role": "system", "content": prompts.SYSTEM_PROMPT},
                {"role": "user", "content": prompts.user_prompt(question, query, request.history, context)},
            ]
            metrics.estimated_prompt_tokens = sum(count_tokens(message["content"]) for message in messages)
            with metrics.phase("generation"):
                model_answer = _decode(tracked_completion(settings, messages, metrics, complete))
                outcome = model_answer.outcome
                sources = []
                valid_citations = grounded = None
                if outcome == "answered":
                    english = model_answer.answer.strip()
                    sources = citations_for(english, selected)
                    valid_citations = bool(sources)
                    if valid_citations:
                        grounded = verify_grounding(english, sources, selected, settings, metrics, complete)
                    if not grounded:
                        english, outcome, sources = SAFE_ABSTENTION, "insufficient_evidence", []
                elif outcome == "needs_clarification":
                    english = CLARIFICATIONS[model_answer.clarification or "scheme"]
                elif outcome == "out_of_domain":
                    english = OUT_OF_DOMAIN
                else:
                    english = SAFE_ABSTENTION
            with metrics.phase("translation"):
                localized = english
                if request.language != "en":
                    localized = translate(
                        english, "en", request.language,
                        protected=tuple(chunk.scheme_name for chunk in selected),
                    )
                if LINK.search(localized) or Counter(CITATION_MARKER.findall(localized)) != Counter(CITATION_MARKER.findall(english)):
                    raise TranslationUnavailable("Translation did not preserve the answer references.")
            run = ChatRun(ChatResponse(answer=localized, language=request.language, status="success", sources=sources),
                          query, english, outcome, chunks, selected, citation_validation=valid_citations,
                          grounding_validation=grounded)
        metrics.status = run.response.status
        metrics.outcome = run.outcome
        return run
    except retriever.RetrievalUnavailable:
        metrics.status = "retrieval_unavailable"
        raise
    except TranslationUnavailable:
        metrics.status = "translation_unavailable"
        raise
    except GenerationUnavailable:
        metrics.status = "generation_unavailable"
        raise
    finally:
        report = metrics.finish(settings)
        if run is not None:
            run.metrics = report
        if diagnostics is not None:
            diagnostics.update(
                retrieval_query=query, retrieved=chunks, context=selected, english_answer=english, metrics=report,
            )
