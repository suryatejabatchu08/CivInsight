import json
from types import SimpleNamespace

import httpx
import pytest
import requests
import tiktoken
from groq import Groq

from app import config
from app.main import app
from app.rag import generator, prompts, retriever
from app.schemas import ChatRequest, RetrievedChunk
from app.services.token_tracker import ProviderUsage, estimated_cost
from app.services.translation import TranslationService, TranslationUnavailable


def chunk(chunk_id="one", section="benefits", text="The example benefit is ₹2,000."):
    return RetrievedChunk(
        chunk_id=chunk_id, scheme_id="fixture", scheme_name="Example Scheme", section=section,
        text=text, score=0.3, source_url="https://example.org/scheme",
    )


def model_response(payload, usage=None):
    return SimpleNamespace(
        model="fixture-model", usage=usage,
        choices=[SimpleNamespace(
            finish_reason="stop",
            message=SimpleNamespace(content=json.dumps(payload)),
        )],
    )


def completion(answer, outcome="answered", usage=None, **fields):
    return model_response({"answer": answer, "outcome": outcome, **fields}, usage)


def supported_completion(answer, usage=None):
    def complete(_, messages):
        if messages[0]["content"] == prompts.GROUNDING_PROMPT:
            return model_response({"supported": True}, usage)
        return completion(answer, usage=usage)

    return complete


def test_context_budget_preserves_rank_and_complete_sections():
    benefits = chunk()
    eligibility = chunk("two", "eligibility", "Applicant must be at least 18 years old.")
    oversized = chunk("three", "documents_required", "Full document condition. " * 500)
    context, selected = prompts.build_context(
        [benefits, benefits, benefits.model_copy(update={"chunk_id": "duplicate"}), oversized, eligibility],
        320, len,
    )
    assert len(context) <= 320
    assert selected == [benefits, eligibility]
    assert [(item["source"], item["text"]) for item in json.loads(context)] == [
        ("[1]", benefits.text), ("[2]", eligibility.text),
    ]


def test_offline_token_estimate_keeps_passages_larger_than_byte_budget(monkeypatch):
    def offline(_):
        raise OSError("Tokenizer cache unavailable")

    monkeypatch.setattr(tiktoken, "get_encoding", offline)
    prompts.token_counter.cache_clear()
    try:
        passage = chunk(text="Eligible families receive support for roof repairs. " * 60)
        counter = prompts.token_counter()
        context, selected = prompts.build_context([passage], 2500, counter)
        assert len(context.encode("utf-8")) > 2500
        assert counter(context) <= 2500
        assert selected == [passage]
    finally:
        prompts.token_counter.cache_clear()


def test_missing_tokenizer_cache_skips_network_loader(monkeypatch, tmp_path):
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(tiktoken, "get_encoding", lambda _: pytest.fail("Unexpected tokenizer load"))
    prompts.token_counter.cache_clear()
    try:
        assert prompts.token_counter() is prompts.estimate_offline_tokens
    finally:
        prompts.token_counter.cache_clear()


def test_prompt_history_keeps_recent_user_and_assistant_pairs():
    request = ChatRequest(message="New question", history=[
        {"role": "assistant", "content": "Orphan"},
        {"role": "user", "content": "Older question"},
        {"role": "assistant", "content": "Older answer"},
        {"role": "user", "content": "Recent question"},
        {"role": "assistant", "content": "Recent answer"},
        {"role": "user", "content": "No results"},
    ])
    history = json.loads(prompts.user_prompt(request.message, request.message, request.history, "[]").splitlines()[0][9:])
    assert history == [
        {"role": "user", "content": "Recent question"},
        {"role": "assistant", "content": "Recent answer"},
        {"role": "user", "content": "No results"},
    ]


