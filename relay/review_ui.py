"""Blind numeric adjudication and an explicitly locked decision report."""
from copy import deepcopy
import json
import math
import streamlit as st
from .benchmark import UNITS, Question, score, SCORING_POLICY, precision_tolerance, typed_precision, number
from .live import PUBLISHED_RESULTS, ROOT, RUNS
from .models import MODELS, PREVIOUS_OPENAI, tiers_for
from .published_benchmark import benchmark_key, benchmark_run
from .review import (create_session, validate, fingerprint, check_session, record, persist_review,
                     save, estimate, grade_numeric, grade_label, can_save_choice, holdout_overlap)


def review_form(q, latest, session):
    qid = q["id"]
    st.subheader(q["question"])
    with st.expander("Read source report · " + q["report_id"], expanded=True):
        st.text(q["excerpt"])
    previous = session["reviews"].get(qid, {})
    label = previous.get("label", {})
    aliases = session["aliases"][qid]
    with st.expander("Inspect the three anonymous answers"):
        for alias, tier in aliases.items():
            a = latest[qid, tier]
            st.write("Answer " + alias)
            st.code(a.response or "No usable response", language=None)
    # Widgets outside a form refresh the verdict preview before any save occurs.
    prefix = "review-" + session["run_hash"][:12] + qid
    reviewer = st.text_input("Reviewer", value=previous.get("reviewer", st.session_state.get("reviewer_name", "")), key=prefix+"reviewer")
    unsupported = st.checkbox("The excerpt does not support a unique numeric answer", value=label.get("unanswerable", False), key=prefix+"unsupported")
    a, b, c = st.columns(3)
    value = a.text_input("Your calculated value", value=label.get("value", ""), key=prefix+"value", disabled=unsupported)
    unit = b.selectbox("Unit", list(UNITS), index=list(UNITS).index(label["unit"]) if label.get("unit") else None,
                       placeholder="Select unit", key=prefix+"unit", disabled=unsupported)
    custom = c.checkbox("Override suggested tolerance", value=bool(label.get("tolerance")), key=prefix+"custom", disabled=unsupported)
    error = None
    tolerance = ""
    decimals = None
    try:
        if unsupported:
            grades = grade_label(latest, qid, aliases.values(), {"unanswerable": True})
            tolerance = "—"
        elif custom:
            tolerance = c.text_input("Allowed difference (±)", value=label.get("tolerance", "0"), key=prefix+"tolerance")
        else:
            decimals = typed_precision(value) if value.strip() else None
            tolerance = str(precision_tolerance(decimals, unit))
            c.caption(f"Suggested allowed difference: ±{tolerance}")
        if not unsupported:
            grades = grade_numeric(latest, qid, aliases.values(), value, unit, tolerance) if value.strip() and unit else None
    except ValueError as exc:
        error = str(exc)
        grades = None
    if unsupported:
        st.caption("A correct response to an unsupported question returns null for both value and unit. Record the reason from the source.")
    elif value.strip() and unit and not error:
        st.caption(f"Policy: {SCORING_POLICY}. Accept absolute difference ≤ {tolerance} {unit}. "
                   + (f"Declared decimal places: {decimals}. " if decimals is not None else "Explicit tolerance. ")
                   + "Counts are exact. Set precision from the question/source before inspecting model answers.")
    if grades is not None:
        st.dataframe([{"Answer":alias, "Verdict":grades[tier], "Allowed difference":f"±{tolerance} {unit}"}
                      for alias,tier in aliases.items()], hide_index=True)
    if error:
        st.warning(error)
    evidence = st.text_area("Source figures or calculation", value=previous.get("evidence", ""), key=prefix+"evidence")
    unresolved = st.checkbox("Needs a second look", value=bool(previous and "Unresolved" in previous["grades"].values()), key=prefix+"unresolved")
    if not st.button("Save review", type="primary", key=prefix+"save",
                     disabled=not unresolved and grades is None):
        return False
    if not reviewer.strip() or not evidence.strip():
        raise ValueError("Enter a reviewer name and the source figures, calculation or reason for uncertainty.")
    if unresolved:
        record(session, qid, {t: "Unresolved" for t in aliases.values()}, reviewer, "Unresolved", evidence)
    elif unsupported:
        record(session, qid, grades, reviewer, "No supported numeric answer", evidence,
               dict(unanswerable=True, scoring_policy=SCORING_POLICY))
    else:
        record(session, qid, grades, reviewer, f"{value} {unit}", evidence,
               dict(value=value, unit=unit, tolerance=tolerance, decimals=decimals, scoring_policy=SCORING_POLICY))
    st.session_state["reviewer_name"] = reviewer.strip()
    return True


