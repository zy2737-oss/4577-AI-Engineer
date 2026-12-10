"""Label-free review with a reproducible audit and conservative uncertainty bounds."""
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from decimal import localcontext
from statistics import median
from functools import lru_cache
import numpy as np
from pathlib import Path
from tempfile import NamedTemporaryFile

from .benchmark import Attempt, UNITS, number, numeric_match, precision_tolerance, read_json

from .models import tiers_for
from .published_benchmark import DIRECTORY, benchmark_run

TEXT_FIELDS = ('id', 'report_id', 'steps', 'excerpt', 'question', 'unit')
FIELDS = (*TEXT_FIELDS, 'decimals')


@lru_cache(maxsize=1)
def exposed_reports():
    development = read_json((DIRECTORY.parent / "development.json").read_bytes())
    return frozenset(q["report_id"] for q in development + benchmark_run()["questions"])


def holdout_overlap(run):
    return {q["report_id"] for q in run["questions"]} & exposed_reports()


def can_save_choice(run):
    return (run["mode"] == "live"
            and run.get("settings", {}).get("purpose") == "holdout"
            and not holdout_overlap(run))


def fingerprint(run):
    return hashlib.sha256(json.dumps(run, sort_keys=True).encode()).hexdigest()


def validate(run):
    if run.get('schema_version') != 2 or run.get('mode') != 'live':
        raise ValueError('Expected a version 2 label-free run')
    questions = run['questions']
    if not questions or len({q['id'] for q in questions}) != len(questions):
        raise ValueError('Questions must be nonempty with unique IDs')
    for q in questions:
        if set(q) != set(FIELDS) or any(not isinstance(q[k], str) or not q[k].strip() for k in TEXT_FIELDS):
            raise ValueError('Expected public question fields with unit and decimal precision; remove answer labels')
        if q['unit'] not in UNITS:
            raise ValueError(f"Invalid answer unit for {q['id']}")
        try:
            precision_tolerance(q['decimals'])
        except ValueError as exc:
            raise ValueError(f"Invalid decimal precision for {q['id']}") from exc
        if q['unit'] == 'count' and q['decimals'] is not None:
            raise ValueError(f"Counts require exact scoring for {q['id']}")
    tiers = tiers_for(run['attempts'])
    known = {q['id'] for q in questions}
    latest = {}
    for row in run['attempts']:
        a = Attempt.from_record(row)
        if a.question_id not in known:
            raise ValueError('Unknown question ID')
        latest[a.question_id, a.tier] = a
    if any((q['id'], t) not in latest for q in questions for t in tiers):
        raise ValueError('Finish all model attempts before creating the review queue')
    return latest


def normalize(attempt):
    if attempt.error or attempt.stop_reason in ('max_tokens', 'refusal'):
        return None
    try:
        a = read_json(attempt.response)
        if not isinstance(a, dict) or set(a) != {'value', 'unit'} or not isinstance(a['unit'], str):
            return None
        family, scale = UNITS[a['unit']]
        with localcontext() as ctx:
            ctx.prec = 80
            return family, number(a['value']) * scale
    except (KeyError, ValueError, TypeError):
        return None


def create_session(run, audit_size=5, seed=4577):
    latest = validate(run)
    tiers = tiers_for(run['attempts'])
    if type(audit_size) is not int or audit_size < 0:
        raise ValueError('Audit size must be a nonnegative integer')
    required, agreements = [], []
    for q in run['questions']:
        answers = [normalize(latest[q['id'], t]) for t in tiers]
        agree = False
        if None not in answers and len({answer[0] for answer in answers}) == 1:
            family, factor = UNITS[q['unit']]
            if answers[0][0] == family:
                with localcontext() as ctx:
                    ctx.prec = 80
                    values = [answer[1] / factor for answer in answers]
                    agree = max(values) - min(values) <= precision_tolerance(q['decimals'])
        (agreements if agree else required).append(q['id'])
    rng = random.Random(seed)
    sampled = rng.sample(sorted(agreements), min(audit_size, len(agreements)))
    aliases = {}
    for qid in sorted(required + sampled):
        shuffled = list(tiers)
        rng.shuffle(shuffled)
        aliases[qid] = dict(zip(('A', 'B', 'C'), shuffled))
    return dict(version=1, run_hash=fingerprint(run), seed=seed, audit_size=audit_size,
                required=required, agreements=agreements, sampled=sampled, aliases=aliases, reviews={})


def check_session(run, session):
    expected = create_session(run, session['audit_size'], session['seed'])
    if any(session.get(k) != v for k, v in expected.items() if k != 'reviews'):
        raise ValueError('Review session does not match this run and audit design')
    for qid, review in session['reviews'].items():
        if qid not in expected['aliases']:
            raise ValueError('Unexpected review ID')
        _validate_review(review, expected['aliases'][qid].values())


