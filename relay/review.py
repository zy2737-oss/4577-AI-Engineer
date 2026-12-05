"""Label-free review with a reproducible audit and conservative uncertainty bounds."""
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from decimal import localcontext
from pathlib import Path
from tempfile import NamedTemporaryFile

from .benchmark import Attempt, MODELS, UNITS, number, read_json

FIELDS = ('id', 'report_id', 'steps', 'excerpt', 'question')


def fingerprint(run):
    return hashlib.sha256(json.dumps(run, sort_keys=True).encode()).hexdigest()


def validate(run):
    if run.get('schema_version') != 2 or run.get('mode') not in ('fixture', 'live'):
        raise ValueError('Expected a version 2 label-free run')
    questions = run['questions']
    if not questions or len({q['id'] for q in questions}) != len(questions):
        raise ValueError('Questions must be nonempty with unique IDs')
    for q in questions:
        if set(q) != set(FIELDS) or any(not isinstance(q[k], str) or not q[k].strip() for k in FIELDS):
            raise ValueError('Only public question fields are allowed; remove labels and calculation annotations')
    known = {q['id'] for q in questions}
    latest = {}
    for row in run['attempts']:
        a = Attempt(**row)
        if a.question_id not in known:
            raise ValueError('Unknown question ID')
        latest[a.question_id, a.tier] = a
    if any((q['id'], t) not in latest for q in questions for t in MODELS):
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
    if type(audit_size) is not int or audit_size < 0:
        raise ValueError('Audit size must be a nonnegative integer')
    required, agreements = [], []
    for q in run['questions']:
        answers = [normalize(latest[q['id'], t]) for t in MODELS]
        (agreements if None not in answers and len(set(answers)) == 1 else required).append(q['id'])
    rng = random.Random(seed)
    sampled = rng.sample(sorted(agreements), min(audit_size, len(agreements)))
    aliases = {}
    for qid in sorted(required + sampled):
        tiers = list(MODELS)
        rng.shuffle(tiers)
        aliases[qid] = dict(zip(('A', 'B', 'C'), tiers))
    return dict(version=1, run_hash=fingerprint(run), seed=seed, audit_size=audit_size,
                required=required, agreements=agreements, sampled=sampled, aliases=aliases, reviews={})


def check_session(run, session):
    expected = create_session(run, session['audit_size'], session['seed'])
    if any(session.get(k) != v for k, v in expected.items() if k != 'reviews'):
        raise ValueError('Review session does not match this run and audit design')
    for qid, review in session['reviews'].items():
        if qid not in expected['aliases']:
            raise ValueError('Unexpected review ID')
        _validate_review(review)


def _validate_review(review):
    if set(review['grades']) != set(MODELS) or any(v not in ('Correct', 'Wrong', 'Unresolved') for v in review['grades'].values()):
        raise ValueError('Record one verdict per model')
    if any(not isinstance(review.get(k), str) or not review[k].strip() for k in ('reviewer', 'evidence', 'answer', 'timestamp')):
        raise ValueError('Reviewer, independent answer, evidence and timestamp are required')


def record(session, qid, grades, reviewer, answer, evidence):
    if qid not in session['aliases']:
        raise ValueError('Question is not in the frozen queue')
    review = dict(grades=grades, reviewer=reviewer, answer=answer, evidence=evidence,
                  timestamp=datetime.now(timezone.utc).isoformat())
    _validate_review(review)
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
    for qid in ids:
        for t in MODELS:
            for u in MODELS:
                a, b = normalize(latest[qid, t]), normalize(latest[qid, u])
                if a is not None and a == b and reviews[qid]['grades'][t] != reviews[qid]['grades'][u]:
                    return {'decision': 'Resolve inconsistent verdicts on equivalent answers', 'rows': []}
    n = len(run['questions'])
    population, sample = len(session['agreements']), len(session['sampled'])
    # Hoeffding for simple random sampling without replacement; zero error at census.
    audit_radius = 0 if population == sample else math.sqrt(math.log(2 / .025) / (2 * sample))
    counts = {}
    for q in run['questions']:
        counts[q['report_id']] = counts.get(q['report_id'], 0) + 1
    # Independent report clusters, fixed observed cluster weights. Conservative bounds.
    weight_sq = sum((size / n) ** 2 for size in counts.values())
    accuracy_radius = math.sqrt(weight_sq * math.log(1 / .025) / 2)
    difference_radius = math.sqrt(2 * weight_sq * math.log(1 / .025))
    rows = []
    for tier in MODELS:
        correct = lambda q: int(reviews[q]['grades'][tier] == 'Correct')
        estimated = sum(correct(q) for q in session['required'])
        estimated += population * sum(correct(q) for q in session['sampled']) / sample if sample else 0
        accuracy = estimated / n
        delta = sum(correct(q) - int(reviews[q]['grades']['Opus'] == 'Correct') for q in session['required']) / n
        attempts = [a for a in run['attempts'] if a['tier'] == tier]
        cost = None if any(a['cost_usd'] is None for a in attempts) else sum(a['cost_usd'] for a in attempts)
        rows.append(dict(model=tier, accuracy=accuracy,
                         accuracy_lower=max(0, accuracy - population / n * audit_radius - accuracy_radius),
                         accuracy_upper=min(1, accuracy + population / n * audit_radius + accuracy_radius),
                         paired_difference=delta, difference_lower=max(-1, delta - difference_radius) if tier != 'Opus' else 0,
                         cost_per_correct=cost / estimated if cost is not None and estimated else None,
                         total_cost=cost))
        low, high = rows[-1]['accuracy_lower'], rows[-1]['accuracy_upper']
        rows[-1]['cost_per_correct_lower'] = cost / (n * high) if cost is not None and high else None
        rows[-1]['cost_per_correct_upper'] = cost / (n * low) if cost is not None and low else None
    decision = 'Keep Opus: insufficient evidence for a switch'
    baseline = rows[-1]
    if baseline['accuracy_lower'] < floor:
        decision = 'Review workflow: Opus has not established the accuracy floor'
    else:
        for row in rows[:-1]:
            if (row['accuracy_lower'] >= floor and row['difference_lower'] >= -max_loss
                and row['cost_per_correct'] is not None and baseline['cost_per_correct'] is not None
                and row['cost_per_correct'] < baseline['cost_per_correct']):
                decision = 'Pilot ' + row['model'] + ': quality bounds pass; estimated cost is lower'
                break
    return dict(decision=decision, rows=rows, audit_population=population, audit_sample=sample,
                reviewed=len(ids), total=n, report_clusters=len(counts))
