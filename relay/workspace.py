"""Set up, resume and try the model from a financial-report evaluation."""
from datetime import datetime
import hashlib
import json

from filelock import Timeout
import streamlit as st

from .credentials import get_key
from .live import (PUBLISHED_RESULTS, RUNS, BUDGET, budget_used, bundled, client_for,
                   metered_call, public_questions, run_comparison, run_settings)
from .models import MODELS, PREVIOUS_OPENAI, REFERENCE, tiers_for
from .review import fingerprint

QUESTION_SETS = {
    "5 questions · Quick pilot": ("development", 5),
    "10 questions · Extended pilot": ("development", 10),
    "30 questions · Larger pilot": ("development", 30),
    "50 questions · Development set": ("development", 50),
    "300 questions · Held-out evaluation": ("holdout", 300),
    "20 questions · Private-style stress test": ("stress", 20),
}


def credential_input():
    def remember():
        st.session_state["evaluation_api_key"] = st.session_state["session-secret"]

    if "session-secret" not in st.session_state:
        st.session_state["session-secret"] = st.session_state.get("evaluation_api_key", "")
    with st.expander("OpenAI API key"):
        st.caption("Use your local .env or macOS Keychain, or enter a key for this session.")
        return st.text_input("Session key", type="password", key="session-secret", on_change=remember)


def key_or_stop(typed):
    key = get_key(typed)
    if not key:
        st.error("Enter a session key in the sidebar or set OPENAI_API_KEY in your local .env file.")
        st.stop()
    return key


def is_complete(run):
    attempts = run["attempts"]
    if not attempts or not run["questions"]:
        return False
    tiers = tiers_for(attempts)
    completed = {(a["question_id"], a["tier"]) for a in attempts}
    return completed == {(q["id"], tier) for q in run["questions"] for tier in tiers}


def parse_saved_run(content):
    """Distinguish question inputs from completed run exports before inspecting fields."""
    try:
        run = json.loads(content)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Choose a valid Relay run JSON file.") from exc
    if isinstance(run, list) or (isinstance(run, dict) and "questions" in run and not run.get("attempts")):
        raise ValueError("This file contains questions, not completed model responses. Under Question set, select Upload my own questions and upload it there.")
    if not isinstance(run, dict) or run.get("mode") != "live" or run.get("schema_version") not in (1, 2):
        raise ValueError("Choose an exported live Relay comparison. For new questions, select Upload my own questions below.")
    try:
        if run["schema_version"] == 2:
            from .review import validate
            validate(run)
        else:
            from .benchmark import load_run
            load_run(content)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError("This is not a complete valid Relay run. Resume collection on the original computer and export the completed comparison.") from exc
    return run


