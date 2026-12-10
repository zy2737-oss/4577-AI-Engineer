"""Scenario arithmetic for review investment and recurring API savings."""
import math


def calculate(costs, total_questions, reviewed, volume, minutes, hourly_rate, repeat_months, evaluation_cost, repeat_api_cost=None):
    values = [total_questions,reviewed,volume,minutes,hourly_rate,repeat_months,*costs.values()]
    if any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('Economics inputs must be finite, nonnegative numbers.')
    if total_questions <= 0 or repeat_months <= 0:
        raise ValueError('Question count and reassessment interval must be positive.')
    if evaluation_cost is not None and (not math.isfinite(evaluation_cost) or evaluation_cost < 0):
        raise ValueError('Evaluation cost must be nonnegative.')
    repeat_api_cost = sum(costs.values()) if repeat_api_cost is None else repeat_api_cost
    if not math.isfinite(repeat_api_cost) or repeat_api_cost < 0:
        raise ValueError('Repeated evaluation API cost must be nonnegative.')
    labor = reviewed*minutes/60*hourly_rate
    investment = evaluation_cost+labor if evaluation_cost is not None else None
    baseline = next(reversed(costs))
    baseline_monthly = costs[baseline]/total_questions*volume
    rows=[]
    for tier,cost in costs.items():
        monthly=cost/total_questions*volume
        gross=baseline_monthly-monthly
        net=gross-(repeat_api_cost+labor)/repeat_months
        rows.append(dict(model=tier,monthly_api_cost=monthly,monthly_gross_savings=gross,
                         monthly_savings_after_review_reserve=net,
                         payback_months=investment/gross if investment is not None and gross>0 else None))
    return dict(reference=baseline,review_labor_cost=labor,evaluation_api_cost=evaluation_cost,
                initial_investment=investment,repeat_months=repeat_months,repeat_evaluation_api_cost=repeat_api_cost,rows=rows)


def render(costs, total, reviewed, evaluation_cost):
    import json
    import streamlit as st
    with st.expander('Savings and review payback'):
        st.caption('Scenario estimate using recorded average spend per question, not cost per correct answer. Savings do not establish model quality.')
        if any(v is None for v in costs.values()):
            st.info('Reconcile unknown API charges before estimating savings.')
            return
        a,b=st.columns(2)
        volume=a.number_input('Questions per month',min_value=0,value=100000,step=1000)
        minutes=b.number_input('Average review minutes per question',min_value=0.0,value=3.0,step=.5)
        hourly=a.number_input('Reviewer hourly cost (USD)',min_value=0.0,value=50.0,step=5.0)
        repeat=b.number_input('Repeat evaluation every N months',min_value=1,value=3)
        review_count=a.number_input('Questions reviewed per evaluation',min_value=0,value=int(reviewed))
        repeat_api=b.number_input('API cost of each future evaluation (USD)',min_value=0.0,value=float(sum(costs.values())),step=.01)
        result=calculate(costs,total,review_count,volume,minutes,hourly,repeat,evaluation_cost,repeat_api)
        st.write(f"Estimated review labor: ${result['review_labor_cost']:.2f}")
        if result['initial_investment'] is not None:
            st.write(f"Initial evaluation investment: ${result['initial_investment']:.2f}")
        else:
            st.info('Initial evaluation spend is unknown; payback is unavailable.')
        display = [{"Model":r["model"], "Monthly API cost (USD)":r["monthly_api_cost"],
                    "Monthly gross savings (USD)":r["monthly_gross_savings"],
                    "Monthly savings after review reserve (USD)":r["monthly_savings_after_review_reserve"],
                    "Initial payback (months)":r["payback_months"]} for r in result['rows']]
        st.dataframe(display,hide_index=True,column_config={
            name: st.column_config.NumberColumn(format="$%.2f") for name in display[0] if name.endswith("(USD)")})
        st.caption('Payback = initial evaluation investment / positive monthly API savings. No positive savings means no payback. Recurring net savings reserve future evaluation API cost plus the same review labor per reassessment interval. Future API cost defaults to a fresh full comparison, even if the current run reused cached replies. Assumes the same workload, prices and review effort; excludes integration costs, subscriptions and error-related business costs. Review time is user-entered, not measured.')
        result['assumptions']=dict(monthly_volume=volume,minutes_per_review=minutes,hourly_cost=hourly,
                                   reviewed=review_count,benchmark_questions=total)
        st.download_button('Export savings scenario',json.dumps(result,indent=2),'savings-scenario.json',mime='application/json')
