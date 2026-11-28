import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from evals.chat import DEFAULT_DATASET, EvalUnavailable, live_report, replay, summarize


class ChatEvalFixtureTests(unittest.TestCase):
    def setUp(self):
        self.dataset = json.loads(DEFAULT_DATASET.read_text(encoding="utf-8"))

    def test_dataset_has_identifiable_evidence_and_review_notes(self):
        self.assertEqual({case["language"] for case in self.dataset["cases"]}, {"en", "te", "hi"})
        case_ids = [case["id"] for case in self.dataset["cases"]]
        self.assertEqual(len(case_ids), len(set(case_ids)))
        for case in self.dataset["cases"]:
            if case["language"] != "en":
                self.assertTrue(case["human_review"])
            for turn in case["turns"]:
                self.assertTrue(turn["required_facts"])
                for scheme_id in turn["expected_schemes"]:
                    self.assertTrue(self.dataset["schemes"][scheme_id]["official_evidence"])

    def test_replay_collects_full_passages_and_reuses_only_the_case_session(self):
        long_passage = "Synthetic continuation evidence. " * 15
        docs = [
            SimpleNamespace(page_content=long_passage, metadata={}),
            SimpleNamespace(page_content="Scheme Name: PM-KISAN\nSynthetic passage.", metadata={}),
            SimpleNamespace(page_content="Synthetic mention of Namo Shetkari.", metadata={}),
            SimpleNamespace(page_content="Scheme Name: Synthetic Other Scheme", metadata={}),
            SimpleNamespace(page_content="Filler B", metadata={}),
            SimpleNamespace(page_content="Filler C", metadata={
                "slug": "namo-shetkari-mahasanman-nidhi-yojana",
            }),
        ]
        query = Mock(return_value=SimpleNamespace(
            english_question="Synthetic translated question",
            english_answer="Synthetic English answer",
            response=SimpleNamespace(answer="కల్పిత సమాధానం"),
            passages=docs,
        ))
        results = replay(self.dataset, query, {long_passage: "Pradhan Mantri Kisan Samman Nidhi"})
        english, _, telugu, *_ = results
        first, second = telugu["turns"]
        self.assertEqual(first["passages"][0]["page_content"], long_passage)
        self.assertEqual(first["passages"][0]["scheme_name"], "Pradhan Mantri Kisan Samman Nidhi")
        self.assertEqual(first["passages"][5]["metadata"], docs[5].metadata)
        self.assertEqual(first["recall_at_5"], 0.5)
        self.assertEqual(second["recall_at_5"], 0.0)
        self.assertEqual(first["passages"][3]["scheme_name"], "Synthetic Other Scheme")
        self.assertIsNone(first["passages"][3]["matched_reference"])
        retrieval = summarize([telugu])["recall_at_5"]
        self.assertEqual(retrieval["unattributed_passages"], 4)
        self.assertEqual(retrieval["passages_without_dataset_reference"], 6)
        self.assertEqual(first["english_answer"], "Synthetic English answer")
        self.assertEqual(first["localized_answer"], "కల్పిత సమాధానం")
        self.assertEqual(query.call_args_list[2].kwargs["session_id"], telugu["session_id"])
        self.assertEqual(query.call_args_list[3].kwargs["session_id"], telugu["session_id"])
        self.assertNotEqual(english["session_id"], telugu["session_id"])
        self.assertEqual(query.call_args_list[2].kwargs["state"], "Maharashtra")

    def test_reviews_are_required_for_eligibility_and_abstention(self):
        query = Mock(return_value=SimpleNamespace(
            english_question="Question",
            english_answer="Answer",
            response=SimpleNamespace(answer="Answer"),
            passages=[],
        ))
        results = replay(self.dataset, query, {})
        before_review = summarize(results)
        self.assertIsNone(before_review["eligibility_correctness"]["rate"])
        self.assertEqual(before_review["abstention_behavior"]["insufficient_evidence"]["reviewed"], 0)
        self.assertIsNotNone(before_review["latency_ms"]["p95"])

        payment = results[1]["turns"][0]
        near_miss = results[-1]["turns"][0]
        payment["review"]["behavior_correct"] = False
        near_miss["review"]["eligibility_correct"] = True
        reviewed = summarize(results)
        self.assertEqual(reviewed["eligibility_correctness"], {
            "rate": 1.0, "correct": 1, "reviewed": 1, "applicable": 2,
        })
        self.assertEqual(reviewed["abstention_behavior"]["insufficient_evidence"]["rate"], 0.0)

    def test_missing_configuration_yields_unverified_report(self):
        loader = Mock(side_effect=EvalUnavailable("GROQ_API_KEY is not configured"))
        report = live_report(DEFAULT_DATASET, Path(".env"), loader)
        self.assertEqual(report["verification"], "unverified")
        self.assertEqual(report["blocked_reason"], "GROQ_API_KEY is not configured")
        self.assertEqual(report["cases"], [])
        self.assertNotIn("metrics", report)

    def test_summarize_saves_reviewed_metrics_and_preserves_review_fields(self):
        query = Mock(return_value=SimpleNamespace(
            english_question="Question",
            english_answer="Answer",
            response=SimpleNamespace(answer="Answer"),
            passages=[],
        ))
        cases = replay(self.dataset, query, {})
        report = {"verification": "live_complete", "cases": cases, "metrics": summarize(cases)}
        review = cases[-1]["turns"][0]["review"]
        review.update(eligibility_correct=True, behavior_correct=False, notes="Synthetic review")

        with TemporaryDirectory() as directory:
            path = Path(directory) / "reviewed report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            command = subprocess.run(
                [sys.executable, "-m", "evals.chat", "summarize", str(path)],
                capture_output=True,
                text=True,
                check=True,
            )
            saved_report = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(saved_report["cases"][-1]["turns"][0]["review"], review)
        self.assertEqual(saved_report["metrics"]["eligibility_correctness"]["rate"], 1.0)
        self.assertEqual(saved_report["metrics"], json.loads(command.stdout))

    def test_failed_turn_skips_its_follow_up_and_keeps_errors_sanitized(self):
        def fail_after_retrieval(on_retrieval, **_):
            on_retrieval([SimpleNamespace(page_content="Scheme Name: PM-KISAN", metadata={})])
            raise RuntimeError("Synthetic sensitive error text")

        query = Mock(side_effect=fail_after_retrieval)
        results = replay(self.dataset, query, {})
        self.assertEqual(query.call_count, len(self.dataset["cases"]))
        self.assertEqual(results[2]["turns"][0]["error"], {"type": "RuntimeError"})
        self.assertEqual(results[2]["turns"][1]["error"], {"type": "PriorTurnFailed"})
        self.assertEqual(results[2]["turns"][0]["recall_at_5"], 0.5)
        metrics = summarize(results)
        self.assertEqual(metrics["completed_turns"], 0)
        self.assertIsNone(metrics["latency_ms"]["p95"])
        self.assertIsNotNone(metrics["time_to_retrieval_ms"]["p95"])
