"""Start with python -m streamlit run app.py."""
from pathlib import Path
import json
import streamlit as st
from relay.benchmark import STEPS, compare, load_run, suggest
from relay.models import tiers_for
from relay.review_ui import render
from relay.workspace import setup, fresh_question
from relay.live import RUNS

DEMO_PATH = Path(__file__).parent / "relay" / "demo.json"
st.set_page_config(page_title="Relay | Model evaluation", layout="wide")
st.title("Relay")
st.write("Which model can answer your financial-report questions at the lowest cost per correct answer?")
mode = st.sidebar.radio("Workspace", ["Free demo", "OpenAI comparison", "Saved comparison", "Try a new question"])
try:
    if mode == "Try a new question":
        fresh_question()
        st.stop()
    if mode == "OpenAI comparison":
        render(setup())
        st.stop()
    if mode == "Free demo":
        preview = st.sidebar.radio("Demo view", ["Review anonymous answers", "See a finished example"])
        raw = (DEMO_PATH.with_name("blind_demo.json") if preview.startswith("Review") else DEMO_PATH).read_bytes()
    else:
        uploaded = st.file_uploader("Open a saved Relay run", type=["json"])
        files = sorted(RUNS.glob("comparison-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if uploaded:
            raw = uploaded.getvalue()
        elif files:
            saved = st.selectbox("Saved on this computer", files, format_func=lambda p:p.stem)
            raw = saved.read_bytes()
        else:
            st.info("Start a comparison or open a previously exported run.")
            st.stop()
    if json.loads(raw).get("schema_version") == 2:
        render(json.loads(raw))
        st.stop()
    run = load_run(raw)
    tiers = tiers_for(run.attempts)
    reference = tiers[-1]
except (OSError, ValueError, RuntimeError, KeyError, TypeError, RecursionError) as exc:
    st.error(str(exc))
    st.stop()
floor = st.sidebar.slider("Minimum accuracy (%)", 0, 100, 90)
loss = st.sidebar.slider("Maximum loss vs. reference (percentage points)", 0, 30, 5)

if run.mode == "fixture":
    st.info("Free offline demo. Budget, Standard and Premium are example tiers. Responses, costs and times are simulated. "
            "Choose OpenAI comparison in the sidebar to test Luna, Terra and Sol.")
else:
    st.info("Saved live comparison. Costs are estimates from reported token usage and standard rates.")

summaries, outcomes = compare(run, run.questions)
decision, reason = suggest(summaries, floor / 100, loss / 100)
if run.mode == "fixture":
    st.subheader("Example decision")
    st.write(decision)
    st.caption(reason)
else:
    st.subheader(decision)
    st.caption(f"{reason} Pilot decision based on observed rates. Report-level confidence bounds are pending.")

st.subheader("Model comparison")
st.caption(f"{len(run.questions)} paired questions · Reference tier {reference} · All costs in USD")
rows = []
spend_label = "Simulated cost" if run.mode == "fixture" else "Known spend"
for tier, summary in summaries.items():
    rows.append({
        "Model": tier,
        "Correct": f"{summary.correct}/{summary.total}",
        "Responses": f"{summary.answered}/{summary.total}",
        "Correct per 100": round(summary.accuracy * 100, 1),
        "Cost / 1,000 correct": summary.cost_per_1000,
        spend_label: summary.estimated_cost,
        "p50 (ms)": summary.median_ms,
        "p95 (ms)": summary.p95_ms,
    })

st.dataframe(
    rows,
    hide_index=True,
    width="stretch",
    column_config={
        "Cost / 1,000 correct": st.column_config.NumberColumn(format="$%.3f"),
        spend_label: st.column_config.NumberColumn(format="$%.5f"),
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
    if not disagreements_only or len({outcomes[question.id, tier][1] == "Correct" for tier in tiers}) > 1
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

for tier, column in zip(tiers, st.columns(len(tiers))):
    attempt, result = outcomes[question.id, tier]
    with column:
        st.markdown(f"**{tier} · {result}**")
        if attempt:
            st.code(attempt.error or attempt.response or "Empty response", language=None, wrap_lines=True)
            st.caption(f"{attempt.model_id} · {attempt.elapsed_ms:.0f} ms")
            if attempt.cost_usd is not None:
                st.caption(f"{attempt.input_tokens} input / {attempt.output_tokens} output tokens · ${attempt.cost_usd:.5f}")
