import copy
import json
import unittest
from pathlib import Path
from relay.review import create_session, record, estimate, normalize, validate, check_session
from relay.benchmark import Attempt

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.run = json.loads(Path('tests/fixtures/blind_demo.json').read_text())

    def test_normalization(self):
        a = Attempt('q', 'Haiku', 'model', '{"value":1,"unit":"USD million"}', 0, 0, 0, 0)
        b = Attempt('q', 'Opus', 'model', '{"value":1000000,"unit":"USD"}', 0, 0, 0, 0)
        self.assertEqual(normalize(a), normalize(b))
        self.assertIsNone(normalize(Attempt('q', 'Opus', 'model', 'oops', 0, 0, 0, 0)))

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
        ids = [q['id'] for q in self.run['questions']]
        self.run['attempts'] = []
        for i, qid in enumerate(ids):
            for tier in ('Haiku', 'Sonnet', 'Opus'):
                value = 2 if i >= 4 and tier == 'Haiku' else 1
                self.run['attempts'].append(dict(question_id=qid, tier=tier, model_id='m', response=json.dumps(dict(value=value, unit='count')), elapsed_ms=1, input_tokens=1, output_tokens=1, cost_usd=.01))
        s = create_session(self.run, 1)
        self.assertEqual(estimate(self.run, s)['rows'], [])
        for qid in s['aliases']:
            grades = {t: 'Correct' for t in ('Haiku', 'Sonnet', 'Opus')}
            if qid in s['required']:
                grades['Haiku'] = 'Wrong'
            record(s, qid, grades, 'reviewer', '1 count', 'source calculation')
        result = estimate(self.run, s)
        self.assertAlmostEqual(result['rows'][0]['accuracy'], 4/6)
        self.assertAlmostEqual(result['rows'][0]['paired_difference'], -2/6)
        self.assertAlmostEqual(result['rows'][0]['cost_per_correct'], .06/4)
        self.assertLess(result['rows'][0]['accuracy_lower'], 4/6)

if __name__ == '__main__':
    unittest.main()
