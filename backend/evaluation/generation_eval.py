"""Record controlled chat runs and score them in a separate Ragas environment."""

import argparse
import asyncio
import hashlib
import json
import logging
import math
import os
import re
import sqlite3
from importlib.metadata import version
from pathlib import Path
from statistics import mean
from time import sleep

EVAL_DIR = Path(__file__).resolve().parent
CASES_PATH = EVAL_DIR / "generation_cases.json"
REPORT_PATH = EVAL_DIR / "results" / "generation-ablation.json"
CONFIGURATIONS = {"A": ("legacy", "dense"), "B": ("section", "dense"), "C": ("section", "hybrid")}
RAGAS_METRICS = ("faithfulness", "answer_relevancy", "factual_correctness", "context_recall")
SAMPLE_METRICS = ("citation_valid", "abstention_correct", "required_facts_present")
ABSTENTION_OUTCOMES = {
    "out_of_domain": {"out_of_domain", "no_results"},
    "unanswerable": {"insufficient_evidence", "no_results"},
    "needs_clarification": {"needs_clarification"},
}
METRIC_FIELDS = {
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "factual_correctness": ("response", "reference"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def custom_metrics(case, run):
    response = run.response
    rendered_ids = set(map(int, re.findall(r"\[(\d+)\]", response.answer)))
    supplied_ids = {citation.citation_id for citation in response.sources}
    citation_valid = None
    if run.citation_validation is not None:
        citation_valid = run.citation_validation and rendered_ids == supplied_ids and all(
            1 <= item.citation_id <= len(run.context)
            and item.scheme_id == run.context[item.citation_id - 1].scheme_id
            and item.source_url == run.context[item.citation_id - 1].source_url
            for item in response.sources
        )
    answerability = case["answerability"]
    facts = case["required_facts"]
    english = re.sub(r"\[\d+\]", "", run.english_answer)
    return {
        "citation_valid": citation_valid,
        "abstention_correct": (
            run.outcome in ABSTENTION_OUTCOMES[answerability] if answerability in ABSTENTION_OUTCOMES else None
        ),
        "required_facts_present": (
            run.outcome == "answered" and all(re.search(pattern, english, re.IGNORECASE) for pattern in facts)
        ) if facts else None,
    }


def _aggregate(values):
    scored = [value for value in values if isinstance(value, (int, float)) and math.isfinite(value)]
    return {"mean": mean(scored) if scored else None, "n": len(scored)}


def summarize(report):
    summary = {}
    for name, run in report["configurations"].items():
        records = run.get("records", [])
        summary[name] = {
            "coverage": {
                "completed": sum("response" in record for record in records),
                "attempted": len(records),
                "planned": run["planned"],
                "blocked_reason": run.get("blocked_reason"),
            },
            **{metric: _aggregate(record.get("custom", {}).get(metric) for record in records)
               for metric in SAMPLE_METRICS},
            **{metric: _aggregate(record.get("ragas", {}).get(metric, {}).get("score") for record in records)
               for metric in RAGAS_METRICS},
            **{f"average_{name}": _aggregate(record.get("telemetry", {}).get(name) for record in records)
               for name in ("input_tokens", "output_tokens", "estimated_inference_cost", "total_ms")},
        }
    return summary


def _legacy_retriever(settings):
    from app.rag.retriever import RetrievalUnavailable, search_points
    from app.rag.vector_store import NETWORK_ERRORS, IndexUnavailable
    from app.schemas import RetrievedChunk, SchemeFilters

    def retrieve(query, filters, top_k, strategy):
        try:
            points = search_points(settings, query, SchemeFilters.model_validate(filters), top_k, strategy, profile="legacy")
            return [
                RetrievedChunk.model_validate({**point.payload, "chunk_id": str(point.id), "score": point.score})
                for point in points
            ]
        except (IndexUnavailable, sqlite3.Error, OSError, ValueError, RuntimeError, *NETWORK_ERRORS) as exc:
            raise RetrievalUnavailable("The legacy evaluation index is unavailable.") from exc

    return retrieve


def _record(case, settings, strategy, retrieve):
    from app.rag.generator import GenerationUnavailable, run_chat
    from app.rag.retriever import RetrievalUnavailable
    from app.schemas import ChatRequest
    from app.services.translation import TranslationUnavailable

    request = ChatRequest(
        message=case["question"], language=case["language"],
        filters=case.get("filters", {}), history=case.get("history", []),
    )
    record = {"case": case}
    trace = {}
    try:
        run = run_chat(request, settings, strategy=strategy, retrieve=retrieve, diagnostics=trace)
        record.update(
            response=run.response.model_dump(mode="json"), english_answer=run.english_answer,
            outcome=run.outcome, grounding_validation=run.grounding_validation,
            custom=custom_metrics(case, run),
        )
    except (GenerationUnavailable, RetrievalUnavailable, TranslationUnavailable) as exc:
        record["error"] = type(exc).__name__
        if isinstance(exc, GenerationUnavailable):
            record["failure_message"] = str(exc)
    record.update(
        retrieval_query=trace.get("retrieval_query"),
        retrieved_chunks=[chunk.model_dump(mode="json") for chunk in trace.get("retrieved", [])],
        contexts=[chunk.model_dump(mode="json") for chunk in trace.get("context", [])],
        english_answer=record.get("english_answer") or trace.get("english_answer"),
        telemetry=trace.get("metrics", {}),
    )
    return record


def _indexed_corpus(settings):
    from evaluation.retrieval_eval import _corpus

    try:
        return _corpus(settings)
    except (ValueError, sqlite3.Error, OSError):
        return {}


def run_benchmark(args):
    from app.config import get_settings
    from app.rag import prompts, retriever

    data = load_json(args.cases)
    requested = set(args.case or [])
    available = {case["id"] for case in data["cases"]}
    if requested - available:
        raise ValueError("Unknown generation cases: " + ", ".join(sorted(requested - available)))
    cases = [case for case in data["cases"] if not requested or case["id"] in requested][:args.limit]
    if not cases:
        raise ValueError("The generation benchmark requires at least one case.")
    settings = get_settings()
    report = {
        "mode": "live", "dataset_version": data["version"],
        "cases_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(),
        "selected_case_ids": [case["id"] for case in cases],
        "prompt_sha256": hashlib.sha256(prompts.SYSTEM_PROMPT.encode()).hexdigest(),
        "generator_model": settings.groq_model, "temperature": prompts.TEMPERATURE,
        "context_token_budget": settings.max_context_tokens, "output_token_limit": settings.max_output_tokens,
        "top_k": settings.retrieval_top_k, "configurations": {},
    }
    selected = list(dict.fromkeys(args.configuration or ["A", "B", "C"]))
    section_available = settings.retrieval_mode == "qdrant" and retriever.retrieval_status() == "ready"
    section_corpus = _indexed_corpus(settings) if section_available else {}
    legacy = None
    legacy_corpus = {}
    if (settings.retrieval_mode == "qdrant" and "A" in selected and args.legacy_collection
            and args.legacy_catalog and args.legacy_collection != settings.qdrant_collection):
        legacy = settings.model_copy(update={"qdrant_collection": args.legacy_collection,
                                             "catalog_db_path": args.legacy_catalog})
        legacy_corpus = _indexed_corpus(legacy)
    comparison_corpus = section_corpus or legacy_corpus
    if comparison_corpus:
        report["corpus_sha256"] = hashlib.sha256(json.dumps(comparison_corpus, sort_keys=True).encode()).hexdigest()
        report["corpus_scheme_count"] = len(comparison_corpus)
    for configuration in selected:
        profile, strategy = CONFIGURATIONS[configuration]
        summary = {"profile": profile, "strategy": strategy, "planned": len(cases), "records": []}
        report["configurations"][configuration] = summary
        if profile == "legacy" and legacy is None:
            summary["blocked_reason"] = "A requires Qdrant and a distinct legacy collection and catalog."
            continue
        corpus = legacy_corpus if profile == "legacy" else section_corpus
        if not corpus:
            summary["blocked_reason"] = f"A ready Qdrant {profile} collection and bound catalog are required."
            continue
        missing_labels = sorted({key for case in cases for key in case["expected_scheme_ids"] if key not in corpus})
        if missing_labels:
            summary["blocked_reason"] = "The indexed corpus is missing expected schemes: " + ", ".join(missing_labels)
            continue
        if profile == "legacy" and section_corpus and legacy_corpus != section_corpus:
            summary["blocked_reason"] = "Legacy and section collections must index the same corpus."
            continue
        if settings.groq_api_key is None:
            summary["blocked_reason"] = "GROQ_API_KEY is required for generation. Available retrieval traces are recorded."
        retrieve = _legacy_retriever(legacy) if profile == "legacy" else None
        summary["collection"] = legacy.qdrant_collection if profile == "legacy" else settings.qdrant_collection
        for case in cases:
            summary["records"].append(_record(case, settings, strategy, retrieve))
            if args.delay_seconds:
                sleep(args.delay_seconds)
    return report


def local_embeddings(model, cache):
    from fastembed import TextEmbedding
    from ragas.embeddings.base import BaseRagasEmbedding

    embedder = TextEmbedding(model, cache_dir=str(cache), threads=2)

    class LocalEmbeddings(BaseRagasEmbedding):
        def embed_text(self, text, **_):
            return next(embedder.query_embed(text)).tolist()

        async def aembed_text(self, text, **kwargs):
            return await asyncio.to_thread(self.embed_text, text, **kwargs)

    return LocalEmbeddings()


def ragas_scorers():
    os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
    from dotenv import dotenv_values
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import AnswerRelevancy, ContextRecall, Faithfulness, FactualCorrectness

    installed = version("ragas")
    if not installed.startswith("0.4."):
        raise ValueError("Install the supported Ragas 0.4 release.")
    values = {**dotenv_values(EVAL_DIR.parent / ".env"), **os.environ}
    key = values.get("RAGAS_GROQ_API_KEY") or values.get("GROQ_API_KEY")
    if not key:
        raise ValueError("Set GROQ_API_KEY or RAGAS_GROQ_API_KEY for quality scoring.")
    model = values.get("RAGAS_GROQ_MODEL") or values.get("GROQ_MODEL") or "openai/gpt-oss-20b"
    embedding_model = values.get("RAGAS_EMBEDDING_MODEL") or "BAAI/bge-small-en-v1.5"
    cache = values.get("RAGAS_EMBEDDING_CACHE") or EVAL_DIR.parent / "data" / "embeddings"
    embeddings = local_embeddings(embedding_model, cache)
    client = AsyncOpenAI(api_key=key, base_url="https://api.groq.com/openai/v1", timeout=30, max_retries=0)
    llm = llm_factory(model, provider="openai", client=client, temperature=0)
    return client, {"ragas_version": installed, "judge_model": model, "embedding_model": embedding_model}, {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(llm=llm, embeddings=embeddings),
        "factual_correctness": FactualCorrectness(llm=llm),
        "context_recall": ContextRecall(llm=llm),
    }


async def score_report(report, limit=None, delay_seconds=0, resume=False):
    previous = report.get("ragas", {})
    records = []
    for run in report["configurations"].values():
        records.extend(run["records"][:limit])
        if limit is not None:
            for record in run["records"][limit:]:
                if not resume or "ragas" not in record:
                    record["ragas"] = {metric: {"skipped": "Score limit reached."} for metric in RAGAS_METRICS}
    if not any(record["case"]["answerability"] == "answerable" and record["contexts"] for record in records):
        report["ragas"] = {**previous, "blocked_reason": "No answerable case has retrieved context to score."}
        return False
    try:
        client, settings, scorers = ragas_scorers()
    except ValueError as exc:
        report["ragas"] = {**previous, "blocked_reason": str(exc)}
        return False
    except Exception as exc:
        report["ragas"] = {
            **previous, "blocked_reason": f"Evaluator requirements are unavailable ({type(exc).__name__}).",
        }
        return False
    try:
        if resume and previous.get("judge_model") and any(previous.get(key) != value for key, value in settings.items()):
            raise ValueError("Resume with the original Ragas version, judge model and embedding model.")
        report["ragas"] = settings
        for record in records:
            case = record["case"]
            fields = {
                "user_input": record["retrieval_query"], "response": record.get("english_answer"),
                "retrieved_contexts": [f"{chunk['scheme_name']} · {chunk['section']}\n{chunk['text']}"
                                       for chunk in record["contexts"]],
                "reference": case["reference_answer"],
            }
            scores = record.setdefault("ragas", {}) if resume else {}
            record["ragas"] = scores
            for metric, used_fields in METRIC_FIELDS.items():
                if resume and "score" in scores.get(metric, {}):
                    continue
                arguments = {field: fields[field] for field in used_fields}
                if (case["answerability"] != "answerable" or not all(arguments.values())
                        or ("response" in used_fields and record.get("outcome") != "answered")):
                    scores[metric] = {"skipped": "No applicable answer or context."}
                    continue
                try:
                    result = float((await scorers[metric].ascore(**arguments)).value)
                    scores[metric] = {"score": result} if math.isfinite(result) else {"error": "NonfiniteScore"}
                except Exception as exc:
                    scores[metric] = {"error": type(exc).__name__}
                if delay_seconds:
                    await asyncio.sleep(delay_seconds)
    finally:
        await client.close()
    return any("score" in item for record in records for item in record["ragas"].values())


def combine_cases(generation, knowledge):
    by_id = {case["id"]: case for case in knowledge}
    used = {case["knowledge_id"] for case in generation if "knowledge_id" in case}
    if used - by_id.keys():
        raise ValueError("A generation case links to a missing knowledge case.")
    return [
        {"generation": case, "retrieval": by_id.get(case.get("knowledge_id"))}
        for case in generation
    ] + [{"generation": None, "retrieval": case} for case in knowledge if case["id"] not in used]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--cases", type=Path, default=CASES_PATH)
    run.add_argument("--output", type=Path, default=REPORT_PATH)
    run.add_argument("--configuration", choices=CONFIGURATIONS, action="append")
    run.add_argument("--legacy-collection")
    run.add_argument("--legacy-catalog", type=Path)
    run.add_argument("--case", action="append", help="Select a case ID. Repeat to select a shared subset.")
    run.add_argument("--limit", type=int, help="Use the first N cases in every configuration.")
    run.add_argument("--delay-seconds", type=float, default=0, help="Pause after each case to respect provider quotas.")
    score = commands.add_parser("score")
    score.add_argument("report", type=Path)
    score.add_argument("--output", type=Path, default=EVAL_DIR / "results" / "generation-scored.json")
    score.add_argument("--limit", type=int, help="Score the first N records per configuration.")
    score.add_argument("--delay-seconds", type=float, default=0, help="Pause after each metric to respect provider quotas.")
    score.add_argument("--resume", action="store_true", help="Keep existing scores from the same evaluator and retry missing values.")
    combine = commands.add_parser("combine")
    combine.add_argument("--cases", type=Path, default=CASES_PATH)
    combine.add_argument("--knowledge", type=Path, default=EVAL_DIR / "knowledge_cases.json")
    combine.add_argument("--output", type=Path, default=EVAL_DIR / "results" / "combined-cases.json")
    args = parser.parse_args()
    if args.command == "combine":
        combined = combine_cases(load_json(args.cases)["cases"], load_json(args.knowledge))
        save_json(args.output, combined)
        print(f"Wrote {len(combined)} linked or standalone cases to {args.output}")
        return 0
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive.")
    if not math.isfinite(args.delay_seconds) or args.delay_seconds < 0:
        parser.error("--delay-seconds must be finite and nonnegative.")
    if args.command == "run":
        from app.config import get_settings

        logging.basicConfig(level=get_settings().log_level)
        try:
            report = run_benchmark(args)
        except ValueError as exc:
            parser.error(str(exc))
        success = all(run["records"] and all("response" in record for record in run["records"])
                      for run in report["configurations"].values())
    else:
        report = load_json(args.report)
        try:
            success = asyncio.run(score_report(report, args.limit, args.delay_seconds, args.resume))
        except ValueError as exc:
            parser.error(str(exc))
    report["summary"] = summarize(report)
    save_json(args.output, report)
    print(json.dumps({"summary": report["summary"], "ragas": report.get("ragas")}, indent=2))
    print(f"Report: {args.output}")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
