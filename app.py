"""Launch Relay with python -m streamlit run app.py."""
import json

import streamlit as st

from relay import review_ui, workspace, retest_ui
from relay.benchmark import load_run
from relay.models import MODELS, PREVIOUS_OPENAI
from relay.published_benchmark import benchmark_run, scored_benchmark
from relay.report_ui import show_scored_report
from relay.review import can_save_choice


STEPS = ("Set up evaluation", "Review answers", "See the decision", "Try the model")


def show_steps(current):
    with st.sidebar:
        st.header("Evaluation")
        for index, label in enumerate(STEPS):
            if index < current:
                st.markdown(f"✓ {label}")
            elif index == current:
                st.markdown(f"**{index + 1}. {label}**")
            else:
                st.caption(label)
        if current in (0, 3):
            return workspace.credential_input()
    return ""


def show_evaluation(run, path):
    if run["schema_version"] == 1:
        show_steps(2)
        show_scored_report(load_run(json.dumps(run)))
        return
    if not workspace.is_complete(run):
        workspace.resume(run, path, show_steps(0))
        return

    latest, review_path, session = review_ui.load_review(run)
    result = session.get("locked") if session else None
    if result is None:
        show_steps(1)
        st.header("Review answers")
        review_ui.render_review(run, latest, review_path, session)
        return

    selected = result.get("selected")
    model_ids = {attempt.model_id for (_, tier), attempt in latest.items() if tier == selected}
    recommendation = next(iter(model_ids)) if len(model_ids) == 1 and can_save_choice(run) else None
    if st.session_state.get("try_model") == session["run_hash"]:
        typed = show_steps(3)
        if st.button("Back to decision"):
            st.session_state.pop("try_model", None)
            st.rerun()
        workspace.fresh_question(typed, recommendation)
        return

    show_steps(2)
    st.header("See the decision")
    review_ui.show_report(run, session, latest)
    retest_ui.render(run, session)
    supported_ids = {model.id for lineup in (MODELS, PREVIOUS_OPENAI) for model in lineup.values()}
    if any(attempt.model_id in supported_ids for attempt in latest.values()):
        if st.button("Try the model", type="primary"):
            st.session_state["try_model"] = session["run_hash"]
            st.rerun()


st.set_page_config(page_title="Relay | Model evaluation", layout="wide")
st.title("Relay")
mode = st.sidebar.radio("Workspace", ("FinQA benchmark", "Evaluation"))

try:
    if mode == "FinQA benchmark":
        view = st.sidebar.radio("Benchmark view", ("Results", "Review anonymous answers"))
        if view == "Results":
            show_scored_report(scored_benchmark(), published=True)
            retest_ui.render(benchmark_run())
        else:
            show_evaluation(benchmark_run(), None)
    elif st.session_state.get("evaluation"):
        if st.button("Set up another evaluation"):
            st.session_state.pop("evaluation", None)
            st.session_state.pop("try_model", None)
            st.rerun()
        show_evaluation(*st.session_state["evaluation"])
    else:
        typed = show_steps(0)
        st.header("Set up a model evaluation")
        st.write("Compare three models on the same financial-report questions.")
        evaluation = workspace.open_previous() or workspace.setup(typed)
        if evaluation:
            st.session_state["evaluation"] = evaluation
            st.rerun()
except (OSError, ValueError, RuntimeError, KeyError, TypeError, RecursionError) as exc:
    st.error(str(exc))
