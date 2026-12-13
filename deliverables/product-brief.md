# Relay Product Brief

IEOR E4577 | The Omnissiah's Five | December 12, 2026

Haoyang (Polly) Peng, Tianhui Zeng, Zhaojie Yan, Jingrui Zhang, Zhengyuan Wu

## 1. Product, user and decision

Relay is a local evaluation workbench that asks whether a recurring financial-report QA workflow can move to a cheaper model without exceeding an agreed quality loss. It selects at most one model per workflow; it is not a production request router.

The user is an AI/ML engineer. A domain reviewer checks answers against report excerpts. The proposed buyer is the VP of Engineering or budget owner. Willingness to pay and acceptable review effort have not been established by customer evidence in this repository.

Before Relay, the engineer must assemble comparisons, labels and cost calculations, often treating an expensive model as correct. With Relay, the same questions go to three models, reviewers settle disagreements and audit a random sample of agreements, and a locked report shows whether the evidence supports a switch.

## 2. Workflow and implemented architecture

Import CSV, Excel or JSON questions with report excerpts; set the accuracy floor and allowed loss; collect responses; review anonymous answers; lock the report; inspect quality, cost and latency. A fresh question can be tried on a selected model. A new candidate can be tested against existing reviewed references.

```mermaid
flowchart TD
    A[Questions and report excerpts] --> B[Validated import and frozen settings]
    B --> C[Three-model runner: cache, budget, resume]
    C --> D[Saved responses and numeric normalization]
    D --> E[All disagreements plus sampled agreements]
    E --> F[Anonymous source review and locked labels]
    F --> G[Accuracy bounds, paired gap, cost and decision]
    F --> H[New candidate tested on reused references]
```

Implementation: Streamlit UI, Python evaluation modules, JSON run/review records and a local SQLite call ledger. Models receive only excerpts and questions; reference answers stay local. No PDF extraction or production gateway is implemented.

<!-- pagebreak -->

## 3. Design decisions and rejected alternatives

| Decision | Alternative considered | Reason and tradeoff |
| --- | --- | --- |
| Source-based review with agreement audits | Treat the premium model or majority vote as truth | Models can share errors. Review requires domain effort and can itself be wrong. |
| Review disagreements plus a random agreement sample | Label every question | Saves review work; weighted estimates and audit intervals express sampling uncertainty. |
| Inclusive numeric tolerance and separate units | Round each model answer before comparison | Avoids rounding-boundary misclassification; explicit precision and units remain essential. |
| Workflow-level evaluation | Build a live per-request router first | Keeps scope on evidence for a switch. Production routing and monitoring remain outside the MVP. |
| Saved results and reusable references | Repeat every call and label from scratch | Enables offline inspection and cheaper re-testing; old labels can become stale. |

These are implementation tradeoffs, not claims that competing products lack the same capabilities.

## 4. Scoring and trust

Reviewers derive a value, unit and tolerance from source figures. Numeric correctness uses absolute error less than or equal to the declared tolerance after compatible unit conversion. One decimal place implies a half-step tolerance of 0.05. A margin moving from 19.0% to 17.4% changes by -1.6 percentage points, not -1.6 percent relative change.

Every disagreement or unusable answer is reviewed. Agreements are sampled because identical answers can be wrong together. Model identities are hidden in the review UI, but available in local files, so blinding is procedural. Locking preserves judgments and their provenance; it does not certify that the judgments are true.

A formal switch requires the reference and candidate to clear the accuracy lower-bound floor, the candidate's paired gap lower bound to clear the allowed loss, and known lower cost per correct answer. Inconclusive evidence does not authorize a switch. Public FinQA exposure and review errors remain validity limits.

<!-- pagebreak -->

## 5. Recorded evidence

