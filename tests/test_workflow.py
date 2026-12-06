import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from relay import live
from relay.models import MODELS, tiers_for
from relay.review import (check_session, create_session, estimate, grade_numeric,
                          persist_review, record, validate)


class Responses:
    def __init__(self):
        self.calls = []
        self.fail_at = None

    def create(self, **body):
        self.calls.append(body)
        if len(self.calls) == self.fail_at:
            raise TimeoutError()
        return SimpleNamespace(model=body["model"], status="completed", output_text='{"value":5,"unit":"%"}',
                               usage=SimpleNamespace(input_tokens=100, output_tokens=40,
                                     input_tokens_details=SimpleNamespace(cached_tokens=30, cache_write_tokens=10)))


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.enterContext(patch.object(live, "RUNS", self.path))
        self.rows = live.bundled("development")[:5]
        self.client = SimpleNamespace(responses=Responses())
        self.output = self.path / "comparison.json"

    def test_public_dataset(self):
        dev, test = (live.public_questions(live.bundled(s)) for s in ("development", "holdout"))
        self.assertEqual((len(dev),len(test)), (50,300))
        self.assertFalse({q["report_id"] for q in dev} & {q["report_id"] for q in test})
        key = json.loads((live.ROOT / "data/finqa/published-key.json").read_bytes())
        self.assertEqual(set(key), {q["id"] for q in dev+test})
        for rows in (dev, test):
            self.assertEqual(sum(q["steps"] == "One step" for q in rows), len(rows)//2)
        with self.assertRaises(ValueError):
            live.public_questions([dict(dev[0], value=9)])

    def test_resume_and_uncertain_cost(self):
        self.client.responses.fail_at = 2
        with self.assertRaisesRegex(RuntimeError, "Terra|terra"):
            live.run_comparison(self.client, self.rows, "pilot", self.output)
        self.assertEqual(len(json.loads(self.output.read_bytes())["attempts"]), 1)
        run = live.run_comparison(self.client, self.rows, "pilot", self.output)
        self.assertEqual(len(self.client.responses.calls), 16)
        self.assertEqual(len(validate(run)), 15)
        self.assertIsNone(run["attempts"][1]["cost_usd"])
        self.assertEqual(tiers_for(run["attempts"]), tuple(MODELS))
        self.assertEqual({b["model"] for b in self.client.responses.calls}, {m.id for m in MODELS.values()})
        for b in self.client.responses.calls:
            self.assertFalse(b["store"])
            self.assertEqual(b["reasoning"], {"effort":"low"})
            self.assertEqual(set(json.loads(b["input"])), {"excerpt","question"})
        live.run_comparison(self.client, self.rows, "pilot", self.path / "again.json")
        self.assertEqual(len(self.client.responses.calls), 16)
        with patch.object(live, "BUDGET", 0), self.assertRaisesRegex(RuntimeError, "budget"):
            live.metered_call(self.client, "Sol", dict(self.rows[0], question="A different question?"))
        self.assertEqual(len(self.client.responses.calls), 16)

    def test_reviews_and_lock(self):
        run = live.run_comparison(self.client, self.rows, "pilot", self.output)
        run["attempts"][0]["response"] = '{"value":5,"unit":"pp"}'
        latest = validate(run)
        session = create_session(run, 1)
        self.assertEqual(len(session["required"]), 1)
        self.assertEqual(len(session["sampled"]), 1)
        for q in session["aliases"]:
            grades = grade_numeric(latest, q, MODELS, "5", "%", "0")
            record(session, q, grades, "Fixture reviewer", "5 %", "Synthetic test label")
        r = estimate(run, session)
        self.assertIsNone(r["selected"])
        self.assertAlmostEqual(r["rows"][0]["accuracy"], .8)
        self.assertAlmostEqual(r["rows"][0]["paired_difference"], -.2)
        self.assertEqual(r["audit_population"], 4)
        self.assertGreater(r["rows"][0]["cost_per_correct"], 0)
        path = self.path / "review.json"
        persist_review(path, session, None)
        previous = deepcopy(session)
        session["locked"] = r
        persist_review(path, session, previous)
        with self.assertRaisesRegex(ValueError, "updated"):
            persist_review(path, previous, previous)
        with self.assertRaisesRegex(ValueError, "locked"):
            record(session, self.rows[0]["id"], grades, "Name", "5", "Math")
        check_session(run, session)

    def test_provider_cost(self):
        self.assertAlmostEqual(live.estimate_cost(MODELS["Sol"], 100, 30, 10, 40, 2),
                               (60*5 + 30*.5 + 8*6.25 + 2*12.5 + 40*30)/1_000_000)

    def test_classroom_pilot_in_app(self):
        import contextlib
        from streamlit.testing.v1 import AppTest
        from relay import workspace, review_ui
        self.enterContext(patch.object(workspace, "RUNS", self.path))
        self.enterContext(patch.object(review_ui, "RUNS", self.path))
        self.enterContext(patch.object(workspace, "get_key", return_value="test-credential"))
        self.enterContext(patch.object(workspace, "client_for", return_value=contextlib.nullcontext(self.client)))
        app = AppTest.from_file(str(live.ROOT / "app.py"), default_timeout=30).run()
        def button(label):
            return next(w for w in app.button if w.label == label)
        button("Run evaluation").click().run()
        self.assertEqual(len(self.client.responses.calls), 15)
        button("Start blind review").click().run()
        fields = {w.label:w for w in app.text_input}
        fields["Reviewer"].set_value("Test reviewer")
        fields["Your calculated value"].set_value("5")
        next(w for w in app.selectbox if w.label == "Unit").set_value("%")
        app.text_area[0].set_value("Synthetic UI test calculation")
        button("Save review").click().run()
        button("Lock reviews and see the report").click().run()
        self.assertFalse(list(app.exception))
        self.assertGreaterEqual(len(app.dataframe), 2)
        self.assertFalse(any(w.label == "Use this model for new questions" for w in app.button))
        next(w for w in app.checkbox if "published key" in w.label).check().run()
        self.assertFalse(list(app.exception))
        self.assertEqual(len(self.client.responses.calls), 15)

        button("Set up another evaluation").click().run()
        button("Continue evaluation").click().run()
        self.assertTrue(any(w.value == "See the decision" for w in app.header))
        self.assertEqual(len(self.client.responses.calls), 15)
        button("Try the model").click().run()
        self.assertTrue(any(w.value == "Try the model on a new question" for w in app.header))
        self.assertEqual(len(self.client.responses.calls), 15)
        next(w for w in app.selectbox if w.label == "Model").set_value("Terra")
        next(w for w in app.text_input if w.label == "Question").set_value("How much did revenue grow?")
        app.text_area[0].set_value("Revenue rose from USD 100 million to USD 105 million.")
        button("Ask this model").click().run()
        self.assertFalse(list(app.exception))
        self.assertEqual(len(self.client.responses.calls), 16)
        self.assertEqual(self.client.responses.calls[-1]["model"], MODELS["Terra"].id)
        button("Back to decision").click().run()
        self.assertTrue(any(w.value == "See the decision" for w in app.header))

    def test_sdk_serialization_and_usage(self):
        import httpx2
        from openai import OpenAI
        def serve(request):
            self.assertEqual(request.url.path, "/v1/responses")
            body = json.loads(request.content)
            self.assertEqual(body["model"], MODELS["Terra"].id)
            self.assertEqual(body["text"]["format"]["type"], "json_schema")
            return httpx2.Response(200, json={
                "id":"test_response", "object":"response", "status":"completed", "created_at":0,
                "model":body["model"], "output":[{"id":"m", "type":"message", "role":"assistant",
                "status":"completed", "content":[{"type":"output_text","text":'{"value":1,"unit":"x"}',
                "annotations":[]}]}], "usage":{"input_tokens":100, "output_tokens":40, "total_tokens":140,
                "input_tokens_details":{"cached_tokens":30,"cache_write_tokens":10,
                "cache_write_tokens_details":{"ttl_12h_tokens":2,"ttl_30m_tokens":8}},
                "output_tokens_details":{"reasoning_tokens":12}}})
        http = httpx2.Client(transport=httpx2.MockTransport(serve))
        with OpenAI(api_key="unit-test", base_url="https://example.invalid/v1", http_client=http) as client:
            response, reused = live.metered_call(client, "Terra", self.rows[0])
        self.assertFalse(reused)
        self.assertEqual(response["response"], '{"value":1,"unit":"x"}')
        self.assertAlmostEqual(response["cost_usd"], live.estimate_cost(MODELS["Terra"],100,30,10,40,2))
