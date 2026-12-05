"""Launch with python -m streamlit run app.py."""

from pathlib import Path
import json

import streamlit as st

from relay.benchmark import BASELINE, MODELS, STEPS, compare, load_run, suggest

DEMO_PATH = Path(__file__).parent / "relay" / "demo.json"

st.set_page_config(page_title="Relay | Model evaluation", layout="wide")
st.title("Relay")
st.write("Compare Claude models for financial-report Q&A.")

with st.sidebar:
    blind_demo = st.toggle("Label-free review demo", value=True)
    uploaded = st.file_uploader("Open a Relay run", type=["json"])
    floor = st.slider("Minimum accuracy (%)", 0, 100, 90)
    loss = st.slider("Maximum loss vs. Opus (percentage points)", 0, 30, 5)

try:
    raw = uploaded.getvalue() if uploaded else (DEMO_PATH.with_name("blind_demo.json") if blind_demo else DEMO_PATH).read_bytes()
    if json.loads(raw).get("schema_version") == 2:
        from relay.review_ui import render
        render(json.loads(raw))
        st.stop()
    run = load_run(uploaded.getvalue() if uploaded else DEMO_PATH.read_bytes())
except (OSError, ValueError, KeyError, TypeError, RecursionError):
    st.error("Upload a valid Relay run JSON file, or clear the upload to see the bundled demo.")
    st.stop()

if run.mode == "fixture":
    st.info("Simulated demo. Excerpts are fictional, responses are scripted, and usage and timing are illustrative.")
else:
    st.info("Live Claude pilot. Costs are estimates from reported token usage and standard rates.")

summaries, outcomes = compare(run, run.questions)
decision, reason = suggest(summaries, floor / 100, loss / 100)
st.subheader(decision)
st.caption(f"{reason} Pilot decision based on observed rates. Report-level confidence bounds are pending.")

st.subheader("Model comparison")
st.caption(f"{len(run.questions)} paired questions · Current model {BASELINE} · All costs in USD")
rows = []
for tier, summary in summaries.items():
    rows.append({
        "Model": tier,
        "Correct": f"{summary.correct}/{summary.total}",
        "Responses": f"{summary.answered}/{summary.total}",
        "Correct per 100": round(summary.accuracy * 100, 1),
        "Cost / 1,000 correct": summary.cost_per_1000,
        "Known spend": summary.estimated_cost,
        "p50 (ms)": summary.median_ms,
        "p95 (ms)": summary.p95_ms,
    })

st.dataframe(
    rows,
    hide_index=True,
    width="stretch",
    column_config={
        "Cost / 1,000 correct": st.column_config.NumberColumn(format="$%.3f"),
        "Known spend": st.column_config.NumberColumn(format="$%.5f"),
        "p50 (ms)": st.column_config.NumberColumn(format="%.0f"),
        "p95 (ms)": st.column_config.NumberColumn(format="%.0f"),
    },
)

st.subheader("Accuracy by question type")
step_rows = []
for step in STEPS:
    subset = [question for question in run.questions if question.steps == step]
    if subset:
        by_model, _ = compare(run, subset)
        step_rows.append({
            "Question type": step,
            "Questions": len(subset),
            **{tier: f"{row.correct}/{row.total}" for tier, row in by_model.items()},
        })
st.dataframe(step_rows, hide_index=True, width="stretch")

st.subheader("Inspect answers")
disagreements_only = st.toggle("Show scoring disagreements only", value=True)
visible = [
    question for question in run.questions
    if not disagreements_only or len({outcomes[question.id, tier][1] == "Correct" for tier in MODELS}) > 1
]
if not visible:
    st.caption("No questions match this filter.")
    st.stop()

question_by_id = {question.id: question for question in visible}
selected = st.selectbox(
    "Question", list(question_by_id), format_func=lambda key: f"{key} · {question_by_id[key].question}"
)
question = question_by_id[selected]
st.write(f"**Expected answer** {question.value} {question.unit}")
with st.expander(f"Report excerpt · {question.report_id} · {question.steps}"):
    st.text(question.excerpt)

for tier, column in zip(MODELS, st.columns(len(MODELS))):
    attempt, result = outcomes[question.id, tier]
    with column:
        st.markdown(f"**{tier} · {result}**")
        if attempt:
            st.code(attempt.error or attempt.response or "Empty response", language=None, wrap_lines=True)
            st.caption(f"{attempt.model_id} · {attempt.elapsed_ms:.0f} ms")
            if attempt.cost_usd is not None:
                st.caption(f"{attempt.input_tokens} input / {attempt.output_tokens} output tokens · ${attempt.cost_usd:.5f}")
