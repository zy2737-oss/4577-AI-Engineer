# Relay Product Brief

**Choosing a cheaper model for a recurring AI workflow, with evidence**

IEOR E4577 capstone · Haoyang (Polly) Peng, Tianhui Zeng, Zhaojie Yan, Jingrui Zhang, Zhengyuan Wu · December 12, 2026 · `main` at `5e67954`

---

## 1. Summary

Relay is a local evaluation workbench for one decision: **can a recurring AI workflow move to a cheaper model without losing more quality than we accept?** A team runs its own questions and source excerpts on three models. Reviewers check the anonymous answers against the source, so no answer key is needed. Relay then produces a frozen report with accuracy bounds, the worst-case gap to the current model, cost per correct answer and the review effort behind it.

On a 300-question held-out financial QA test, the cheapest model cost about 1.5% as much as the reference and scored 2.7 points lower. **Relay did not authorize a switch.** The reference missed the 90% floor, and the cheap model's worst-case loss (−5.67 points) exceeded the 5-point limit. Relay recommends one model per workflow; **it is not a live router.** Based on instructor feedback, the next version will run continuously: it will watch new models and prices, re-test them on already-reviewed questions, and send a weekly report (Section 7).

## 2. Problem

Teams usually pick a strong model and keep it. In our runs, the mid tier cost 22% of the reference and the cheapest 1.5%. Switching is risky: public benchmarks do not describe one team's workflow, and most teams have no answer key, so they treat the expensive model as ground truth, even though on our holdout it was wrong on about 7% of questions. Agreeing models can also share the same mistake. Enterprise model-API spending reached an estimated $8.4B by mid-2025 ([Menlo Ventures](https://menlovc.com/2025-mid-year-llm-market-update/)); we have not sized the market for workflow-level evaluation.

## 3. Users and buyer

The **user** is the AI or ML engineer who owns a recurring workflow. The **reviewer** is a domain expert, such as a financial analyst, who derives answers from the source. The **buyer** is assumed to be the VP of Engineering or platform budget owner who approves a switch. We have **not** interviewed customers for Relay, so the buyer, the willingness to pay and the acceptable review effort are untested.

## 4. Product and workflow

1. **Import** a CSV, Excel or JSON file with `report_id`, `question` and `excerpt`. Answer columns are rejected. Preview the rows, then set the accuracy floor and the maximum loss before any paid call.
2. **Run** identical prompts on GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra (the reference). Calls are saved and resumable, within a $20 local budget.
3. **Review blind.** Every disagreement goes to a queue, plus a random sample of questions where all models agree. Reviewers see the source and anonymous answers A, B and C, enter their own value and unit, preview the verdicts, save evidence, and finally lock the review.
4. **Decide.** The report shows accuracy with a 95% interval, the paired gap to the reference with a lower bound, cost per correct answer, latency and a savings scenario. Only a qualifying held-out run can recommend a switch.
5. **Use and re-test.** *Try the model* answers a new question. *Test another model* grades a new model on the existing reviewed answers (GPT-5.6 Terra: 49/50 for $0.18).

**References without a key.** The reviewer derives one value, unit and tolerance from the source, and Relay applies it to all three answers. An answer is correct within half of the last typed decimal place, inclusive (−1.6 means ±0.05), so −20.48% and −20.5% are judged alike against −20%. Percent and percentage points are separate units: a margin falling from 19.0% to 17.4% changed by −1.6 pp, a −8.4% relative change.

## 5. Evidence

All figures were recomputed from saved records in the repository, with no new API calls.

| Study | Luna | Sol | Astra (reference) | Takeaway |
| --- | ---: | ---: | ---: | --- |
| **300 held-out FinQA**, locked review | 90.0% (85.0–90.0) | 92.7% (87.7–92.7) | 92.7% (87.7–92.7) | **No switch.** Reference below the floor; Luna's gap bound −5.67 pp |
| Same 300, public key after lock | 78.0% | 80.7% | 82.3% | Scoring method shifts levels by about 10 points; the ranking holds |
| API cost for the 300 | $0.053 | $0.791 | $3.53 + unreconciled ≤ $0.14 | Luna ≈ 1.5% of Astra |
| 50-question FinQA benchmark | 48/50 | 50/50 | 50/50 | Rescored after feedback; not held-out |
| 20 fictional stress questions | 18/20 | 20/20 | 20/20 | Separate check; not customer data |

**Important caveat:** the 175 holdout references came from a **model-assisted source review** (GPT-5.6 Sol extracted quoted figures and arithmetic), not from independent human reviewers. Their agreement with humans has not been measured. We cannot claim that Luna or Sol is safe to adopt, or that these results transfer to other reports.

**Not built:** live routing, PDF ingestion, other providers, hosted deployment, measured human review agreement. All 33 automated tests pass.

## 6. Positioning

Routers choose a model **per request**. Relay answers an earlier question: **is a cheaper model good enough for this workflow, and how sure are we?**