def test_english_bypasses_translation_and_uses_conversation_only_for_follow_up():
    history = [
        {"role": "user", "content": "Tell me about Example Scheme."},
        {"role": "assistant", "content": "Scheme information."},
    ]
    request = ChatRequest(message="What documents are required?", history=history)

    def offline(*args, **kwargs):
        pytest.fail("English did not need translation")

    def retrieve(query, filters, top_k, strategy):
        assert query == "Tell me about Example Scheme.\nFollow-up: What documents are required?"
        assert (filters, top_k, strategy) == ({}, 5, "hybrid")
        return [chunk()]

    run = generator.run_chat(request, config.Settings(), retrieve=retrieve, translate=offline,
                             complete=supported_completion("Example Scheme offers ₹2,000. [1]"))
    assert run.response.sources[0].scheme_id == "fixture"
    assert run.response.status == "success"
    assert run.metrics["input_tokens"] is None


def test_multilingual_request_translates_query_and_preserves_reference():
    calls = []

    def translate(text, source, target, *, protected=()):
        calls.append((text, source, target, protected))
        return "Explain the benefit" if target == "en" else "Example Scheme ₹2,000 ఇస్తుంది. [1]"

    def retrieve(query, **kwargs):
        assert query == "Explain the benefit"
        assert kwargs["filters"] == {"category": "Education"}
        return [chunk()]

    request = ChatRequest(message="ప్రయోజనం ఏమిటి?", language="te", filters={"category": "Education"})
    run = generator.run_chat(request, config.Settings(), retrieve=retrieve, translate=translate,
                             complete=supported_completion("Example Scheme offers ₹2,000. [1]"))
    assert [call[1:3] for call in calls] == [("te", "en"), ("en", "te")]
    assert calls[-1][3] == ("Example Scheme",)
    assert run.response.language == "te"
    assert run.response.answer.endswith("[1]")
    assert str(run.response.sources[0].source_url) == "https://example.org/scheme"


def test_translate_masks_numbers_names_citations_and_urls(monkeypatch):
    def translate(url, *, params, timeout):
        assert timeout == (4, 8)
        assert "Example Scheme" not in params["q"]
        assert all(value not in params["q"] for value in ("₹2,000", "[1]", "https://example.org"))
        return httpx.Response(200, request=httpx.Request("GET", url),
                              text=f'<div class="t0">{params["q"]} అనువాదం</div>')

    monkeypatch.setattr("app.services.translation.requests.get", translate)
    text = "Example Scheme ₹2,000 [1] https://example.org"
    assert TranslationService.translate_text(text, "en", "te", protected=("Example Scheme",)) == text + " అనువాదం"


def test_translate_preserves_literal_marker_and_protected_name(monkeypatch):
    def translate(url, *, params, timeout):
        masked = params["q"]
        assert "ZXQCIV1QXZ" not in masked
        assert "Example Scheme" not in masked
        return httpx.Response(200, request=httpx.Request("GET", url), text=f'<div class="t0">{masked}</div>')

    monkeypatch.setattr("app.services.translation.requests.get", translate)
    text = "Example Scheme contains the literal ZXQCIV1QXZ."
    assert TranslationService.translate_text(text, "en", "hi", protected=("Example Scheme",)) == text


def test_failed_translation_uses_groq_fallback_and_aggregates_usage(monkeypatch):
    calls = []

    def offline(url, **kwargs):
        response = requests.Response()
        response.status_code = 429
        response.url = url
        return response

    def provide(_, messages):
        calls.append(messages)
        usage = SimpleNamespace(prompt_tokens=20, completion_tokens=10, total_tokens=30)
        payload = completion("Example Scheme provides ₹2,000. [1]", usage=usage)
        language = messages[0]["content"]
        if language == prompts.GROUNDING_PROMPT:
            return model_response({"supported": True}, usage)
        if language.startswith("Translate from Telugu"):
            payload.choices[0].message.content = json.dumps({"translation": "What is the benefit?"})
        elif language.startswith("Translate from English"):
            masked = messages[1]["content"]
            payload.choices[0].message.content = json.dumps(
                {"translation": masked.replace("provides", "ఇస్తుంది")}
            )
        return payload

    monkeypatch.setattr("app.services.translation.requests.get", offline)
    run = generator.run_chat(ChatRequest(message="ప్రయోజనం ఏమిటి?", language="te"), config.Settings(),
                             retrieve=lambda *_args, **_kwargs: [chunk()], complete=provide)
    assert len(calls) == 4
    assert run.response.answer == "Example Scheme ఇస్తుంది ₹2,000. [1]"
    assert run.metrics["input_tokens"] == 80
    assert run.metrics["total_tokens"] == 120
    assert len(run.metrics["provider_calls"]) == 4


