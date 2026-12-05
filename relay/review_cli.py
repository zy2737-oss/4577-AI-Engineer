"""Prepare blind inputs and verify a completed review against separately held labels."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from .benchmark import Question, score
from .models import tiers_for
from .review import FIELDS, create_session, estimate, fingerprint, validate


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prepare = sub.add_parser('prepare', help='split a labeled v1 run into blind run and isolated key')
    prepare.add_argument('input', type=Path)
    prepare.add_argument('--output', type=Path, required=True)
    prepare.add_argument('--key', type=Path, required=True)
    queue = sub.add_parser('queue')
    queue.add_argument('run', type=Path)
    queue.add_argument('--output', type=Path, required=True)
    queue.add_argument('--audit-size', type=int, default=5)
    queue.add_argument('--seed', type=int, default=4577)
    report = sub.add_parser('report', help='freeze the decision before unsealing answers')
    report.add_argument('run', type=Path)
    report.add_argument('session', type=Path)
    report.add_argument('--output', type=Path, required=True)
    unseal = sub.add_parser('unseal', help='post-review validation only; never updates reviewer verdicts')
    unseal.add_argument('run', type=Path)
    unseal.add_argument('session', type=Path)
    unseal.add_argument('report', type=Path)
    unseal.add_argument('key', type=Path)
    unseal.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            from .benchmark import load_run
            source = load_run(args.input.read_bytes())
            if args.output.resolve() == args.key.resolve() or args.output.exists() or args.key.exists():
                raise ValueError('Use two distinct new files for public data and private key')
            public = dict(schema_version=2, mode=source.mode,
                          settings={'provenance': 'Separated from a labeled run; metadata intentionally excluded'},
                          questions=[{k: getattr(q, k) for k in FIELDS} for q in source.questions],
                          attempts=[asdict(a) for a in source.attempts])
            key = {q.id: dict(value=q.value, unit=q.unit, decimals=q.decimals) for q in source.questions}
            write_new(args.key, key)
            write_new(args.output, public)
        else:
            run = json.loads(args.run.read_text())
            if args.command == 'queue':
                write_new(args.output, create_session(run, args.audit_size, args.seed))
            else:
                session = json.loads(args.session.read_text())
                result = estimate(run, session, **session.get("policy", {}))
                if not result['rows']:
                    raise ValueError(result['decision'])
                frozen = dict(run_hash=fingerprint(run), session_hash=fingerprint(session), result=result)
                if args.command == 'report':
                    write_new(args.output, frozen)
                else:
                    if json.loads(args.report.read_text()) != frozen:
                        raise ValueError('Frozen report does not match the current run and reviews')
                    key = json.loads(args.key.read_text())
                    if set(key) != {q['id'] for q in run['questions']}:
                        raise ValueError('Answer key must cover exactly this run')
                    latest = validate(run)
                    truth = {}
                    for q in run['questions']:
                        labeled = Question(**q, **key[q['id']])
                        truth[q['id']] = {t: score(labeled, latest[q['id'], t]) == 'Correct' for t in tiers_for(run['attempts'])}
                    metrics = []
                    for row in result['rows']:
                        t = row['model']
                        accuracy = sum(values[t] for values in truth.values()) / len(truth)
                        reviewed = session['reviews']
                        agreement = sum((r['grades'][t] == 'Correct') == truth[qid][t] for qid, r in reviewed.items()) / len(reviewed)
                        metrics.append(dict(model=t, true_accuracy=accuracy, estimated_accuracy=row['accuracy'],
                                            estimation_error=row['accuracy']-accuracy, reviewer_agreement=agreement))
                    write_new(args.output, dict(frozen=frozen, validation=metrics))
        print(f'Saved {args.output}')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f'Relay: {exc}\n')

if __name__ == '__main__':
    main()