| Product (vendor docs) | What it does | Relation to Relay |
| --- | --- | --- |
| [Amazon Bedrock Intelligent Prompt Routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html) | Per-request routing within one model family; documented limitation: no tuning on application-specific performance data | Relay supplies workflow-specific evidence |
| [Microsoft Foundry model router](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router-how-it-works), [OpenRouter Auto](https://openrouter.ai/docs/guides/routing/routers/auto-router) | Per-request routing chosen by the vendor's router | Same distinction |
| [Not Diamond](https://docs.notdiamond.ai/docs/offline-personalization) | Trains custom routers from a team's evaluation scores | Complementary: Relay's locked labels are such data |
| [Martian](https://docs.withmartian.com/) | Real-time routing with side-by-side benchmarking | Overlaps on benchmarking |

Relay differs in four ways: it works without an answer key, it audits agreement, it keeps the current model when the evidence is inconclusive, and it re-tests new models on reviewed answers. An API gateway, such as one from a cloud provider, is a component the team must still configure and maintain. Relay's goal is to take the model-selection work off the team entirely. We have not benchmarked Relay against these products.

## 7. Direction from instructor feedback

On December 12, 2026, our instructor noted a large improvement over the initial version and suggested where the value lies. Relay should be **dynamic and proactive**: a cost-optimization engine for the VP who owns the AI budget, clearly different from an API gateway the team must still build around. The sellable promise is that teams **stop tracking new models and prices themselves**: Relay handles this and sends a customizable weekly report. This is instructor feedback, not customer validation; it shapes the roadmap below.

| Capability | Status |
| --- | --- |
| Re-test a new model on already-reviewed questions, with no new review | **Built**; used once (Terra: 49/50 for $0.18) |
| Catalog of new models and current prices | Planned; prices are fixed in code today |
| Scheduled re-tests when a model or price changes | Planned; runs are started by hand today |
| Weekly customizable report (models tested, quality vs. floor, projected savings) | Planned |
| A few fresh, human-reviewed questions each cycle so references stay current | Planned |

Continuous monitoring is affordable because reviews are reused. A weekly re-test of one candidate on 50 reviewed questions would cost about $0.18, under $1 per month in API charges. The fresh-question reviews are the main recurring cost.

## 8. Business model (hypotheses)

**Community — Free.** Open-source evaluation runs locally with the customer's own API key. It includes manual model comparison and basic cost and quality analysis.

**Relay Managed — Proposed.** Charge **20% of verified net savings**, rather than a fixed monthly subscription. The planned service includes proactive model and price monitoring, automated re-evaluation, reusable judgments, customizable weekly reports and continuous quality and cost monitoring. These managed capabilities are a roadmap, not a deployed service.

The budget owner is the proposed buyer. Before billing, agree on the baseline, comparable workload, verification period and deductible costs. Production savings measurement is not built, and willingness to pay is unvalidated. No verified savings means no savings-based fee; quality thresholds remain independent of revenue.

## 9. Economics

Illustrative scenario only: a cheaper model must first qualify. At 100,000 questions per month, the recorded completed-call costs imply about **$1,178 on Astra versus $18 on Luna**, or **$1,160 in monthly API savings**. Assuming this amount qualifies as the fee base, the 20% fee is **$232**, leaving **$928 before re-test and review costs**. Actual verified net savings and the fee would depend on the agreed deductions; the Astra retry cost remains unreconciled.

Initial review labor is 175 questions × 3 minutes × $50/hour = **$437.50**. Including about $4.38 in comparison calls and $2.59 in model-assisted checks gives approximately **$444.47**, or **14.4 days** to recover at $928/month using a 30-day month. This excludes integration and ongoing review costs. Deducting the earlier illustrative quarterly re-evaluation reserve of about $147/month leaves about **$781/month** under that simplified fee scenario.

The recorded holdout did not authorize a switch. Realized savings and a savings-based fee are therefore **$0**. These scenarios are not demonstrated production savings.

## 10. Limitations and next steps

**Limitations.** Holdout references are model-assisted, and post-lock checks found at least two review errors, which remain in the locked report by design. Accuracy is 90–93% under the review and 78–82% under the public key. FinQA is public, so the models may have seen it. The scope is narrow (one task, one provider, English, no PDF), the audit sample is small (32 agreements), and one Astra cost is unreconciled.

**Next steps.** (1) Build the model-and-price catalog, scheduled re-tests and the weekly report on top of the existing re-test feature. (2) Have two team members independently review a sample of holdout references and report agreement. (3) Run one paid pilot on a team's own reports and measure reviewer minutes. (4) Test buyer and pricing hypotheses with five or more budget owners. (5) Add PDF tables and a second provider.

**Sources.** [Technical appendix](technical-appendix.md) · [Experiment results](../docs/experiment-results.md) · [Holdout plan](../data/experiments/holdout-plan.json), [decision](../data/experiments/holdout-decision.json), [validation](../data/experiments/holdout-validation.json) · [Stress test](../data/finance-stress/README.md) · [50-question benchmark](../data/finqa/benchmark50/README.md) · [Scoring policy](../docs/scoring-policy.md). Vendor pages linked above were accessed December 12, 2026.
