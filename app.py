"""Launch the guided evaluation with python -m streamlit run app.py."""
import streamlit as st

from relay import review_ui, workspace
from relay.legacy_ui import show_legacy_report
from relay.models import MODELS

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
                st.caption(f"{index + 1}. {label}")
        if current == 0 or current == 3:
            return workspace.credential_input()
    return ""


def show_evaluation(run, path):
    if run["schema_version"] == 1:
        show_steps(2)
        show_legacy_report(run)
        return
    if not workspace.is_complete(run):
        typed = show_steps(0)
        workspace.resume(run, path, typed)
        return

    latest, review_path, session = review_ui.load_review(run)
    result = session.get("locked") if session else None
    if result is None:
        show_steps(1)
        st.header("Review answers")
        review_ui.render_review(run, latest, review_path, session)
        return

    if st.session_state.get("try_model"):
        typed = show_steps(3)
        if st.button("Back to decision"):
            st.session_state.pop("try_model", None)
            st.rerun()
        workspace.fresh_question(typed, result.get("selected"))
        return

    show_steps(2)
    st.header("See the decision")
    review_ui.show_report(run, session, latest)
    if set(MODELS) == {tier for _, tier in latest} and st.button("Try the model", type="primary"):
        st.session_state["try_model"] = True
        st.rerun()


st.set_page_config(page_title="Relay | Model evaluation", layout="wide")
st.title("Relay")
if st.session_state.get("evaluation"):
    if st.button("Set up another evaluation"):
        st.session_state.pop("evaluation", None)
        st.session_state.pop("try_model", None)
        st.rerun()

try:
    if st.session_state.get("evaluation"):
        show_evaluation(*st.session_state["evaluation"])
    else:
        typed = show_steps(0)
        st.header("Set up a model evaluation")
        st.write("Compare three models on the same financial-report questions, then decide which one to use for this workflow.")
        evaluation = workspace.open_previous() or workspace.setup(typed)
        if evaluation:
            st.session_state["evaluation"] = evaluation
            st.rerun()
except (OSError, ValueError, RuntimeError, KeyError, TypeError, RecursionError) as exc:
    st.error(str(exc))