def open_previous():
    with st.expander("Continue a previous evaluation"):
        st.caption("Open a published result without an API key, resume a local run, or import an exported comparison.")
        recent = {}
        published = sorted(PUBLISHED_RESULTS.glob("comparison-*.json"))
        local = sorted(RUNS.glob("comparison-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for path in [*published, *local]:
            try:
                run = json.loads(path.read_bytes())
                if run["mode"] != "live":
                    continue
                origin = "Published" if path.parent == PUBLISHED_RESULTS else datetime.fromtimestamp(path.stat().st_mtime).strftime("%b %d, %H:%M")
                if run["schema_version"] == 1:
                    status = "Scored report"
                elif is_complete(run):
                    review_path = path.parent / ("review-" + fingerprint(run) + ".json")
                    session = json.loads(review_path.read_bytes()) if review_path.exists() else {}
                    status = "Decision report" if session.get("locked") else "Ready for review"
                else:
                    status = f"{len(run['attempts'])}/{len(run['questions'])*3} responses"
                purpose = "Held-out" if run.get("settings", {}).get("purpose") == "holdout" else "Pilot"
                if all(q["report_id"].startswith("synthetic/") for q in run["questions"]):
                    purpose = "Private-style stress test"
                label = f"{len(run['questions'])} questions · {purpose} · {status} · {origin}"
                recent[path] = (run, label)
            except (OSError, ValueError, TypeError, KeyError):
                continue
        if recent:
            path = st.selectbox("Published and local evaluations", list(recent), format_func=lambda p: recent[p][1])
            if st.button("Continue evaluation"):
                return recent[path][0], path
        st.caption("This importer is for saved model responses. For a file containing only questions, use Question set → Upload my own questions below.")
        upload = st.file_uploader("Import a Relay run (.json)", type="json")
        if upload and st.button("Open imported run"):
            try:
                run = parse_saved_run(upload.getvalue())
            except ValueError as exc:
                st.error(str(exc))
                return None
            return run, None
    return None


def collect(typed, rows, purpose, output, policy, saved=0, study=None):
    key = key_or_stop(typed)
    total = len(rows) * len(MODELS)
    progress = st.progress(saved / total, text=f"{saved}/{total} responses collected")

    def update(done, total, reused):
        source = "loaded from this computer" if reused else "received"
        progress.progress(done / total, text=f"{done}/{total} responses · {source}")

    try:
        with client_for(key) as client:
            return run_comparison(client, rows, purpose, output, update, policy=policy, study=study)
    except Timeout:
        raise RuntimeError("This evaluation is already running in another tab.") from None


def setup(typed):
    study = None
    formal = False
    confirmed = False
    choice = st.selectbox("Question set", [*QUESTION_SETS, "Upload my own questions"])
    if choice == "Upload my own questions":
        from .imports import parse_questions, TEMPLATE
        st.download_button("Download question template (CSV)", TEMPLATE, "relay-questions.csv", mime="text/csv")
        upload = st.file_uploader("Upload questions and report excerpts", type=["csv","xlsx","json"])
        st.caption("Required columns: report_id, question, excerpt. IDs and step types are optional. Excel uses the first sheet. Keep one stable report_id per source document; omit answer keys and formulas. Uploaded excerpts are sent to OpenAI only when you run evaluation.")
        if not upload:
            return None
        rows = parse_questions(upload.getvalue(), upload.name)
        st.dataframe(rows, hide_index=True)
        formal = st.radio("Evaluation purpose", ["Development pilot", "Formal evaluation"]) == "Formal evaluation"
        purpose = "holdout" if formal else "pilot"
        if formal:
            from .study import exposure
            conflicts = exposure(rows, RUNS)
            if conflicts:
                st.error("These questions overlap known development reports or source excerpts: " + ", ".join(conflicts[:5]))
                return None
            confirmed = st.checkbox("These reports were not used to tune prompts or scoring. I will freeze the thresholds and scoring policy before collection.")
            st.caption("Relay checks bundled development/benchmark material and local pilot runs. It cannot detect work on other computers, renamed and edited sources, or prior model training exposure. Small formal sets can still be inconclusive.")
    else:
        split, count = QUESTION_SETS[choice]
        purpose = "holdout" if split == "holdout" else "pilot"
        rows = bundled(split)[:count]

    lineup = ", ".join(model.id for model in MODELS.values())
    st.write(f"Compare {lineup} on {len(rows)} questions.")
    st.caption(f"{REFERENCE} is the reference · Up to {len(MODELS) * len(rows)} paid calls · "
               f"${budget_used():.4f} used or reserved of the ${BUDGET:.0f} local limit")
    with st.expander("Preview a question"):
        st.write(rows[0]["question"])
        st.text(rows[0]["excerpt"])
    with st.expander("Decision thresholds"):
        floor = st.slider("Minimum accuracy (%)", 0, 100, 90)
        margin = st.slider(f"Acceptable accuracy loss vs. {REFERENCE} (percentage points)", 0, 30, 5)
    policy = {"floor": floor / 100, "max_loss": margin / 100}
    if formal:
        if not confirmed:
            st.info("Confirm the formal evaluation declaration before collecting responses.")
            return None
        from .study import declaration
        study = declaration(rows, RUNS, confirmed)
    digest = hashlib.sha256(json.dumps([rows, run_settings(purpose, policy, study=study)], sort_keys=True).encode()).hexdigest()[:20]
    output = RUNS / ("comparison-" + digest + ".json")
    existing = json.loads(output.read_bytes()) if output.exists() else None
    if existing and is_complete(existing):
        st.success("These answers are already saved on this computer.")
        if st.button("Continue to review", type="primary"):
            return existing, output
    else:
        saved = len(existing["attempts"]) if existing else 0
        if saved:
            st.caption(f"{saved} responses already saved. Relay will continue from there.")
        if st.button("Resume collection" if saved else "Run evaluation", type="primary"):
            return collect(typed, rows, purpose, output, policy, saved, study=study), output
    return None


def resume(run, path, typed):
    st.header("Resume collecting answers")
    settings = run["settings"]
    if path is None or settings.get("provider") != "OpenAI":
        st.info("Open a completed export or start a new evaluation.")
        return
    saved = len(run["attempts"])
    st.write(f"{saved} of {len(run['questions']) * len(MODELS)} responses are saved.")
    if st.button("Resume collection", type="primary"):
        result = collect(typed, run["questions"], settings["purpose"], path, settings["policy"], saved, study=settings.get("study"))
        st.session_state["evaluation"] = (result, path)
        st.rerun()


def fresh_question(typed, recommendation):
    st.header("Try the model on a new question")
    path = RUNS / "workflow.json"
    saved = json.loads(path.read_bytes()) if path.exists() else {}
    previous = PREVIOUS_OPENAI.get(saved.get("model"))
    saved_id = saved.get("model_id", previous.id if previous else None)
    models = {model.id: (tier, model) for tier, model in MODELS.items()}
    models.update({model.id: (tier, model) for tier, model in PREVIOUS_OPENAI.items()
                   if model.id in (recommendation, saved_id)})
    default = next((model_id for model_id in (recommendation, saved_id) if model_id in models), MODELS[REFERENCE].id)
    choices = list(models)
    st.caption("The form sends one paid request to the selected model.")
    with st.form("try-model"):
        model_id = st.selectbox("Model", choices, index=choices.index(default))
        excerpt = st.text_area("Report excerpt")
        question = st.text_input("Question")
        if not st.form_submit_button("Ask this model", type="primary"):
            return
    row = dict(id="fresh", report_id="local", steps="Unclassified", excerpt=excerpt, question=question)
    public_questions([row])
    tier, model = models[model_id]
    with client_for(key_or_stop(typed)) as client:
        result, reused = metered_call(client, tier, row, model)
    st.code(result["response"] or "No numeric answer")
    cost = result["cost_usd"]
    st.caption(f"{'Saved response' if reused else 'New response'} · {result['elapsed_ms']:.0f} ms · "
               + (f"${cost:.6f} per call at the recorded rates" if cost is not None else "Cost uncertain"))
