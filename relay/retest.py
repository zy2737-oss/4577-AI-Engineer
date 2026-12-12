"""Compare one candidate with recorded models on exactly the same reviewed cases."""
from dataclasses import asdict

from filelock import FileLock, Timeout

from . import live
from .benchmark import Attempt, SCORING_POLICY, precision_tolerance, read_json
from .models import REFERENCE, tiers_for
from .published_benchmark import benchmark_key, benchmark_run
from .review import check_session, fingerprint, grade_label, save, validate


def reviewed_cases(run, session=None):
    if session is None:
        if run != benchmark_run():
            raise ValueError("Open a locked review or the recorded benchmark.")
        return {qid: dict(value=str(label["value"]), unit=label["unit"],
                          tolerance=str(precision_tolerance(label["decimals"], label["unit"])))
                for qid, label in benchmark_key().items()}

    check_session(run, session)
    if not session.get("locked"):
        raise ValueError("Lock the review first.")
    cases = {}
    for qid, review in session["reviews"].items():
        label = review.get("label") or {}
        if label.get("scoring_policy") == SCORING_POLICY and "Unresolved" not in review["grades"].values():
            cases[qid] = ({"unanswerable": True} if label.get("unanswerable") else
                          {key: label[key] for key in ("value", "unit", "tolerance")})
    return cases


def comparison_plan(run, session, model, effort):
    cases = reviewed_cases(run, session)
    if not cases:
        raise ValueError("This report has no reviewed numeric answers under the current scoring policy.")
    return dict(source_run=fingerprint(run), source_review=fingerprint(session) if session else "audited-benchmark",
                cases=cases, scoring_policy=SCORING_POLICY, candidate=asdict(model),
                request=live.request_body(REFERENCE, {"question": "", "excerpt": ""}, model, effort=effort))


def result_path(plan):
    return live.RUNS / ("retest-" + fingerprint(plan) + ".json")


def completed_tests(run, session):
    """List finished tests for this exact source evaluation and review."""
    source = fingerprint(run)
    review_id = fingerprint(session) if session else "audited-benchmark"
    found = {}
    paths = sorted(live.RUNS.glob("retest-*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    names = {path.name for path in paths}
    paths.extend(path for path in live.PUBLISHED_RESULTS.glob("retest-*.json") if path.name not in names)
    for path in paths:
        try:
            result = read_json(path.read_bytes())
            plan = result["plan"]
            if (plan["source_run"] == source and plan["source_review"] == review_id
                    and plan["scoring_policy"] == SCORING_POLICY and path.name == result_path(plan).name
                    and set(result["attempts"]) == set(plan["cases"])):
                setting = plan["request"].get("reasoning", {}).get("effort", "default")
                found[path] = f"{plan['candidate']['id']} · {len(result['attempts'])} questions · {setting} effort · {path.stem[-6:]}"
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return found


def evaluate(client, run, session, model, effort, progress=None):
    plan = comparison_plan(run, session, model, effort)
    path = result_path(plan)
    path.parent.mkdir(exist_ok=True, parents=True)
    try:
        with FileLock(str(path) + ".lock", timeout=0):
            result = read_json(path.read_bytes()) if path.exists() else dict(plan=plan, attempts={})
            if result["plan"] != plan:
                raise ValueError("Saved settings differ from this comparison.")
            rows = [q for q in run["questions"] if q["id"] in plan["cases"]]
            for index, row in enumerate(rows, 1):
                qid = row["id"]
                if qid not in result["attempts"]:
                    attempt, reused = live.metered_call(client, REFERENCE, row, model, effort=effort)
                    result["attempts"][qid] = dict(attempt, reused=reused)
                    save(path, result)
                if progress:
                    progress(index, len(rows))
            return result
    except Timeout:
        raise ValueError("This retest is already running in another tab.") from None


def paired_results(run, result):
    plan = result["plan"]
    cases = plan["cases"]
    if plan["source_run"] != fingerprint(run) or set(result["attempts"]) != set(cases):
        raise ValueError("Finish collection on the original reviewed questions.")
    latest = validate(run)
    groups = list(tiers_for(run["attempts"]))
    candidate = "New candidate"
    groups.append(candidate)
    summary, details = [], []
    for group in groups:
        costs, hits, ids = [], 0, set()
        for qid, label in cases.items():
            attempt = Attempt.from_record(result["attempts"][qid]) if group == candidate else latest[qid, group]
            verdict = grade_label({(qid, group): attempt}, qid, [group], label)[group]
            hits += int(verdict == "Correct")
            costs.append(attempt.cost_usd)
            ids.add(attempt.model_id)
            details.append({"Question": qid, "Series": group, "Model": attempt.model_id,
                            "Response": attempt.response, "Verdict": verdict})
        total = None if None in costs else sum(costs)
        summary.append({"Series": group, "Model": ", ".join(sorted(ids)), "Correct": hits,
                        "Questions": len(cases), "Accuracy": hits / len(cases), "API cost ($)": total,
                        "Cost / correct ($)": total / hits if total is not None and hits else None})
    return summary, details
