import json
import logging
import math
import os
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import Lock
from time import perf_counter
from uuid import uuid4

from ..config import DATA_DIR, Settings

logger = logging.getLogger(__name__)
_jsonl_lock = Lock()


@dataclass
class ProviderUsage:
    model: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None

    @classmethod
    def from_completion(cls, completion, default_model):
        usage = getattr(completion, "usage", None)
        return cls(
            getattr(completion, "model", None) or default_model,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
            getattr(usage, "total_tokens", None),
        )


def estimated_cost(input_tokens, output_tokens, settings: Settings) -> float | None:
    input_price = settings.llm_input_price_per_million
    output_price = settings.llm_output_price_per_million
    if None in (input_tokens, output_tokens, input_price, output_price) or not all(
        math.isfinite(price) for price in (input_price, output_price)
    ):
        return None
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def _terminal_summary(metrics: dict) -> str:
    def duration(stage: str) -> str:
        milliseconds = metrics[f"{stage}_ms"]
        return f"{milliseconds / 1000:,.2f} s" if milliseconds >= 1000 else f"{milliseconds:,.2f} ms"

    def tokens(field: str) -> str:
        value = metrics[field]
        return f"{value:,}" if value is not None else "unavailable"

    outcome = metrics["outcome"] or "unavailable"
    cost = metrics["estimated_inference_cost"]
    cost_label = f"{cost:.6g}" if cost is not None else "unavailable"
    return "\n".join((
        f"Chat request  {metrics['request_id']}",
        f"  Result      {metrics['status']} / {outcome}",
        f"  Model       {metrics['model']}  |  Language {metrics['language']}",
        f"  Retrieval   {metrics['retrieval_strategy']}  |  "
        f"{metrics['retrieved_chunks']} retrieved  |  {metrics['context_chunks']} in context",
        f"  Latency     {duration('total')} total  |  {duration('retrieval')} retrieval  |  "
        f"{duration('generation')} generation  |  {duration('translation')} translation",
        f"  Tokens      {tokens('total_tokens')} total  |  {tokens('input_tokens')} input  |  "
        f"{tokens('output_tokens')} output",
        f"  Provider    {len(metrics['provider_calls'])} calls  |  "
        f"{tokens('estimated_prompt_tokens')} estimated prompt tokens  |  Estimated cost {cost_label}",
    ))


@dataclass
class RequestMetrics:
    language: str
    retrieval_strategy: str
    model: str
    request_id: str = field(default_factory=lambda: uuid4().hex)
    timings_ms: dict[str, float] = field(default_factory=lambda: dict.fromkeys(
        ("retrieval", "translation", "generation"), 0.0
    ))
    calls: list[ProviderUsage] = field(default_factory=list)
    retrieved_chunks: int = 0
    context_chunks: int = 0
    estimated_prompt_tokens: int | None = None
    status: str = "failed"
    outcome: str | None = None
    started: float = field(default_factory=perf_counter, repr=False)

    @contextmanager
    def phase(self, name: str):
        started = perf_counter()
        try:
            yield
        finally:
            self.timings_ms[name] += (perf_counter() - started) * 1000

    def finish(self, settings: Settings) -> dict:
        def aggregate(name):
            values = [getattr(call, name) for call in self.calls]
            return sum(values) if values and all(value is not None for value in values) else None

        input_tokens = aggregate("input_tokens")
        output_tokens = aggregate("output_tokens")
        result = {
            "request_id": self.request_id,
            "language": self.language,
            "retrieval_strategy": self.retrieval_strategy,
            "status": self.status,
            "outcome": self.outcome,
            "model": self.model,
            "retrieved_chunks": self.retrieved_chunks,
            "context_chunks": self.context_chunks,
            "estimated_prompt_tokens": self.estimated_prompt_tokens,
            **{f"{name}_ms": round(value, 2) for name, value in self.timings_ms.items()},
            "total_ms": round((perf_counter() - self.started) * 1000, 2),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": aggregate("total_tokens"),
            "estimated_inference_cost": estimated_cost(input_tokens, output_tokens, settings),
            "provider_calls": [asdict(call) for call in self.calls],
        }
        logger.info("%s", _terminal_summary(result))
        if settings.enable_jsonl_logging:
            path = Path(os.getenv("CHAT_JSONL_PATH") or DATA_DIR / "chat-usage.jsonl")
            try:
                with _jsonl_lock:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("a", encoding="utf-8") as log:
                        log.write(json.dumps(result) + "\n")
            except OSError:
                logger.warning("Unable to write local chat metrics")
        return result