def _validate_review(review, tiers):
    if set(review['grades']) != set(tiers) or any(v not in ('Correct', 'Wrong', 'Unresolved') for v in review['grades'].values()):
        raise ValueError('Record one verdict per model')
    if any(not isinstance(review.get(k), str) or not review[k].strip() for k in ('reviewer', 'evidence', 'answer', 'timestamp')):
        raise ValueError('Reviewer, independent answer, evidence and timestamp are required')


def record(session, qid, grades, reviewer, answer, evidence, label=None):
    if session.get("locked"):
        raise ValueError("This review has been locked.")
    if qid not in session['aliases']:
        raise ValueError('Question is not in the frozen queue')
    review = dict(grades=grades, reviewer=reviewer, answer=answer, evidence=evidence,
                  timestamp=datetime.now(timezone.utc).isoformat())
    if label is not None:
        review['label'] = label
    _validate_review(review, session['aliases'][qid].values())
    session.setdefault('history', []).append(dict(question_id=qid, **review))
    session['reviews'][qid] = review


def save(path, session):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            json.dump(session, f, indent=2, allow_nan=False)
            f.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


@lru_cache(maxsize=256)
def success_bounds(population, sample, hits):
    """Equal-tailed 95% exact bounds for successes in the finite agreement pool."""
    if sample == population:
        return hits, hits
    divisor = math.comb(population, sample)
    def accepted(total, upper_tail):
        low, high = max(0, sample - population + total), min(total, sample)
        ks = range(max(low, hits), high+1) if upper_tail else range(low, min(hits, high)+1)
        mass = sum(math.comb(total, k)*math.comb(population-total, sample-k) for k in ks)
        return 40 * mass >= divisor
    possibilities = range(hits, population - sample + hits + 1)
    lower = next(t for t in possibilities if accepted(t, True))
    upper = next(t for t in reversed(possibilities) if accepted(t, False))
    return lower, upper


