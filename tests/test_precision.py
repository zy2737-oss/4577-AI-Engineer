"""Regression tests for shared precision rules and the published rescore."""
import json
import unittest
from decimal import Decimal
from relay.benchmark import (Attempt, Question, score, numeric_verdict,
                             precision_tolerance, typed_precision)
from relay.review import grade_numeric, create_session
from relay.published_benchmark import benchmark_run
from relay.rescore import generate

class PrecisionTests(unittest.TestCase):
    def test_boundary_is_inclusive_and_sign_symmetric(self):
        for sign in (-1,1):
            for value in ('20.48','20.5'):
                self.assertEqual(numeric_verdict(Decimal(value)*sign,'%',20*sign,'%',Decimal('.5')),'Correct')
            self.assertEqual(numeric_verdict(Decimal('20.5001')*sign,'%',20*sign,'%',Decimal('.5')),'Wrong value')

    def test_typed_precision_preserves_trailing_zeros(self):
        self.assertEqual(typed_precision('33.30'),2)
        self.assertEqual(precision_tolerance(typed_precision('33.3'),'%'),Decimal('.05'))
        self.assertEqual(precision_tolerance(typed_precision('33.30'),'%'),Decimal('.005'))
        self.assertEqual(precision_tolerance(0,'count'),0)

    def test_human_and_key_share_rule(self):
        for reference,decimals,response in [('33.3',1,'33.3333333333'),('-20',0,'-20.5'),('17.32',2,'17.3')]:
            q=Question('q','r','One step','source','question',reference,'%',decimals)
            a=Attempt('q','Luna','m',json.dumps(dict(value=response,unit='%')),0,0,0,0)
            expected=score(q,a)
            grades=grade_numeric({('q','Luna'):a},'q',['Luna'],reference,'%',str(precision_tolerance(decimals,'%')))
            self.assertEqual(grades['Luna'],'Correct' if expected=='Correct' else 'Wrong')
        self.assertEqual(score(q,a),'Wrong value')

    def test_units_counts_and_malformed_outputs(self):
        self.assertEqual(numeric_verdict('1000000','USD','1','USD million','0'),'Correct')
        self.assertEqual(numeric_verdict('3','pp','3','%','.5'),'Wrong unit')
        self.assertEqual(numeric_verdict('3.1','count','3','count','0'),'Wrong value')
        with self.assertRaises(ValueError):
            numeric_verdict('3','count','3','count','.5')
        with self.assertRaises(ValueError):
            numeric_verdict('3','%','3','%','-.1')
        a=Attempt('q','Luna','m','not JSON',0,0,0,0)
        self.assertEqual(grade_numeric({('q','Luna'):a},'q',['Luna'],'3','%','.5')['Luna'],'Wrong')

    def test_rescore_and_queue_are_reproducible(self):
        results,report=generate()
        self.assertEqual(results['models']['Luna']['correct'],48)
        self.assertEqual(len(report['changed_verdicts']),1)
        self.assertIn('Sol',report['before_decision'])
        self.assertIn('Luna',report['after_decision'])
        # Close answers remain mandatory: approximate equality is not transitive.
        self.assertEqual(len(create_session(benchmark_run())['required']),21)
