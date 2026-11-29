"""Controlled retrieval ablation using the same corpus and embedding model."""

import argparse
import hashlib
import json
import math
from collections.abc import Hashable, Sequence
from pathlib import Path
from statistics import mean
from time import perf_counter

from app.config import BACKEND_DIR, Settings, get_settings
from app.rag.retriever import search_points
from app.rag.vector_store import Profile, VectorStore
from app.schemas import SchemeFilters
from app.services import storage

EVAL_DIR = BACKEND_DIR / "evaluation"


def metrics(ranking: Sequence[Hashable], relevant: set[Hashable], k: int) -> dict[str, float] | None:
    """Score the first k unique relevance units. Empty qrels are unscored."""
    if k < 1:
        raise ValueError("k must be positive.")
    if not relevant:
        return None
    hits = [rank for rank, unit in enumerate(list(dict.fromkeys(ranking))[:k], start=1) if unit in relevant]
    return {
        "hit_rate": float(bool(hits)),
        "precision": len(hits) / k,
        "recall": len(hits) / len(relevant),
        "mrr": 1 / hits[0] if hits else 0.0,
    }


def _corpus(settings: Settings) -> dict[str, str]:
    with storage.open_catalog(settings.catalog_db_path) as db:
        if storage.pending_ids(db):
            raise ValueError("Finish pending updates before running an evaluation.")
        rows = db.execute("SELECT scheme_id, indexed_hash FROM catalog WHERE status IS NULL OR status != 'archived'")
        return {row[0]: row[1] for row in rows if row[1]}


def _score(settings: Settings, profile: Profile, strategy: str, cases: list[dict], k: int) -> dict:
    # Prime the model and first Qdrant request before timing.
    case = cases[0]
    search_points(settings, case["query"], SchemeFilters.model_validate(case.get("filters", {})), k, strategy, profile=profile)
    by_unit = {"scheme": [], "section": []}
    elapsed = []
    for case in cases:
        filters = SchemeFilters.model_validate(case.get("filters", {}))
        started = perf_counter()
        points = search_points(settings, case["query"], filters, k, strategy, profile=profile)
        elapsed.append((perf_counter() - started) * 1000)

        payloads = [point.payload for point in points]
        schemes = [payload["scheme_id"] for payload in payloads]
        sections = [
            (payload["scheme_id"], section)
            for payload in payloads
            for section in payload.get("sections", [])
        ]
        expected = {(label["scheme_id"], label["section"]) for label in case["labels"]}
        for unit, ranking, relevant in (
            ("scheme", schemes, {scheme for scheme, _ in expected}),
            ("section", sections, expected),
        ):
            value = metrics(ranking, relevant, k)
            if value is not None:
                by_unit[unit].append(value)

    aggregate = {
        unit: {
            key: mean(result[key] for result in scores) for key in scores[0]
        } if scores else None
        for unit, scores in by_unit.items()
    }
    return {
        "profile": profile,
        "strategy": strategy,
        "indexed_schemes": len(_corpus(settings)),
        **VectorStore(settings, profile).statistics(),
        "metrics": aggregate,
        "queries": len(elapsed),
        "scored_queries": len(by_unit["scheme"]),
        "mean_latency_ms": mean(elapsed),
        "p95_latency_ms": sorted(elapsed)[math.ceil(0.95 * len(elapsed)) - 1] if len(elapsed) >= 20 else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-collection", required=True)
    parser.add_argument("--legacy-catalog", required=True, type=Path)
    parser.add_argument("--cases", type=Path, default=EVAL_DIR / "knowledge_cases.json")
    parser.add_argument("--output", type=Path, default=EVAL_DIR / "results" / "knowledge-ablation.json")
    parser.add_argument("--top-k", type=int)
    args = parser.parse_args()
    settings = get_settings()
    legacy = settings.model_copy(update={
        "qdrant_collection": args.legacy_collection, "catalog_db_path": args.legacy_catalog,
    })
    if legacy.qdrant_collection == settings.qdrant_collection:
        parser.error("Use distinct collections for legacy and section chunking.")
    k = settings.retrieval_top_k if args.top_k is None else args.top_k
    if k < 1:
        parser.error("--top-k must be positive.")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if not cases:
        parser.error("The evaluation dataset is empty.")
    corpus = _corpus(settings)
    if not corpus or corpus != _corpus(legacy):
        parser.error("The indexed catalogs must contain the same nonempty normalized corpus.")
    if any(label["scheme_id"] not in corpus for case in cases for label in case["labels"]):
        parser.error("An evaluation label refers to a scheme missing from the corpus.")

    report = {
        "corpus_sha256": hashlib.sha256(json.dumps(corpus, sort_keys=True).encode()).hexdigest(),
        "cases_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(),
        "dense_model": settings.dense_embedding_model,
        "sparse_model": settings.sparse_embedding_model,
        "k": k,
        "candidate_k": max(settings.retrieval_candidate_k, k),
        "runs": {
            "A": _score(legacy, "legacy", "dense", cases, k),
            "B": _score(settings, "section", "dense", cases, k),
            "C": _score(settings, "section", "hybrid", cases, k),
        },
    }
    output = json.dumps(report, indent=2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
