import copy
import json
import unittest
from relay.published_benchmark import benchmark_run
from relay.models import MODELS
from relay.review import create_session, record, estimate, normalize, validate, check_session, grade_numeric
from relay.benchmark import Attempt, Question, numeric_match, score

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.run = benchmark_run()

    def test_normalization(self):
        a = Attempt('q', 'Haiku', 'model', '{"value":1,"unit":"USD million"}', 0, 0, 0, 0)
        b = Attempt('q', 'Opus', 'model', '{"value":1000000,"unit":"USD"}', 0, 0, 0, 0)
        self.assertEqual(normalize(a), normalize(b))
        self.assertIsNone(normalize(Attempt('q', 'Opus', 'model', 'oops', 0, 0, 0, 0)))

    def test_precision_interval_is_shared_by_automatic_and_human_scoring(self):
        self.assertTrue(numeric_match("-20", "%", "-20.5", "%", 0))
        self.assertFalse(numeric_match("-20", "%", "-20.5001", "%", 0))
        self.assertTrue(numeric_match("33.3", "%", "33.3333333333", "%", 1))
        self.assertTrue(numeric_match("1.0", "USD million", "1000030", "USD", 1))
        self.assertFalse(numeric_match("1.0", "USD million", "1050001", "USD", 1))
        self.assertTrue(numeric_match("3", "count", "3", "count", None))
        self.assertFalse(numeric_match("3", "count", "3.1", "count", None))

        qid = "GS/2012/page_142.pdf-1"
        question = next(q for q in self.run["questions"] if q["id"] == qid)
        attempt = next(a for a in self.run["attempts"] if a["question_id"] == qid and a["tier"] == "Luna")
        labeled = Question(**(question | {"value": "-20"}))
        parsed = Attempt.from_record(attempt)
        self.assertEqual(score(labeled, parsed), "Correct")
        latest = validate(self.run)
        self.assertEqual(grade_numeric(latest, qid, MODELS, "-20", "%", 0)["Luna"], "Correct")

    def test_agreement_queue_uses_declared_precision(self):
        self.run["questions"] = [dict(self.run["questions"][0], unit="%", decimals=1)]
        qid = self.run["questions"][0]["id"]
        values = dict(zip(MODELS, ("33.3", "33.3333333333", "33.34")))
        self.run["attempts"] = [
            dict(question_id=qid, tier=tier, model_id="m",
                 response=json.dumps({"value": value, "unit": "%"}),
                 elapsed_ms=1, input_tokens=1, output_tokens=1, cost_usd=.01)
            for tier, value in values.items()
        ]
        session = create_session(self.run, 1)
        self.assertEqual(session["required"], [])
        self.assertEqual(session["agreements"], [qid])

    def test_reproducibility_and_binding(self):
        s = create_session(self.run)
        self.assertEqual(s, create_session(self.run))
        changed = copy.deepcopy(self.run)
        changed['questions'][0]['excerpt'] += 'changed'
        with self.assertRaises(ValueError):
            check_session(changed, s)

    def test_labels_rejected(self):
        self.run['questions'][0]['value'] = '20'
        with self.assertRaises(ValueError):
            validate(self.run)

    def test_weighted_accuracy_and_incomplete(self):
        # Four matching questions plus two disagreements; audit only one matching question.
        self.run['questions'] = self.run['questions'][:6]
        for question in self.run['questions']:
            question['unit'] = 'count'
            question['decimals'] = None
        ids = [q['id'] for q in self.run['questions']]
        self.run['attempts'] = []
        for i, qid in enumerate(ids):
            for tier in MODELS:
                value = 2 if i >= 4 and tier == 'Luna' else 1
                self.run['attempts'].append(dict(question_id=qid, tier=tier, model_id='m', response=json.dumps(dict(value=value, unit='count')), elapsed_ms=1, input_tokens=1, output_tokens=1, cost_usd=.01))
        s = create_session(self.run, 1)
        self.assertEqual(estimate(self.run, s)['rows'], [])
        for qid in s['aliases']:
            grades = {t: 'Correct' for t in MODELS}
            if qid in s['required']:
                grades['Luna'] = 'Wrong'
            record(s, qid, grades, 'reviewer', '1 count', 'source calculation')
        result = estimate(self.run, s)
        self.assertAlmostEqual(result['rows'][0]['accuracy'], 4/6)
        self.assertAlmostEqual(result['rows'][0]['paired_difference'], -2/6)
        self.assertAlmostEqual(result['rows'][0]['cost_per_correct'], .06/4)
        self.assertLess(result['rows'][0]['accuracy_lower'], 4/6)

if __name__ == '__main__':
    unittest.main()
