import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from relay import live, retest
from relay.benchmark import SCORING_POLICY
from relay.models import Model
from relay.published_benchmark import benchmark_run
from relay.review import create_session, grade_numeric, record, validate


class RetestTests(unittest.TestCase):
    def test_new_candidate_uses_locked_labels_and_resumes(self):
        run = benchmark_run()
        latest = validate(run)
        session = create_session(run, 1)
        with self.assertRaisesRegex(ValueError, "Lock"):
            retest.reviewed_cases(run, session)
        qids = list(session["aliases"])
        for index, qid in enumerate(qids):
            label = dict(value="33.3", unit="%", tolerance="0.05")
            grades = grade_numeric(latest, qid, session["aliases"][qid].values(), **label)
            policy = SCORING_POLICY if index < 2 else "previous"
            record(session, qid, grades, "Reviewer", "33.3 %", "Source calculation",
                   dict(label, scoring_policy=policy))
        session["locked"] = {"total": len(run["questions"])}
        candidate = Model("new-model-snapshot", .4, .1, 1.6)
        calls = []
        def collect(client, tier, row, model, *, effort):
            self.assertIsNone(effort)
            self.assertEqual(set(row), {"id", "question", "report_id", "excerpt", "steps"})
            calls.append(row["id"])
            if len(calls) == 2:
                raise RuntimeError("paused")
            return dict(question_id=row["id"], tier=tier, model_id=model.id, response='{"value":33.333,"unit":"%"}',
                        input_tokens=10, output_tokens=10, elapsed_ms=50, cost_usd=.01), False

        with tempfile.TemporaryDirectory() as temp, patch.object(live, "RUNS", Path(temp)), patch.object(live, "metered_call", collect):
            with self.assertRaisesRegex(RuntimeError, "paused"):
                retest.evaluate(None, run, session, candidate, None)
            result = retest.evaluate(None, run, session, candidate, None)
            self.assertEqual(len(calls), 3)
            self.assertEqual(set(result["attempts"]), set(qids[:2]))
            self.assertEqual(retest.evaluate(None, run, session, candidate, None), result)
            self.assertEqual(len(calls), 3)
            summaries, details = retest.paired_results(run, result)
            self.assertEqual([s["Questions"] for s in summaries], [2]*4)
            self.assertEqual(summaries[-1]["Correct"], 2)
            self.assertEqual(summaries[-1]["Cost / correct ($)"], .01)
            self.assertEqual(len(details), 8)
            self.assertNotIn("reasoning", result["plan"]["request"])
            run["questions"][0]["excerpt"] += " Amended."
            with self.assertRaises(ValueError):
                retest.comparison_plan(run, session, candidate, None)

    def test_recorded_key_only_matches_the_exact_benchmark(self):
        run = benchmark_run()
        self.assertEqual(len(retest.reviewed_cases(run)), 50)
        run["questions"][0]["question"] += " Revised."
        with self.assertRaises(ValueError):
            retest.reviewed_cases(run)


    def test_unsupported_review_scores_only_valid_abstentions(self):
        from relay.benchmark import Attempt
        from relay.review import grade_label
        null = '{"value":null,"unit":null}'
        latest = {
            ("q", "Luna"): Attempt("q", "Luna", "model", null, 1, 1, 1, .001),
            ("q", "Sol"): Attempt("q", "Sol", "model", null, 1, 1, 1, .001, stop_reason="max_tokens"),
            ("q", "Astra"): Attempt("q", "Astra", "model", '{"value":0,"unit":"count"}', 1, 1, 1, .001),
        }
        self.assertEqual(grade_label(latest, "q", ("Luna", "Sol", "Astra"), {"unanswerable": True}),
                         {"Luna": "Correct", "Sol": "Wrong", "Astra": "Wrong"})
