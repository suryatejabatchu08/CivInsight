"""Replay synthetic conversations against the text-query path and score the report."""

import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from time import perf_counter
from uuid import uuid4


DEFAULT_DATASET = Path(__file__).with_name("chat.v1.json")
DEFAULT_REPORT = Path("evals/results/chat-v1.json")
SCHEME_LABEL = re.compile(r"^[ \t]*Scheme Name:[ \t]*([^\r\n]+)", re.MULTILINE)


def normalize(value):
    return re.sub(r"[\W_]+", " ", value.casefold()).strip()


def scheme_names_by_passage():
    from setup_db import fetch_government_schemes, prepare_documents, scheme_text_splitter

    schemes = fetch_government_schemes()
    documents = prepare_documents(schemes)
    splitter = scheme_text_splitter()
    names = defaultdict(set)
    for scheme, text in zip(schemes, documents, strict=True):
        for passage in splitter.split_text(text):
            names[passage].add(scheme["scheme_name"])
    return {text: next(iter(values)) for text, values in names.items() if len(values) == 1}


def capture_passages(documents, schemes, names_by_passage):
    aliases = {
        normalize(name): scheme_id
        for scheme_id, scheme in schemes.items()
        for name in (scheme["name"], *scheme.get("aliases", []))
    }
    passages = []
    for doc in documents:
        metadata = doc.metadata
        scheme_id = metadata.get("scheme_id") or metadata.get("scheme_slug") or metadata.get("slug")
        name = metadata.get("scheme_name") or names_by_passage.get(doc.page_content)
        if not name:
            match = SCHEME_LABEL.search(doc.page_content)
            name = match[1].strip() if match else None
        reference = scheme_id if scheme_id in schemes else aliases.get(normalize(name or ""))
        passages.append({
            "page_content": doc.page_content,
            "metadata": metadata,
            "scheme_name": name,
            "matched_reference": reference,
        })
    return passages


def record_retrieval(result, documents, schemes, names_by_passage):
    passages = capture_passages(documents, schemes, names_by_passage)
    retrieved = {passage["matched_reference"] for passage in passages[:5]}
    expected = set(result["expected"]["expected_schemes"])
    hits = sorted(expected & retrieved)
    result.update({
        "passages": passages,
        "recall_at_5": len(hits) / len(expected) if expected else None,
        "matched_expected_schemes": hits,
    })


def replay(dataset, run_query, names_by_passage):
    cases = []
    run_id = uuid4().hex
    for case in dataset["cases"]:
        session_id = f"eval-{run_id}-{case['id']}"
        results = []
        cases.append({**case, "session_id": session_id, "turns": results})
        previous_failed = False
        for turn in case["turns"]:
            result = {"expected": turn}
            results.append(result)
            if previous_failed:
                result["error"] = {"type": "PriorTurnFailed"}
                continue

            retrievals = []
            started = perf_counter()

            def capture_retrieval(documents):
                retrievals.append((documents, round((perf_counter() - started) * 1000, 2)))

            try:
                run = run_query(
                    question=turn["question"],
                    state=case["state"],
                    language=case["language"],
                    session_id=session_id,
                    on_retrieval=capture_retrieval,
                )
            except Exception as exc:
                cause = exc.__cause__ or exc.__context__ or exc
                result["error"] = {"type": type(cause).__name__}
                status = getattr(cause, "status_code", None)
                if isinstance(status, int):
                    result["error"]["status_code"] = status
                if retrievals:
                    documents, result["time_to_retrieval_ms"] = retrievals[-1]
                    record_retrieval(result, documents, dataset["schemes"], names_by_passage)
                previous_failed = True
                continue
            latency_ms = round((perf_counter() - started) * 1000, 2)
            if retrievals:
                result["time_to_retrieval_ms"] = retrievals[-1][1]
            record_retrieval(result, run.passages, dataset["schemes"], names_by_passage)
            result.update({
                "english_question": run.english_question,
                "english_answer": run.english_answer,
                "localized_answer": run.response.answer,
                "latency_ms": latency_ms,
                "review": {"eligibility_correct": None, "behavior_correct": None, "notes": ""},
            })
    return cases


def review_rate(turns, field):
    values = [turn.get("review", {}).get(field) for turn in turns]
    if any(value is not None and type(value) is not bool for value in values):
        raise ValueError(f"{field} must be true, false, or null")
    reviewed = [value for value in values if value is not None]
    return {
        "rate": sum(reviewed) / len(reviewed) if reviewed else None,
        "correct": sum(reviewed),
        "reviewed": len(reviewed),
        "applicable": len(turns),
    }


def latency_percentiles(values):
    latencies = sorted(values)
    return {
        label: latencies[math.ceil(len(latencies) * fraction) - 1] if latencies else None
        for label, fraction in (("p50", 0.50), ("p95", 0.95))
    }