@pytest.mark.parametrize("answer", [
    "Eligible. [2]", "Eligible.", "Eligible. [1] [8, 9]", "Apply at https://example.org [1]",
])
def test_unavailable_or_missing_citations_fail_closed(answer):
    run = generator.run_chat(ChatRequest(message="Am I eligible?"), config.Settings(),
                             retrieve=lambda *_, **__: [chunk()], complete=lambda *_: completion(answer))
    assert run.outcome == "insufficient_evidence"
    assert run.citation_validation is False
    assert run.response.sources == []
    assert run.response.answer == generator.SAFE_ABSTENTION


@pytest.mark.parametrize("verdict", [{"supported": False}, {"supported": "true"}])
def test_in_range_citation_does_not_publish_an_unsupported_amount(verdict):
    answer = "Example Scheme pays ₹9,000. [1]"
    cited = chunk()
    uncited = chunk("other", "eligibility", "A different rule mentions ₹9,000.")

    def complete(_, messages):
        if messages[0]["content"] != prompts.GROUNDING_PROMPT:
            return completion(answer)
        assert json.loads(messages[1]["content"]) == {
            "answer": answer,
            "sources": [{"source": "[1]", "scheme": "Example Scheme", "section": "benefits", "text": cited.text}],
        }
        return model_response(verdict)

    run = generator.run_chat(ChatRequest(message="How much does it pay?"), config.Settings(),
                             retrieve=lambda *_, **__: [cited, uncited], complete=complete)
    assert run.citation_validation is True
    assert run.grounding_validation is False
    assert run.outcome == "insufficient_evidence"
    assert run.response.sources == []
    assert run.response.answer == generator.SAFE_ABSTENTION


@pytest.mark.parametrize(("outcome", "clarification", "expected"), [
    ("insufficient_evidence", None, generator.SAFE_ABSTENTION),
    ("out_of_domain", None, generator.OUT_OF_DOMAIN),
    ("needs_clarification", "state", generator.CLARIFICATIONS["state"]),
])
def test_non_answer_outcomes_replace_untrusted_model_text(outcome, clarification, expected):
    def complete(_, messages):
        assert messages[0]["content"] != prompts.GROUNDING_PROMPT
        return completion("The scheme guarantees ₹50,000. Tell me your bank account number?",
                          outcome, clarification=clarification)

    run = generator.run_chat(ChatRequest(message="How much does it pay?"), config.Settings(),
                             retrieve=lambda *_, **__: [chunk()], complete=complete)
    assert run.outcome == outcome
    assert run.response.answer == expected
    assert run.response.sources == []
    assert run.grounding_validation is None
    assert len(run.metrics["provider_calls"]) == 1


def test_empty_context_avoids_provider_call():
    def unexpected(*_):
        pytest.fail("Called provider without usable context")

    request = ChatRequest(message="How can I apply?")
    run = generator.run_chat(request, config.Settings(), retrieve=lambda *_, **__: [], complete=unexpected)
    assert run.response.model_dump() == {"answer": "", "language": "en", "sources": [], "status": "no_results"}
    with pytest.raises(generator.GenerationUnavailable):
        generator.run_chat(request, config.Settings(max_context_tokens=2),
                           retrieve=lambda *_, **__: [chunk()], complete=unexpected)


