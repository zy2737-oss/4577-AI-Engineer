"""Read-only report for scored live comparisons."""
import streamlit as st

from .benchmark import STEPS, Run, compare, suggest, precision_tolerance, SCORING_POLICY
from .models import tiers_for


def show_scored_report(run: Run, *, published=False):
    tiers = tiers_for(run.attempts)
    reference = tiers[-1]
    if published:
        st.info("Recorded OpenAI responses on 50 source-verified FinQA test questions. Opening this benchmark makes zero API calls.")
    else:
        st.info("Recorded live comparison · scored against its original answer key.")
    floor = st.sidebar.slider("Minimum accuracy (%)", 0, 100, 90)
    loss = st.sidebar.slider("Maximum loss vs. reference (percentage points)", 0, 30, 5)

    summaries, outcomes = compare(run, run.questions)
    decision, reason = suggest(summaries, floor / 100, loss / 100)
    st.subheader(decision)
    st.caption(f"{reason} This comparison uses the observed accuracy and cost on these questions.")

    st.caption(f"Scoring policy: {SCORING_POLICY}. Half of the declared last decimal place, inclusive; exact when precision is unspecified. Historical replies were not recollected.")
    st.subheader("Model comparison")
    st.caption(f"{len(run.questions)} paired questions · Reference tier {reference} · All costs in USD")
    rows = []
    spend_label = "Estimated spend"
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

    from .economics import render as render_economics
    render_economics({tier: None if row.unknown_costs else row.estimated_cost for tier,row in summaries.items()},
                     len(run.questions), len(run.questions),
                     None if any(row.unknown_costs for row in summaries.values()) else sum(row.estimated_cost for row in summaries.values()))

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
        return

    question_by_id = {question.id: question for question in visible}
    selected = st.selectbox(
        "Question", list(question_by_id), format_func=lambda key: f"{key} · {question_by_id[key].question}"
    )
    question = question_by_id[selected]
    st.write(f"**Expected answer** {question.value} {question.unit}")
    st.caption(f"Decimal places: {question.decimals if question.decimals is not None else 'exact'} · Allowed difference: ±{precision_tolerance(question.decimals, question.unit)} {question.unit} (inclusive)")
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
