"""Set up a comparison or try one question with the saved workflow choice."""
import hashlib
import json
import streamlit as st

from .credentials import get_key
from .live import RUNS, BUDGET, budget_used, bundled, client_for, metered_call, public_questions, run_comparison, run_settings
from .models import MODELS, PREVIOUS_OPENAI, REFERENCE


def credential_input():
    with st.expander("API key"):
        st.caption("Use your local .env or macOS Keychain, or enter a key for this session.")
        return st.text_input("Session key", type="password", key="session-secret")


def key_or_stop(typed):
    key = get_key(typed)
    if not key:
        st.error("Enter a session key or set OPENAI_API_KEY in your local .env file.")
        st.stop()
    return key


def setup():
    choice = st.sidebar.radio("Question set", ["5-question pilot", "10-question pilot", "50 development questions",
                                               "300 held-out questions", "My own questions"])
    if choice == "My own questions":
        upload = st.file_uploader("Upload questions and report excerpts", type="json")
        st.caption("Use the same fields as data/finqa/development.json. Only the excerpt and question go to the provider.")
        if not upload:
            st.stop()
        data = json.loads(upload.getvalue())
        rows = public_questions(data["questions"] if isinstance(data, dict) else data)
        purpose = "pilot"
    else:
        count = int(choice.split("-")[0].split(" ")[0])
        purpose = "holdout" if count == 300 else "pilot"
        rows = bundled("holdout" if purpose == "holdout" else "development")[:count]
    st.subheader("Compare three models on the same questions")
    lineup = ", ".join(model.id for model in MODELS.values())
    st.write(f"{len(rows)} questions · {lineup} · up to {len(MODELS) * len(rows)} paid calls")
    st.caption(f"{REFERENCE} is the reference. Completed calls are reused. Local spending limit: ${BUDGET:.0f}; used or reserved: ${budget_used():.4f}.")
    with st.expander("Preview a question"):
        st.write(rows[0]['question'])
        st.text(rows[0]['excerpt'])
    with st.expander("Decision thresholds"):
        floor = st.slider("Minimum accuracy (%)", 0, 100, 90)
        margin = st.slider("Acceptable accuracy loss (percentage points)", 0, 30, 5)
    policy = {"floor":floor/100, "max_loss":margin/100}
    typed = credential_input()
    digest = hashlib.sha256(json.dumps([rows, run_settings(purpose, policy)], sort_keys=True).encode()).hexdigest()[:20]
    output = RUNS / ("comparison-" + digest + ".json")
    if output.exists():
        existing = json.loads(output.read_bytes())
        if len(existing['attempts']) == 3 * len(rows):
            st.success("All answers are saved. Continue to the review below.")
            return existing
    if st.button("Run comparison", type="primary"):
        key = key_or_stop(typed)
        progress = st.progress(0)
        def update(done, total, reused):
            progress.progress(done/total, text=f"{done}/{total} responses · {'loaded from this computer' if reused else 'received'}")
        with client_for(key) as client:
            run_comparison(client, rows, purpose, output, update, policy=policy)
        st.rerun()
    st.stop()


def fresh_question():
    st.subheader("Ask one financial-report question")
    path = RUNS / "workflow.json"
    default = json.loads(path.read_bytes()) if path.exists() else {}
    models = {model.id: (tier, model) for tier, model in MODELS.items()}
    previous = PREVIOUS_OPENAI.get(default.get("model"))
    saved_id = default.get("model_id", previous.id if previous else None)
    if previous and saved_id == previous.id:
        models[saved_id] = (default["model"], previous)
    if saved_id in models:
        st.caption(f"Saved workflow model: {saved_id}.")
    choices = list(models)
    selected = saved_id if saved_id in models else MODELS[REFERENCE].id
    model_id = st.selectbox("Model for this question", choices, index=choices.index(selected))
    tier, model = models[model_id]
    excerpt = st.text_area("Report excerpt")
    question = st.text_input("Question")
    typed = credential_input()
    if st.button("Ask this model", type="primary"):
        row = dict(id="fresh", report_id="local", steps="Unclassified", excerpt=excerpt, question=question)
        public_questions([row])
        with client_for(key_or_stop(typed)) as client:
            result, reused = metered_call(client, tier, row, model)
        st.code(result['response'] or "No numeric answer")
        cost = result["cost_usd"]
        st.caption(f"{'Saved response' if reused else 'New response'} · {result['elapsed_ms']:.0f} ms · "
                   + (f"${cost:.6f} per call at the recorded rates" if cost is not None else "Cost uncertain"))
