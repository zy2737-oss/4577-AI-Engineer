"""Test a new OpenAI model from a finished evaluation."""
import json
import re

import streamlit as st

from . import retest
from .benchmark import read_json
from .live import client_for
from .models import MODELS, PREVIOUS_OPENAI, Model
from .workspace import key_or_stop


def model_input():
    models = {m.id: m for catalog in (MODELS, PREVIOUS_OPENAI) for m in catalog.values()}
    choice = st.selectbox("Candidate model", ["Enter another OpenAI model ID", *models])
    if choice in models:
        return models[choice], "low"

    model_id = st.text_input("OpenAI model ID", placeholder="Enter the exact API model ID").strip()
    if not model_id:
        return None, None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}", model_id):
        st.warning("Enter an API model ID using letters, numbers, periods, colons, underscores or hyphens.")
        return None, None
    st.caption("Enter standard API prices in USD per million tokens for this model. Use the input rate for cached input if the model has no cache discount.")
    columns = st.columns(3)
    rates = [col.number_input(label, min_value=0.0, value=None, format="%.4f")
             for col, label in zip(columns, ["Input rate", "Cached input rate", "Output rate"])]
    effort = st.selectbox("Reasoning setting", ["Model default", "low"])
    if None in rates:
        return None, None
    if rates[0] <= 0 or rates[2] <= 0 or rates[1] > rates[0]:
        st.warning("Enter positive input and output prices and a cached price at or below the input price.")
        return None, None
    return Model(model_id, *rates), None if effort == "Model default" else effort


def show_results(run, result):
    summaries, details = retest.paired_results(run, result)
    st.dataframe(summaries, hide_index=True, column_config={
        "Accuracy": st.column_config.NumberColumn(format="percent"),
        **{col: st.column_config.NumberColumn(format="$%.6f") for col in ("API cost ($)", "Cost / correct ($)")}})
    st.caption("Costs reflect the original API usage, including reused responses. A blank cost means it is unknown or no answer was correct.")
    st.download_button("Download retest results", json.dumps(dict(**result, summary=summaries, verdicts=details), indent=2),
                       "relay-retest.json", mime="application/json")


def render(run, session=None):
    with st.expander("Test another model"):
        cases = retest.reviewed_cases(run, session)
        total = len(run["questions"])
        count = len(cases)
        source = "locked reviewer answers" if session else "audited benchmark answers"
        st.write(f"Reuse {count} {source} from {total} questions. Compare a candidate with the original models on these same questions.")
        if not count:
            st.info("A numeric review under the current scoring policy is needed to start a retest.")
            return
        st.caption("This measures performance on previously reviewed cases. The original decision stays on its own report.")
        saved_tests = retest.completed_tests(run, session)
        if saved_tests:
            previous = st.selectbox("Model test", [*saved_tests, None],
                                    format_func=lambda path: saved_tests[path] if path else "Test a different model")
            if previous:
                show_results(run, read_json(previous.read_bytes()))
                return
        model, effort = model_input()
        if model is None:
            return
        plan = retest.comparison_plan(run, session, model, effort)
        path = retest.result_path(plan)
        result = read_json(path.read_bytes()) if path.exists() else None
        saved = len(result["attempts"]) if result else 0
        if saved < count:
            st.caption(f"{saved} of {count} candidate responses saved · up to {count - saved} new paid calls. Only the question and excerpt are sent.")
            typed = st.text_input("Session key (optional with a locally configured key)", type="password", key="retest-key")
            if not st.button("Resume model test" if saved else "Run model test"):
                return
            key = key_or_stop(typed or st.session_state.get("evaluation_api_key", ""))
            progress = st.progress(saved / count)
            with client_for(key) as client:
                result = retest.evaluate(client, run, session, model, effort,
                                         lambda done, n: progress.progress(done / n, text=f"{done}/{n} answers"))
        show_results(run, result)
