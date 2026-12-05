"""Prepare a reproducible, label-free FinQA pilot from an official dataset JSON."""
import argparse
import hashlib
import json
import random
from pathlib import Path
from .review_cli import write_new


def prepare(rows, count, seed, excluded=()):
    eligible = [r for r in rows if '/'.join(r['id'].split('/')[:2]) not in excluded
                and isinstance(r['qa'].get('exe_ans'), (int, float))
                and not isinstance(r['qa'].get('exe_ans'), bool)]
    selected = random.Random(seed).sample(sorted(eligible, key=lambda r: r['id']), count)
    questions, key = [], {}
    for r in selected:
        excerpt = '\n'.join(r['pre_text']) + '\n\n' + '\n'.join(' | '.join(map(str, row)) for row in r['table']) + '\n\n' + '\n'.join(r['post_text'])
        questions.append(dict(id=r['id'], report_id='/'.join(r['id'].split('/')[:2]),
                              steps='Unclassified', excerpt=excerpt, question=r['qa']['question']))
        key[r['id']] = {k: r['qa'].get(k) for k in ('answer', 'exe_ans', 'program')}
    return dict(schema_version=2, mode='live', settings={'sampling_seed': seed, 'source': 'FinQA',
                'sampling': 'Uniform sample of numeric questions after excluding report IDs'}, questions=questions, attempts=[]), key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--key', type=Path, required=True)
    p.add_argument('--count', type=int, default=20)
    p.add_argument('--seed', type=int, default=4577)
    p.add_argument('--exclude-run', type=Path, help='Exclude every source report in this prior development run')
    a = p.parse_args()
    try:
        if a.count < 1 or a.output.resolve() == a.key.resolve() or a.output.exists() or a.key.exists():
            raise ValueError('Use a positive count and two distinct new output files')
        data = a.dataset.read_bytes()
        excluded = {q['report_id'] for q in json.loads(a.exclude_run.read_text())['questions']} if a.exclude_run else set()
        run, key = prepare(json.loads(data), a.count, a.seed, excluded)
        run['settings']['source_sha256'] = hashlib.sha256(data).hexdigest()
        write_new(a.key, key)
        write_new(a.output, run)
        print(f'Prepared {len(run["questions"])} questions. Raw answer key is separate; unit/precision reconciliation is required before final scoring.')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.exit(1, f'Relay: {exc}\n')

if __name__ == '__main__':
    main()