def estimate(run, session, floor=.90, max_loss=.05):
    check_session(run, session)
    ids = session['required'] + session['sampled']
    reviews = session['reviews']
    if any(q not in reviews or 'Unresolved' in reviews[q]['grades'].values() for q in ids):
        return {'decision': 'Evidence incomplete: finish all selected reviews', 'rows': []}
    if session['agreements'] and not session['sampled']:
        return {'decision': 'Evidence incomplete: audit matching answers', 'rows': []}
    # Equal normalized answers must receive equal correctness judgments.
    latest = validate(run)
    tiers = tiers_for(run['attempts'])
    reference = tiers[-1]
    for qid in session['sampled']:
        if len(set(reviews[qid]['grades'].values())) != 1:
            return {'decision': 'Resolve inconsistent verdicts on precision-equivalent answers', 'rows': []}
    for qid in ids:
        for t in tiers:
            for u in tiers:
                a, b = normalize(latest[qid, t]), normalize(latest[qid, u])
                if a is not None and a == b and reviews[qid]['grades'][t] != reviews[qid]['grades'][u]:
                    return {'decision': 'Resolve inconsistent verdicts on equivalent answers', 'rows': []}
    n = len(run['questions'])
    population, sample = len(session['agreements']), len(session['sampled'])
    common_hits = sum(reviews[q]['grades'][reference] == 'Correct' for q in session['sampled'])
    common_estimate = population * common_hits / sample if sample else 0
    common_low, common_high = success_bounds(population, sample, common_hits)
    groups = {}
    for q in run['questions']:
        groups.setdefault(q['report_id'], []).append(q['id'])
    groups = list(groups.values())
    sizes = np.array([len(g) for g in groups])
    draws = np.random.default_rng(4577).integers(len(groups), size=(3000, len(groups)))
    denominator = sizes[draws].sum(axis=1)
    rows = []
    required = set(session['required'])
    for tier in tiers:
        hits = sum(reviews[q]['grades'][tier] == 'Correct' for q in required)
        estimated = hits + common_estimate
        def gap(q):
            if q not in required:
                return 0
            grades = reviews[q]['grades']
            return int(grades[tier] == 'Correct') - int(grades[reference] == 'Correct')
        differences = np.array([sum(gap(q) for q in group) for group in groups])
        delta = float(differences.sum() / n)
        resamples = differences[draws].sum(axis=1) / denominator
        gap_low = float(np.quantile(resamples, .025))
        bound = 'paired report bootstrap'
        if tier != reference and (len(groups) < 2 or np.ptp(resamples) < 1e-12):
            radius = math.sqrt(2 * sum((len(group)/n)**2 for group in groups) * math.log(1/.025))
            gap_low = max(-1, delta - radius)
            bound = 'conservative bound for a degenerate bootstrap'
        attempts = [a for a in run['attempts'] if a['tier'] == tier]
        cost = None if any(a['cost_usd'] is None for a in attempts) else sum(a['cost_usd'] for a in attempts)
        latencies = [latest[q['id'], tier].elapsed_ms for q in run['questions'] if not latest[q['id'], tier].error]
        rows.append(dict(model=tier, accuracy=estimated/n, estimated_correct=estimated,
                         accuracy_lower=(hits+common_low)/n, accuracy_upper=(hits+common_high)/n,
                         paired_difference=delta, difference_lower=gap_low, difference_method=bound,
                         cost_per_correct=cost/estimated if cost is not None and estimated else None,
                         cost_per_correct_lower=cost/(hits+common_high) if cost is not None and hits+common_high else None,
                         cost_per_correct_upper=cost/(hits+common_low) if cost is not None and hits+common_low else None,
                         total_cost=cost, median_ms=median(latencies) if latencies else None,
                         p95_ms=float(np.quantile(latencies, .95)) if latencies else None))
    baseline = rows[-1]
    selected = None
    if run.get('settings', {}).get('purpose') != 'holdout' or run['mode'] != 'live':
        decision = 'Practice run complete. Use the held-out study to choose a workflow default.'
    elif not can_save_choice(run):
        decision = 'This holdout reuses earlier source reports. Use a report-disjoint holdout to choose a workflow default.'
    elif baseline['accuracy_lower'] < floor:
        decision = f'{reference} has not established the accuracy floor on this benchmark.'
    elif any(row['total_cost'] is None for row in rows):
        decision = 'Reconcile unknown API charges before choosing a model.'
    else:
        selected = reference
        for row in rows[:-1]:
            if (row['accuracy_lower'] >= floor and row['difference_lower'] >= -max_loss
                and row['cost_per_correct'] is not None and baseline['cost_per_correct'] is not None
                and row['cost_per_correct'] < baseline['cost_per_correct']):
                selected = row['model']
                break
        decision = f'Use {selected} for this workflow.' if selected != reference else f'Keep {reference}. Neither lower tier cleared all thresholds.'
    by_step = []
    for step in sorted({q['steps'] for q in run['questions']}):
        subset = {q['id'] for q in run['questions'] if q['steps'] == step}
        audit = subset.intersection(session['sampled'])
        matches = subset.intersection(session['agreements'])
        shared = len(matches) * sum(reviews[q]['grades'][reference] == 'Correct' for q in audit) / len(audit) if audit else 0
        row = {'Question type': step, 'Questions': len(subset), 'Matching answers audited': len(audit)}
        for tier in tiers:
            successes = sum(reviews[q]['grades'][tier] == 'Correct' for q in subset.intersection(required))
            row[tier] = None if matches and not audit else (successes + shared)/len(subset)
        by_step.append(row)
    new_calls = [a for a in run['attempts'] if not a.get('reused', False)]
    new_cost = None if any(a['cost_usd'] is None for a in new_calls) else sum(a['cost_usd'] for a in new_calls)
    return dict(decision=decision, selected=selected, rows=rows, by_step=by_step,
                new_calls=len(new_calls), new_call_cost=new_cost,
                audit_population=population, audit_sample=sample, reviewed=len(ids), total=n,
                report_clusters=len(groups), floor=floor, max_loss=max_loss)


def grade_numeric(attempts, qid, tiers, value, unit, decimals):
    if not value.strip():
        raise ValueError('Enter the value you calculated from the report.')
    expected = number(value)
    if unit not in UNITS:
        raise ValueError('Choose a unit.')
    precision_tolerance(decimals)
    if unit == 'count' and (decimals is not None or expected != expected.to_integral_value()):
        raise ValueError('Use a whole number and exact precision for counts.')
    grades = {}
    for tier in tiers:
        attempt = attempts[qid, tier]
        try:
            answer = read_json(attempt.response)
            matches = (not attempt.error and attempt.stop_reason not in ('max_tokens', 'refusal')
                       and isinstance(answer, dict) and set(answer) == {'value', 'unit'}
                       and numeric_match(expected, unit, answer['value'], answer['unit'], decimals))
        except (KeyError, ValueError, TypeError):
            matches = False
        grades[tier] = 'Correct' if matches else 'Wrong'
    return grades


def persist_review(path, session, previous):
    from filelock import FileLock
    path.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(path) + '.lock', timeout=5):
        current = read_json(path.read_bytes()) if path.exists() else None
        if current != previous:
            raise ValueError('Another reviewer updated this run. Refresh before saving.')
        save(path, session)