def show_report(run, session, latest):
    result = session["locked"]
    if any(r.get("label", {}).get("scoring_policy") != SCORING_POLICY for r in session["reviews"].values()):
        st.warning("Historical review: verdicts retain their original scoring policy. They have not been rescored under the current policy.")
    st.subheader(result["decision"])
    unsupported_count = sum(r.get("label", {}).get("unanswerable") is True for r in session["reviews"].values())
    if unsupported_count:
        st.caption(f"{unsupported_count} reviewed questions lack a unique numeric answer in the supplied source. A valid abstention receives credit on these cases.")
    st.caption(f"{result['total']} questions across {result['report_clusters']} reports · "
               f"{result['reviewed']} reviewed · {result['audit_sample']}/{result['audit_population']} matching answers audited")
    if session.get("review_provenance"):
        with st.expander("Review methodology"):
            provenance = session["review_provenance"]
            st.write(provenance["method"])
            st.caption(provenance["note"])
            st.caption(provenance["unsupported_policy"])
    if run.get("settings", {}).get("purpose") == "benchmark":
        st.caption("Opening this recorded comparison makes zero API calls.")
    elif "new_calls" in result:
        cost = result["new_call_cost"]
        dollars = f"${cost:.5f}" if cost is not None else "uncertain"
        st.write(f"New calls in this comparison: {result['new_calls']} · Estimated new spend: {dollars}")
    st.dataframe([{"Model":r["model"], "Estimated accuracy": f"{r['accuracy']:.1%}",
                   "Audit interval":f"{r['accuracy_lower']:.1%} – {r['accuracy_upper']:.1%}",
                   "Gap vs. reference": f"{100*r['paired_difference']:+.1f} pp",
                   "Lower gap bound": f"{100*r['difference_lower']:+.1f} pp",
                   "USD / correct":r["cost_per_correct"], "API cost (USD)":r["total_cost"],
                   "Median ms":r["median_ms"], "p95 ms":r["p95_ms"]} for r in result["rows"]],
                 hide_index=True, width="stretch", column_config={
                     col:st.column_config.NumberColumn(format="$%.6f") for col in ("USD / correct","API cost (USD)")})
    st.caption("Accuracy uses all disagreements and a weighted sample of agreements. The audit interval applies to this question set. Cost excludes review time.")
    from .economics import render as render_economics
    render_economics({r["model"]:r["total_cost"] for r in result["rows"]}, result["total"], result["reviewed"],
                     result.get("new_call_cost"))
    with st.expander("Accuracy by question type"):
        st.dataframe(result["by_step"], hide_index=True, column_config={
            t: st.column_config.NumberColumn(format="percent") for t in tiers_for(run["attempts"])})
    with st.expander("Reviewed answers and source calculations"):
        qid = st.selectbox("Reviewed question", list(session["reviews"]))
        review = session["reviews"][qid]
        st.write(review["answer"], "·", review["evidence"])
        st.dataframe([{"Model":t, "Answer":latest[qid,t].response, "Verdict":v} for t,v in review["grades"].items()], hide_index=True)
    selected = result.get("selected")
    model_ids = {attempt.model_id for (_, tier), attempt in latest.items() if tier == selected}
    supported = {profile[selected].id for profile in (MODELS, PREVIOUS_OPENAI) if selected in profile}
    if run.get("settings", {}).get("purpose") == "holdout" and (overlap := holdout_overlap(run)):
        st.warning(f"This saved evaluation shares {len(overlap)} reports with an earlier dataset. Its report remains available for inspection.")
    if (len(model_ids) == 1 and model_ids <= supported and can_save_choice(run)
            and st.button("Use this model for new questions")):
        save(RUNS / "workflow.json", {"model":selected, "model_id":next(iter(model_ids)), "run":session["run_hash"]})
        st.success("Saved. Open Try a new question in the sidebar.")
    if run["mode"] == "live" and st.checkbox("Cross-check against the bundled published key"):
        from .live import bundled
        sources = {q["id"]:q for split in ("development","holdout") for q in bundled(split)}
        verified = {q["id"]: q for q in benchmark_run()["questions"]}
        is_verified = all(verified.get(q["id"]) == q for q in run["questions"])
        if is_verified or all(sources.get(q["id"]) == q for q in run["questions"]):
            key = benchmark_key() if is_verified else json.loads((ROOT / "data/finqa/published-key.json").read_bytes())
            rows = []
            for t in tiers_for(run["attempts"]):
                correct = {q["id"]: score(Question(**q, **key[q["id"]]), latest[q["id"],t]) == "Correct" for q in run["questions"]}
                conflicts = [qid for qid,r in session["reviews"].items() if (r["grades"][t]=="Correct") != correct[qid]]
                rows.append({"Model":t,"Published-key correct":sum(correct.values()),"Total":len(correct),
                             "Review differences":", ".join(conflicts) or "None"})
            st.dataframe(rows, hide_index=True)
            if is_verified:
                st.caption("The benchmark references were checked against their source reports before collection.")
            else:
                st.caption("Published units and rounding are provisional. This check also treats an unsupported answer as a numeric failure. Inspect disagreements before using either score as a production decision.")
        else:
            st.info("No matching published key for these source questions.")
    with st.expander("Export"):
        for label, data, name in [("Comparison",run,"comparison"),("Review history",session,"review"),("Decision report",result,"decision")]:
            st.download_button(label, json.dumps(data, indent=2), name + ".json", mime="application/json")