| Study | Luna | Sol | Astra | Interpretation |
| --- | --- | --- | --- | --- |
| 50-question benchmark | 48/50 | 50/50 | 50/50 | Post-hoc rescoring; exploratory |
| 300-question holdout, locked review | 90.0% | 92.7% | 92.7% | No switch authorized |
| Same holdout, public key after lock | 78.0% | 80.7% | 82.3% | Different reference method |
| 20 fictional stress questions | 18/20 | 20/20 | 20/20 | Separate controlled pilot |

The holdout contains 900 recorded responses across 182 reports. All 143 disagreements and 32 of 157 agreements were reviewed. The resulting 175 references were model-assisted source checks, not validated independent human consensus. Known review errors and scoring differences are retained in the evidence record.

The locked accuracy intervals are 85.0–90.0% for Luna and 87.7–92.7% for Sol and Astra. Astra's lower bound fails the 90% floor. Luna's paired gap lower bound is -5.67 percentage points, below the -5-point limit. The point estimate alone is insufficient to recommend switching.

Completed-call metered costs on the holdout were approximately $0.0532, $0.7911 and $3.5333. Astra also has an unreconciled retry reservation of $0.13856; this is not a verified invoice or guaranteed upper bound. Its total cost and cost per correct answer remain unknown. Source-review costs also include an unresolved call.

Repeat testing was demonstrated with GPT-5.6 Terra: 49/50 correct on the existing audited benchmark references, with estimated API cost $0.17736. This demonstrates reuse, not a new independent holdout.

## 6. Current scope and roadmap

Built: structured imports, three-model collection, cache/resume, local budget ledger, anonymous review and audit sampling, locked decisions, savings scenarios, fresh-question trials, repeat testing and offline published reports.

Planned: model/price monitoring, scheduled re-tests, customizable weekly reports, cross-provider support and production savings verification. New human-reviewed questions are needed to keep references current. Neither continuous monitoring nor a hosted managed service is deployed.

<!-- pagebreak -->

## 7. Business model and economics

**Community — Free:** open-source local evaluation, bring-your-own API key, manual model comparison and basic cost/quality analysis.

**Relay Managed — Proposed:** charge **20% of verified net savings**, with proactive model/price monitoring, automated re-evaluation, reusable judgments and customizable weekly reports. This is an unvalidated commercial hypothesis. Agree on the baseline, comparable workload, verification period and deductible costs before billing. No verified savings means no savings-based fee; quality thresholds must remain independent of revenue.

Illustrative qualifying switch at 100,000 questions/month: completed-call costs imply about $1,178 for Astra versus $18 for Luna, or $1,160 in monthly API savings. If that amount qualifies as the fee base, 20% is $232, leaving **$928 before re-test and review costs**. Actual net savings and fees depend on agreed deductions and reconciled costs.

Initial review labor is 175 × 3 minutes × $50/hour = $437.50. Adding about $4.38 in comparison calls and $2.59 in source checks gives a known-cost illustration of $444.47, excluding unresolved charges. At $928/month and 30 days/month, the illustrative payback is 14.4 days. Integration, ongoing review and error costs are excluded. The recorded holdout authorized no switch; no realized production saving or earned fee has been demonstrated.

## 8. Limits and next steps

The task is narrow: English financial excerpts, one provider and small audit/stress samples. Public questions may have appeared in training. Intervals do not account for reference-label error. Human agreement and actual reviewer minutes remain unmeasured.

Next: independently audit a sample of references, reconcile unknown charges, run a private-workflow pilot, measure review effort, and interview an engineer and budget owner before validating pricing. Build proactive monitoring only with clear quality and cost controls.

## Sources

[Technical appendix](technical-appendix.md), [experiment report](../docs/experiment-results.md), [locked decision](../data/experiments/holdout-decision.json), [post-lock validation](../data/experiments/holdout-validation.json), [stress-set documentation](../data/finance-stress/README.md), [scoring policy](../docs/scoring-policy.md), and the implementation in [relay](../relay/). Recorded model identifiers and rates describe these saved experiments, not a fresh provider-catalog verification.
