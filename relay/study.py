"""Track known development exposure for user-supplied formal evaluations."""
import hashlib
import json


def source_hash(row):
    return hashlib.sha256(' '.join(row['excerpt'].split()).casefold().encode()).hexdigest()


def exposure(rows, directory):
    from .live import bundled
    from .published_benchmark import benchmark_run
    known = [*bundled('development'),*benchmark_run()['questions']]
    for path in directory.glob('comparison-*.json'):
        try:
            run=json.loads(path.read_text())
            if run.get('settings',{}).get('purpose') in ('pilot','benchmark'):
                known.extend(run['questions'])
        except (OSError,ValueError,KeyError,TypeError) as exc:
            raise ValueError(f'Cannot check development exposure in {path.name}. Repair or move the invalid run before formal evaluation.') from exc
    reports={q['report_id'] for q in known}
    sources={source_hash(q) for q in known}
    return sorted(q['id'] for q in rows if q['report_id'] in reports or source_hash(q) in sources)


def declaration(rows, directory, confirmed):
    if not confirmed:
        raise ValueError('Confirm that these reports were not used for development and that the policy is frozen.')
    conflicts=exposure(rows,directory)
    if conflicts:
        raise ValueError('Formal evaluation overlaps known development material: '+', '.join(conflicts[:5]))
    from .benchmark import SCORING_POLICY
    return dict(source='uploaded',confirmed_unseen=True,version=1,scoring_policy=SCORING_POLICY,
                dataset_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
