from types import SimpleNamespace

from app.schemas import ChatResponse, Citation, RetrievedChunk
from evaluation.generation_eval import CASES_PATH, EVAL_DIR, combine_cases, custom_metrics, load_json, summarize


def test_generation_cases_are_separate_and_can_join_knowledge_cases():
    generation = load_json(CASES_PATH)["cases"]
    knowledge = load_json(EVAL_DIR / "knowledge_cases.json")
    combined = combine_cases(generation, knowledge)
    assert len(generation) == len({case["id"] for case in generation}) == 15
    assert {case["language"] for case in generation} == {"en", "hi", "te"}
    assert {entry["generation"]["id"] for entry in combined if entry["generation"]} == {
        case["id"] for case in generation
    }
    assert {entry["retrieval"]["id"] for entry in combined if entry["retrieval"]} == {
        case["id"] for case in knowledge
    }


def test_custom_metrics_do_not_treat_citations_as_fact_values():
    source = Citation(citation_id=1, scheme_id="fixture", scheme_name="Example Scheme", section="benefits")
    context = [RetrievedChunk(chunk_id="one", scheme_id="fixture", scheme_name="Example Scheme",
                              section="benefits", text="A synthetic passage.", score=0)]
    run = SimpleNamespace(
        response=ChatResponse(answer="Benefit information. [1]", language="en", sources=[source], status="success"),
        outcome="answered", english_answer="Benefit information. [1]", citation_validation=True, context=context,
    )
    checks = custom_metrics({"answerability": "answerable", "required_facts": [r"\b1\b"]}, run)
    assert checks == {"citation_valid": True, "abstention_correct": None, "required_facts_present": False}
    run.citation_validation = False
    run.outcome = "insufficient_evidence"
    assert custom_metrics({"answerability": "unanswerable", "required_facts": []}, run) == {
        "citation_valid": False, "abstention_correct": True, "required_facts_present": None,
    }


def test_summary_preserves_unavailable_scores_and_denominators():
    report = {"configurations": {"C": {"planned": 3, "records": [
        {"response": {}, "custom": {"citation_valid": False}, "telemetry": {"input_tokens": 12}},
        {"error": "RetrievalUnavailable", "ragas": {"faithfulness": {"error": "RateLimitError"}}},
    ]}}}
    result = summarize(report)["C"]
    assert result["coverage"]["completed"] == 1
    assert result["coverage"]["attempted"] == 2
    assert result["citation_valid"] == {"mean": 0, "n": 1}
    assert result["faithfulness"] == {"mean": None, "n": 0}
    assert result["average_input_tokens"] == {"mean": 12, "n": 1}