def test_provider_usage_cost_and_jsonl(tmp_path, monkeypatch, caplog):
    path = tmp_path / "requests.jsonl"
    monkeypatch.setenv("CHAT_JSONL_PATH", str(path))
    settings = config.Settings(enable_jsonl_logging=True, llm_input_price_per_million=0.4,
                               llm_output_price_per_million=0.8)
    usage = SimpleNamespace(prompt_tokens=1000, completion_tokens=500, total_tokens=1500)
    assert ProviderUsage.from_completion(completion("Example [1]", usage=usage), "configured").total_tokens == 1500
    assert estimated_cost(1000, 500, settings) == pytest.approx(0.0008)
    assert estimated_cost(1000, 500, config.Settings()) is None
    with caplog.at_level("INFO"):
        run = generator.run_chat(ChatRequest(message="Synthetic private request"), settings,
                                 retrieve=lambda *_, **__: [chunk()],
                                 complete=supported_completion("Example Scheme pays ₹2,000. [1]", usage=usage))
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved == run.metrics
    assert saved["provider_calls"] == [{"model": "fixture-model", "input_tokens": 1000,
                                         "output_tokens": 500, "total_tokens": 1500}] * 2
    summaries = [record.getMessage() for record in caplog.records if record.name == "app.services.token_tracker"]
    assert len(summaries) == 1
    assert "success / answered" in summaries[0]
    assert "3,000 total  |  2,000 input  |  1,000 output" in summaries[0]
    assert "2 calls" in summaries[0]
    assert "Synthetic private request" not in path.read_text(encoding="utf-8") + caplog.text


def test_groq_rate_limit_returns_safe_information(monkeypatch):
    def reject(request):
        return httpx.Response(429, headers={"Retry-After": "8"},
                              json={"error": {"message": "mock secret detail"}})

    client = Groq(api_key="synthetic", max_retries=0, http_client=httpx.Client(transport=httpx.MockTransport(reject)))
    monkeypatch.setattr(generator, "_groq_client", lambda _: client)
    with pytest.raises(generator.GenerationUnavailable, match="busy") as exc:
        generator.groq_completion(config.Settings(groq_api_key="synthetic"), [])
    assert exc.value.retry_after == "8"
    assert "secret detail" not in str(exc.value)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_api_calls_shared_contract_and_keeps_error_envelope(monkeypatch):
    class Provider:
        def create(self, **kwargs):
            return supported_completion("Example Scheme offers ₹2,000. [1]")(None, kwargs["messages"])

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("RETRIEVAL_MODE", "qdrant")
    monkeypatch.setenv("GROQ_API_KEY", "synthetic")
    monkeypatch.setattr(generator, "_groq_client", lambda _: SimpleNamespace(
        chat=SimpleNamespace(completions=Provider())
    ))
    monkeypatch.setattr(retriever, "retrieve", lambda _query, **_kwargs: [chunk()])
    config.get_settings.cache_clear()
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/chat", json={"message": "What is the benefit?"})
            assert response.status_code == 200
            assert set(response.json()) == {"answer", "language", "sources", "status"}
            assert response.json()["sources"][0]["citation_id"] == 1

            def offline(*_, **__):
                raise retriever.RetrievalUnavailable("credential in internal error")

            monkeypatch.setattr(retriever, "retrieve", offline)
            response = await client.post("/api/chat", json={"message": "What is the benefit?"})
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "retrieval_unavailable"
            assert "credential" not in response.text

            def translation_offline(*_, **__):
                raise TranslationUnavailable("private translator detail")

            monkeypatch.setattr(TranslationService, "translate_text", staticmethod(translation_offline))
            response = await client.post("/api/chat", json={"message": "ప్రయోజనం ఏమిటి?", "language": "te"})
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "generation_unavailable"
            assert "private translator detail" not in response.text
    finally:
        config.get_settings.cache_clear()