def summarize(cases):
    turns = [turn for case in cases for turn in case["turns"]]
    completed = [turn for turn in turns if "error" not in turn]
    recalls = [turn["recall_at_5"] for turn in turns if turn.get("recall_at_5") is not None]
    passages = [passage for turn in turns for passage in turn.get("passages", [])[:5]]
    return {
        "completed_turns": len(completed),
        "expected_turns": len(turns),
        "recall_at_5": {
            "mean": sum(recalls) / len(recalls) if recalls else None,
            "scored_turns": len(recalls),
            "unattributed_passages": sum(
                not (p["scheme_name"] or p["matched_reference"]) for p in passages
            ),
            "passages_without_dataset_reference": sum(
                not p["matched_reference"] for p in passages
            ),
            "retrieved_passages": len(passages),
        },
        "eligibility_correctness": review_rate(
            [turn for turn in turns if turn["expected"]["eligibility"] is not None],
            "eligibility_correct",
        ),
        "abstention_behavior": {
            status: review_rate(
                [turn for turn in turns if turn["expected"]["expected_status"] == status],
                "behavior_correct",
            )
            for status in ("answered", "needs_clarification", "insufficient_evidence")
        },
        "latency_ms": latency_percentiles(turn["latency_ms"] for turn in completed),
        "time_to_retrieval_ms": latency_percentiles(
            turn["time_to_retrieval_ms"] for turn in turns if "time_to_retrieval_ms" in turn
        ),
    }


def live_report(dataset_path, env_file, load_replay):
    data = dataset_path.read_bytes()
    dataset = json.loads(data)
    report = {
        "mode": "live",
        "verification": "unverified",
        "dataset_version": dataset["version"],
        "dataset_sha256": hashlib.sha256(data).hexdigest(),
        "schemes": dataset["schemes"],
        "cases": [],
    }
    try:
        run_query, names_by_passage, settings = load_replay(env_file)
    except (Exception, SystemExit) as exc:
        report["blocked_reason"] = str(exc) if isinstance(exc, EvalUnavailable) else type(exc).__name__
        return report

    report["settings"] = settings
    report["cases"] = replay(dataset, run_query, names_by_passage)
    report["metrics"] = summarize(report["cases"])
    if report["metrics"]["completed_turns"] == report["metrics"]["expected_turns"]:
        report["verification"] = "live_complete"
    else:
        report["blocked_reason"] = "One or more live turns failed"
    return report


class EvalUnavailable(RuntimeError):
    pass


def load_live(env_file):
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=env_file)
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key == "your_groq_api_key_here":
        raise EvalUnavailable("GROQ_API_KEY is not configured")

    index = Path("chroma_db/chroma.sqlite3")
    if not index.is_file():
        raise EvalUnavailable("The local scheme index is missing. Run python setup_db.py.")

    from app import QueryRequest, rag_system, run_text_query
    from langchain_core.callbacks import BaseCallbackHandler

    if not rag_system.vectorstore.get(limit=1, include=[])["ids"]:
        raise EvalUnavailable("The local scheme index is empty. Run python setup_db.py.")

    def run_query(on_retrieval, **kwargs):
        class RetrievalCapture(BaseCallbackHandler):
            def on_retriever_end(self, documents, **_):
                on_retrieval(documents)

        return run_text_query(QueryRequest(**kwargs), callbacks=[RetrievalCapture()])

    settings = {
        "model": rag_system.llm.model_name,
        "embedding_model": rag_system.embeddings.model_name,
        "corpus_sha256": hashlib.sha256(Path("updated_data.csv").read_bytes()).hexdigest(),
    }
    return run_query, scheme_names_by_passage(), settings


def save_report(path, report):
    """Replace the report only after its updated contents have been written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    output = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
    )
    temporary_path = Path(output.name)
    try:
        with output:
            output.write(payload)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    run.add_argument("--env-file", type=Path, default=Path(".env"))
    run.add_argument("--output", type=Path, default=DEFAULT_REPORT)
    score = commands.add_parser("summarize")
    score.add_argument("report", type=Path)
    args = parser.parse_args()

    if args.command == "run":
        report = live_report(args.dataset, args.env_file, load_live)
        save_report(args.output, report)
        print(f"{report['verification']}: {args.output}")
    else:
        report = json.loads(args.report.read_text(encoding="utf-8-sig"))
        if report["cases"]:
            report["metrics"] = summarize(report["cases"])
            save_report(args.report, report)

    if "blocked_reason" in report:
        print(report["blocked_reason"])
    if "metrics" in report:
        print(json.dumps(report["metrics"], indent=2))
    return 0 if report["verification"] == "live_complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
