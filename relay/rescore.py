"""Reproduce the benchmark's post-hoc precision sensitivity analysis without API calls."""
import hashlib
import json
from dataclasses import replace
from decimal import Decimal, ROUND_HALF_UP
from .benchmark import SCORING_POLICY, compare, number, precision_tolerance, suggest, UNITS
from .published_benchmark import DIRECTORY, scored_benchmark


def legacy_correct(q, attempt):
    """Frozen v1 rounding behavior, retained solely for before/after analysis."""
    a = json.loads(attempt.response)
    value = number(a['value']) * UNITS[a['unit']][1] / UNITS[q.unit][1]
    expected = number(q.value)
    if q.decimals is not None:
        quantum = Decimal(1).scaleb(-q.decimals)
        value = value.quantize(quantum, rounding=ROUND_HALF_UP)
        expected = expected.quantize(quantum, rounding=ROUND_HALF_UP)
    return value == expected


def generate():
    run = scored_benchmark()
    summaries, outcomes = compare(run, run.questions)
    old = json.loads((DIRECTORY / 'results-v1.json').read_text())
    results = json.loads(json.dumps(old))
    results['scoring'] = SCORING_POLICY + ': inclusive half-unit tolerance at declared precision; exact counts and unspecified precision.'
    results['analysis_status'] = 'Post-hoc rescore of existing replies; not a new held-out experiment.'
    changes = []
    for tier, summary in summaries.items():
        row = results['models'][tier]
        row.update(correct=summary.correct, accuracy=summary.accuracy,
                   cost_per_correct=summary.estimated_cost/summary.correct if summary.correct else None)
        verdicts = {}
        for q in run.questions:
            attempt, verdict = outcomes[q.id,tier]
            verdicts[verdict] = verdicts.get(verdict,0)+1
            before = legacy_correct(q,attempt)
            if before != (verdict == 'Correct'):
                changes.append(dict(question_id=q.id, model=tier, response=attempt.response,
                                    reference=q.value, unit=q.unit, decimals=q.decimals,
                                    tolerance=str(precision_tolerance(q.decimals,q.unit)),
                                    before='Correct' if before else 'Wrong value', after=verdict))
        row['verdicts'] = verdicts
    predicates = dict(one_step=lambda q:q.steps=='One step',multi_step=lambda q:q.steps=='Multi-step',
                      percent=lambda q:q.unit=='%',usd=lambda q:UNITS[q.unit][0]=='currency')
    for group,predicate in predicates.items():
        subset = [q for q in run.questions if predicate(q)]
        for tier in summaries:
            results['subgroups'][group][tier] = dict(total=len(subset),correct=sum(outcomes[q.id,tier][1]=='Correct' for q in subset))
    for pair in results['paired']:
        left,right = pair.split(' vs ')
        counts = dict(both_correct=0,left_only=0,right_only=0,both_wrong=0)
        for q in run.questions:
            a,b = outcomes[q.id,left][1]=='Correct',outcomes[q.id,right][1]=='Correct'
            counts['both_correct' if a and b else 'left_only' if a else 'right_only' if b else 'both_wrong'] += 1
        results['paired'][pair] = counts
    before = {t:replace(s,correct=old['models'][t]['correct']) for t,s in summaries.items()}
    report = dict(policy=SCORING_POLICY, status=results['analysis_status'],
                  floor=.9,max_loss=.05,before_decision=suggest(before,.9,.05)[0],
                  after_decision=suggest(summaries,.9,.05)[0],changed_verdicts=changes,
                  per_question_precision=[dict(id=q.id,unit=q.unit,decimals=q.decimals,
                      tolerance=str(precision_tolerance(q.decimals,q.unit))) for q in run.questions])
    return results,report


def main():
    results,report=generate()
    for name,data in [('results.json',results),('rescore-v2.json',report)]:
        (DIRECTORY/name).write_text(json.dumps(data,indent=2)+'\n')
    path = DIRECTORY/'manifest.json'
    manifest=json.loads(path.read_text())
    for name in ('results.json','results-v1.json','rescore-v2.json'):
        manifest['package_sha256'][name]=hashlib.sha256((DIRECTORY/name).read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='per_question_precision'},indent=2))

if __name__=='__main__':
    main()