def load_review(run):
    latest = validate(run)
    path = RUNS / ("review-" + fingerprint(run) + ".json")
    published = PUBLISHED_RESULTS / path.name
    source = published if published.is_file() else path
    session = json.loads(source.read_bytes()) if source.is_file() else None
    if session is not None:
        check_session(run, session)
    return latest, path, session


def render_review(run, latest, path, session):
    if session is None:
        st.subheader("Prepare the review")
        st.write("Check every disagreement against the report. Also check a random sample of matching answers to catch shared mistakes.")
        matches = len(create_session(run, 0)["agreements"])
        size = st.number_input(f"Matching questions to audit ({matches} available)", min_value=0,
                               value=math.ceil(.20 * matches), step=1, disabled=not matches)
        if matches and not 1 <= size <= matches:
            st.info("Select at least one matching answer and at most the available number.")
            return
        if st.button("Start blind review", type="primary"):
            session = create_session(run, int(size))
            session["policy"] = run.get("settings", {}).get("policy", {"floor":.90, "max_loss":.05})
            persist_review(path, session, None)
            st.rerun()
        return
    original = deepcopy(session)
    queue = list(session["aliases"])
    done = [qid for qid,r in session["reviews"].items() if "Unresolved" not in r["grades"].values()]
    remaining = [qid for qid in queue if qid not in done]
    st.progress(len(done)/len(queue) if queue else 1., text=f"{len(done)} of {len(queue)} questions checked")
    st.caption(f"{len(session['required'])} disagreements or missing answers · {len(session['sampled'])} matching answers selected")
    if not remaining and st.button("Lock reviews and see the report", type="primary"):
        result = estimate(run, session, **session.get("policy", {}))
        if not result["rows"]:
            raise ValueError(result["decision"])
        session["locked"] = result
        persist_review(path, session, original)
        st.rerun()
    questions = {q["id"]:q for q in run["questions"]}
    if queue:
        selector = "pick-" + session["run_hash"]
        if st.session_state.pop("advance-" + selector, False):
            st.session_state[selector] = (remaining or queue)[0]
        qid = st.selectbox("Review question", queue, index=queue.index((remaining or queue)[0]), key=selector,
                           format_func=lambda i: ("✓ " if i in done else "") + i)
        if review_form(questions[qid], latest, session):
            persist_review(path, session, original)
            st.session_state["advance-" + selector] = True
            st.rerun()
