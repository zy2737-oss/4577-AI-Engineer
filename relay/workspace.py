"""Set up, resume and try the model from a financial-report evaluation."""
from datetime import datetime
import hashlib
import json

from filelock import Timeout
import streamlit as st

from .credentials import get_key
from .live import (MODELS, RUNS, BUDGET, budget_used, bundled, client_for,
                   metered_call, public_questions, run_comparison, run_settings)

QUESTION_SETS = {
    "5 questions · Quick pilot": ("development", 5),
    "10 questions · Extended pilot": ("development", 10),
    "50 questions · Development set": ("development", 50),
    "300 questions · Held-out evaluation": ("holdout", 300),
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
    return len(run["attempts"]) >= len(run["questions"]) * len(MODELS)


def open_previous():
    with st.expander("Continue a previous evaluation"):
        st.caption("Reopen runs saved on this computer or import a real run exported from Relay.")
        recent = {}
        for path in sorted(RUNS.glob("comparison-*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                run = json.loads(path.read_bytes())
                if run["mode"] != "live":
                    continue
                date = datetime.fromtimestamp(path.stat().st_mtime).strftime("%b %d, %H:%M")
                status = "Ready for review or report" if is_complete(run) else "Collection paused"
                label = f"{len(run['questions'])} questions · {status} · {date}"
                recent[path] = (run, label)
            except (OSError, ValueError, TypeError, KeyError):
                continue
        if recent:
            path = st.selectbox("Saved on this computer", list(recent), format_func=lambda p: recent[p][1])
            if st.button("Continue evaluation"):
                return recent[path][0], path
        upload = st.file_uploader("Import a Relay run (.json)", type="json")
        if upload and st.button("Open imported run"):
            run = json.loads(upload.getvalue())
            if run.get("mode") != "live" or run.get("schema_version") not in (1, 2):
                raise ValueError("Choose an exported live Relay comparison.")
            if run["schema_version"] == 2 and not is_complete(run):
                raise ValueError("Resume collection on the original computer and export the completed run.")
            return run, None
    return None


def collect(typed, rows, purpose, output, policy, saved=0):
    key = key_or_stop(typed)
    total = len(rows) * len(MODELS)
    progress = st.progress(saved / total, text=f"{saved}/{total} responses collected")

    def update(done, total, reused):
        source = "loaded from this computer" if reused else "received"
        progress.progress(done / total, text=f"{done}/{total} responses · {source}")

    try:
        with client_for(key) as client:
            return run_comparison(client, rows, purpose, output, update, policy=policy)
    except Timeout:
        raise RuntimeError("This evaluation is already running in another tab.") from None


def setup(typed):
    choice = st.selectbox("Question set", [*QUESTION_SETS, "Upload my own questions"])
    if choice == "Upload my own questions":
        upload = st.file_uploader("Upload questions and report excerpts", type="json")
        st.caption("Use the fields in data/finqa/development.json. Relay sends each question and its excerpt to OpenAI.")
        if not upload:
            return None
        data = json.loads(upload.getvalue())
        rows = public_questions(data["questions"] if isinstance(data, dict) else data)
        purpose = "pilot"
    else:
        split, count = QUESTION_SETS[choice]
        purpose = "holdout" if split == "holdout" else "pilot"
        rows = bundled(split)[:count]

    st.write(f"Compare GPT-5.6 Luna, Terra and Sol on {len(rows)} questions.")
    st.caption(f"Sol is the reference · Up to {len(MODELS) * len(rows)} paid calls · "
               f"${budget_used():.4f} used or reserved of the ${BUDGET:.0f} local limit")
    with st.expander("Preview a question"):
        st.write(rows[0]["question"])
        st.text(rows[0]["excerpt"])
    with st.expander("Decision thresholds"):
        floor = st.slider("Minimum accuracy (%)", 0, 100, 90)
        margin = st.slider("Acceptable accuracy loss vs. Sol (percentage points)", 0, 30, 5)
    policy = {"floor": floor / 100, "max_loss": margin / 100}
    digest = hashlib.sha256(json.dumps([rows, run_settings(purpose, policy)], sort_keys=True).encode()).hexdigest()[:20]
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
            return collect(typed, rows, purpose, output, policy, saved), output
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
        result = collect(typed, run["questions"], settings["purpose"], path, settings["policy"], saved)
        st.session_state["evaluation"] = (result, path)
        st.rerun()


def fresh_question(typed, recommendation):
    st.header("Try the model on a new question")
    path = RUNS / "workflow.json"
    saved = json.loads(path.read_bytes()).get("model") if path.exists() else None
    tiers = list(MODELS)
    if recommendation in MODELS:
        default = recommendation
        st.caption(f"This evaluation selected {default}. Try it on a fresh report excerpt.")
    elif saved in MODELS:
        default = saved
        st.caption(f"Using the workflow's saved model, {default}.")
    else:
        default = tiers[-1]
        st.caption(f"Try a single paid request. {default} is the reference model for this evaluation.")
    with st.form("try-model"):
        tier = st.selectbox("Model", tiers, index=tiers.index(default))
        excerpt = st.text_area("Report excerpt")
        question = st.text_input("Question")
        if not st.form_submit_button("Ask this model", type="primary"):
            return
    row = dict(id="fresh", report_id="local", steps="Unclassified", excerpt=excerpt, question=question)
    public_questions([row])
    with client_for(key_or_stop(typed)) as client:
        result, reused = metered_call(client, tier, row)
    st.code(result["response"] or "No numeric answer")
    cost = result["cost_usd"]
    st.caption(f"{'Saved response' if reused else 'New response'} · {result['elapsed_ms']:.0f} ms · "
               + (f"${cost:.6f} per call at the recorded rates" if cost is not None else "Cost uncertain"))
