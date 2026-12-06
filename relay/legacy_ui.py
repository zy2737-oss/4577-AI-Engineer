"""Read-only report for version 1 live exports."""
import streamlit as st

import json

from .benchmark import STEPS, compare, load_run, suggest
from .models import tiers_for


def show_legacy_report(raw):
    run = load_run(json.dumps(raw))
    tiers = tiers_for(run.attempts)
    reference = tiers[-1]
    st.info("Earlier report · scored against its original answer key.")
    floor = st.slider("Minimum accuracy (%)", 0, 100, 90)
    loss = st.slider("Maximum loss vs. reference (percentage points)", 0, 30, 5)

    summaries, outcomes = compare(run, run.questions)
    decision, reason = suggest(summaries, floor / 100, loss / 100)
    st.subheader(decision)
    st.caption(reason)

    st.subheader("Model comparison")
    st.caption(f"{len(run.questions)} paired questions · Reference tier {reference} · All costs in USD")
    rows = []
    spend_label = "Known spend"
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
