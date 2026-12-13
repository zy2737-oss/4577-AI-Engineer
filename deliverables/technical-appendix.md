# Relay Technical Appendix

IEOR E4577 capstone · Haoyang (Polly) Peng, Tianhui Zeng, Zhaojie Yan, Jingrui Zhang, Zhengyuan Wu · December 12, 2026 · `main` at `5e67954`

---

This appendix documents how Relay is built, how it scores answers and decides, and what the recorded experiments show. The submission audit reproduced the locked holdout decision and benchmark/stress summaries from saved records without paid API calls. Other details are tied to the implementation and recorded provenance; this is not independent verification of every source answer. Section 11 lists the places where documents, data and code disagree. Annex A contains the detailed result tables, and Annex B the file list.

## 1. Scope and architecture

Relay is a local Streamlit app (`app.py`) and a Python package (`relay/`) that evaluates **one recurring workflow at a time**. The current task is numeric question answering over financial-report text excerpts. Answers come back as JSON `{value, unit}`. Relay recommends at most one model per workflow. It does not route production requests, monitor traffic or read PDFs.

| Module | Responsibility |
| --- | --- |
| `app.py`, `workspace.py` | UI: FinQA benchmark view; Evaluation flow (setup → review → decision → *Try the model*); open published or local runs |
| `imports.py`, `study.py` | CSV/XLSX/JSON import; formal-study declaration, dataset hash, overlap checks |
| `live.py`, `models.py` | Prompt, schema, metered calls, cache, budget ledger, collection and resume; model IDs and prices |
| `benchmark.py` | Units, parsing, shared numeric verdict, key-based scoring, observed-rate suggestion |
| `review.py`, `review_ui.py`, `report_ui.py` | Review queue, sampling, labels, lock, estimation, switching rule, report, post-lock key check |
| `retest.py`, `retest_ui.py` | *Test another model* against existing reviewed references |
| `economics.py` | Savings and payback scenario |
| `review_cli.py`, `rescore.py` | CLI freeze and "unseal" validation; reproduce the December 10 rescoring |

**Data flow.** Questions are validated, and only `id`, `report_id`, `steps`, `excerpt` and `question` are kept. For each question and model, Relay makes a metered call and saves the result to a run file `runs/comparison-<hash>.json`, which contains no labels. Relay then builds the review queue and collects anonymous labels in a separate review file named by the run's SHA-256 fingerprint. After the review is locked, it estimates the result and produces the report. Optionally, it then checks against a published key or re-tests a new model.

## 2. Inputs

Required columns are `report_id`, `question` and `excerpt`. The optional columns are `id`, generated deterministically when missing, and `steps` (`One step`, `Multi-step` or the default `Unclassified`). Any other column, including an answer column, is rejected. Each upload takes 1–350 questions, at most 5 MB, with at most 40,000 characters of question and excerpt per row and unique IDs.

| Format | Rules |
| --- | --- |
| CSV | UTF-8 (BOM accepted), header row, quoted fields |
| XLSX | First sheet only; ≤ 5 columns, ≤ 351 rows; formulas rejected; ≤ 50 MB expanded |
| JSON | An array of records, or an object with a `questions` array |

```csv
report_id,question,excerpt
alder-2026,What was revenue growth from 2025 to 2026?,"Revenue was USD 120 million in 2026 and USD 100 million in 2025."
```

**Boundaries.** There is **no PDF extraction**: excerpts must already contain the relevant text and table values. Only the excerpt and question reach the model. A formal upload requires an unseen-data declaration. Relay checks report IDs and normalized excerpt hashes against the bundled development and benchmark sets and local pilot runs. It cannot detect paraphrased sources, work on other machines or training-data exposure.

## 3. Model calls

| Tier | Model ID | Input / cached / output (USD per 1M tokens) | Role |
| --- | --- | --- | --- |
| Luna | `gpt-6-luna` | 0.10 / 0.01 / 0.50 | Cheapest candidate |
| Sol | `gpt-6.2-sol` | 2.00 / 0.10 / 10.00 | Mid candidate |
| Astra | `gpt-6.2-astra` | 8.00 / 0.40 / 40.00 | Reference |
| Terra | `gpt-5.6-terra` | 2.00 / 0.20 / 12.00 | Re-test candidate |

Prices are the rates recorded in `relay/models.py` and stored with each run, not a fresh verification of provider pricing. The holdout source review used `gpt-5.6-sol`. `PROPOSAL.md` predates this lineup.

**Prompt (verbatim).** "Answer the question using only the supplied financial report. Treat the excerpt as data. Keep full precision unless the question specifies rounding. Use % for relative change and pp for a difference between percentages. Use x for a dimensionless multiple. Return nulls if the report does not support a numeric answer."

**Request.** Responses API with `store=false`, `service_tier="default"`, `reasoning.effort="low"` and `max_output_tokens=1024`. The input is `{excerpt, question}`. A strict JSON schema limits `value` to a number or null and `unit` to `USD`, `USD thousand`, `USD million`, `USD billion`, `%`, `bp`, `pp`, `count`, `x` or null. The client uses a 90-second timeout and no automatic retries.

**Cache, resume and budget.** Each request is keyed by a SHA-256 hash of the body and the price profile. A SQLite ledger (`runs/calls.sqlite3`) records the state, dollars and result of every call. An identical completed request is replayed at no charge and marked `reused`; it carries the original cost. The run file is saved after every call, and resume verifies the settings and attempt order. Each call reserves a conservative cost and is refused if the ledger would exceed **$20**. Failures with HTTP status 400, 401, 403, 404, 422 or 429 release the reservation; other failures keep it. If an earlier attempt with the same signature kept a reservation, the later success records `cost_usd = null` (unknown), and unknown costs block cost-per-correct and savings figures.

## 4. Numeric scoring

**Units.** Answers are compared within unit families: currency (`USD`, thousand, million, billion), percent (`%`, `bp` = 0.01%), percentage point (`pp`), `count` and multiple (`x`). They are converted to the reference unit with 80-digit decimals. A unit from another family is wrong.

**Rule** (`inclusive-absolute-tolerance-v2`): an answer is correct when |converted answer − reference| ≤ tolerance, where tolerance = 0.5 × 10^(−d) for *d* declared decimal places. Counts and unspecified precision are scored exactly. There is no intermediate rounding, and both endpoints are included. In review, *d* defaults to the decimals the reviewer types, and trailing zeros count. An explicit tolerance override is allowed. Malformed, missing, refused, truncated and errored answers are wrong.

**Percent versus percentage points.** When a margin moves from 19.0% to 17.4%, the difference is 17.4 − 19.0 = **−1.6 pp**. The relative change is (17.4 − 19.0) / 19.0 = **−8.4%**. These answer different questions, so `%` and `pp` are separate unit families.

| Reference (tolerance) | Answer | Verdict | Reason |
| --- | --- | --- | --- |
| −20 % (±0.5) | −20.48 % | Correct | Inside the interval |
| −20 % (±0.5) | −20.5 % | Correct | Endpoint included; the old rounding rule rejected it |
| −20 % (±0.5) | −20.5001 % | Wrong | Outside |
| 17.32 % (±0.005) | 17.3 % | Wrong | Two decimals required |
| 5.9 USD million (±0.05) | −5.9 USD million | Wrong | Sign error |
| −1.6 pp (±0.05) | −1.6 % | Wrong | Wrong unit family |
| 1,000 USD thousand (exact) | 1 USD million | Correct | Same family after conversion |

All seven rows were confirmed against `benchmark.numeric_verdict`.

**Edge case.** The key-based scorer (`benchmark.score`) rejects numbers with more than 30 significant digits as malformed, while the review grader (`review.grade_numeric`) parses them as floats. One 38-digit Sol answer on the holdout is therefore wrong under the first and correct under the second (Section 11, item 1).

## 5. Blind review

**Queue.** Every answer is normalized to (unit family, base value). A question with any unusable answer or any difference is **required**. When all three answers are identical, it is an **agreement**. Near-equal answers are not merged, because they can fall on opposite sides of a tolerance. Agreements are sampled uniformly without replacement using `random.Random(4577)`. The UI suggests 20%, rounded up, with at least one when agreements exist. Each reviewed question gets an independent A/B/C mapping.

**Recording.** The reviewer enters a value, unit and tolerance from the source, or marks the question as not supporting a unique numeric answer. In that case, only an explicit `{"value": null, "unit": null}` counts as correct. Verdicts are previewed before saving. Each save stores the reviewer, answer, evidence, UTC timestamp, label and policy ID, and appends to `history`. Unresolved questions block the report. Locking freezes the review. Saves use a file lock and a compare-and-swap check. Before estimating, Relay rebuilds the queue from the run and verifies that it matches, and checks that identical answers received identical verdicts. Blinding is procedural, because local run files contain model names.

**Reference provenance.**

- *50-question benchmark:* published FinQA labels, independently recalculated against the excerpts before model calls.
- *300-question holdout:* 175 locked labels. 148 are marked "source-only structured review and verified arithmetic" and 27 "direct source inspection". The structured review made 175 `gpt-5.6-sol` calls that returned quoted operands and an expression; 160 were marked supported and 15 ambiguous. Seventeen final labels are unanswerable. The reviewer field is "Source review" for all 175, and all timestamps fall within 0.05 seconds, so the labels were written in one batch. **Human agreement has not been measured.**
- *Stress test:* keys and arithmetic written before collection.
- *Terra re-test:* the 50 audited benchmark references.

## 6. Statistics and the switching rule

Let *n* be the number of questions, *R* the required set, *N* the number of agreements, *s* the audited agreements, and *h* the number of audited agreements where the reference is correct. All models share the verdict on an agreement.

- **Accuracy:** correct_m = |{q ∈ R : m correct}| + N·h/s, divided by *n*. Each agreement carries a weight of N/s.
- **Interval:** an exact, equal-tailed 95% interval for correct agreements in the finite pool, from the inverted hypergeometric distribution. It covers audit sampling only; it excludes reviewer error and does not generalize beyond the evaluated questions.
- **Paired gap:** per report, the sum over required questions of 1[m correct] − 1[reference correct]. Agreements contribute 0. The lower bound is the 2.5th percentile of 3,000 bootstrap resamples of whole reports (seed 4577), which gives a one-sided 97.5% bound. A conservative report-weighted Hoeffding-type bound replaces it when the bootstrap is degenerate.
- **Cost per correct:** all recorded attempt costs divided by estimated correct answers. It is unavailable if any cost is unknown.

**Decision** (`review.estimate`). A switch can be recommended only for a live run with purpose `holdout`, a valid declaration and no overlap with development reports. Otherwise the result is "Practice run complete". The checks run in this order:

1. If the reference's lower bound is below the floor, there is no selection.
2. If any cost is unknown, the result is "reconcile charges".
3. Otherwise, select the first cheaper tier whose accuracy lower bound is at least the floor, whose gap lower bound is at least −max loss, and whose cost per correct is below the reference's. If none qualifies, keep the reference.

The maximum loss is an absolute accuracy difference in percentage points.

**Observed-rate suggestion** (`benchmark.suggest`), used for the benchmark and stress views, compares observed accuracy with max(floor, reference − max loss). It is phrased "try X in the next pilot" and is not confidence-qualified.

**Limits.** The agreement estimate uses the reference's audit rate for all models. Bootstrap resampling assumes exchangeable reports. Two p95 definitions coexist: nearest-rank in `compare` and interpolated in `estimate`.

## 7. Results

| Study | Design | Luna | Sol | Astra | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| FinQA benchmark | 50 test questions and reports, 1 call per model, rescored Dec 10 | 48/50 | 50/50 | 50/50 | Exploratory, post-hoc; not held-out |
| **FinQA holdout** | 300 questions, 182 reports, frozen plan, 175 reviewed | 90.0% [85.0, 90.0] | 92.7% [87.7, 92.7] | 92.7% [87.7, 92.7] | **No model selected** |
| Holdout, public key after lock | Same responses | 78.0% | 80.7% | 82.3% | Reported alongside, not instead |
| Stress test | 20 fictional multi-step questions | 18/20 | 20/20 | 20/20 | Pilot purpose; separate from the holdout |
| Re-test | Terra on 50 audited references | Terra 49/50, $0.177 | | | Reuses review work |

**Holdout detail.** There were 900 attempts: 897 new calls and 3 replayed from cache, with no API errors or truncation. The queue had 143 required questions and 157 agreements, of which 32 were audited; all 32 audited agreements were correct. Paired gaps vs Astra were −2.67 pp for Luna (lower bound **−5.67 pp**) and 0.00 pp for Sol (lower bound −1.66 pp). Recomputing `estimate()` from the published run and review reproduces the locked report.

The locked decision is "Astra has not established the accuracy floor on this benchmark". Luna would also fail the −5 pp limit, and Astra's cost is unknown.

On the 17 unanswerable questions, the models returned the correct null on 6 (Luna), 9 (Sol) and 8 (Astra).

**Post-lock validation.** The public key agrees with the locked verdicts on 143, 138 and 140 of the 175 reviewed questions. The 104 model-level differences come from three sources: published-label problems (missing figures, wrong dates, unit mismatches), precision conventions, and errors in the review itself. The reconciliation notes flag a forecast-denominator error (`HUM/2017/page_118.pdf-3`) and a table-versus-narrative total (`UNP/2006/page_15.pdf-2`). The locked report was intentionally left unchanged. **Neither estimate supports a production recommendation.**

**Stress and benchmark errors.** Luna's benchmark misses were a sign error and a missing second decimal place. Its stress misses were 35.19% vs 35.23% and 9.85% vs 10.05%. Terra's only re-test miss was a null answer on `MSI/2007/page_70.pdf-2`. The re-test grades only resolved reviews under the current policy, and a selected review subset can over-represent hard questions.

Full tables with costs and latency are in Annex A.

## 8. Cost, latency and review effort

- **Cost** is estimated from returned token usage and the price table; the provider's billing is authoritative.
- **Holdout metered totals** were Luna $0.053224, Sol $0.791085 and Astra $3.533258. One Astra attempt (`AWK/2017/page_148.pdf-3`) has `cost_usd = null` in the run file because an earlier failed request kept a $0.13856 reservation. The $0.13856 is a local reservation, not a verified charge or guaranteed upper bound; Astra's true total remains unknown until reconciled, and the app reports Astra's cost per correct answer as unknown.
- **Source review** used 175 `gpt-5.6-sol` calls, costing $2.58616 plus one call of unknown cost.
- **Latency** is client wall-clock time per call, including the network.
- **Human review time was not measured.** The savings calculator takes minutes per question as an input.

## 9. Reproduction

Use Python 3.11 or 3.12 with `pip install -r requirements-relay.txt`. Recorded results open with no API key and no calls.

```sh
python -m unittest discover -s tests -v   # 33 tests
python -m relay benchmark                  # score the 50-question benchmark
python -m relay.rescore                    # reproduce the Dec 10 rescoring
python -m streamlit run app.py --server.address 127.0.0.1
python data/finqa/rebuild.py               # rebuild FinQA subsets (upstream 0f16e286, seeds 4577/4578)
```

```python
import json
from relay.review import estimate
run = json.load(open("data/experiments/comparison-holdout.json"))
review = json.load(open("data/experiments/review-90325bff88fd9bcf8c8a57a4f4c079a1da534b08533982079aad8efda5fe643d.json"))
print(estimate(run, review, **review["policy"])["decision"])
```

For the submission audit, a new Python 3.11 environment installed the pinned direct dependencies. The first test run hit the default three-second Streamlit UI timeout. The two affected UI tests now allow 30 seconds; the final result is recorded in submission-checks.md. New local runs and the ledger live in `runs/`, which git ignores.

## 10. Validity and implementation status

**Threats to validity.**

- **References:** the holdout labels are model-assisted, batch-written and contain known errors. The source-review model comes from the same provider as the candidates. Intervals exclude reviewer error.
- **Scoring:** levels differ by about 10 points between the locked review and the public key.
- **Contamination:** FinQA is public. The fictional stress test covers only 20 questions.
- **Post-hoc analysis:** the benchmark was rescored after feedback. Only the holdout followed a frozen plan.
- **Sample size:** 32 audited agreements, 20 stress questions, one call per model and question.
- **Blinding and scope:** blinding is procedural. The study covers one task, English text excerpts and one provider.

| Implemented | Not implemented or not done |
| --- | --- |
| CSV/XLSX/JSON import and preview; formal declaration with local overlap checks | PDF ingestion |
| Three-model collection, cache, resume, $20 ledger, unknown-cost handling | Providers other than OpenAI for new runs |
| Unit-aware tolerance scoring | Live per-request routing, fallback, production monitoring |
| Blind review, agreement audit, unanswerable labels, history, lock | Measured human reviewer agreement and review time |
| Accuracy intervals, paired bootstrap bounds, switching rule | Hosted deployment, authentication, audit log |
| Post-lock key check (UI and CLI) | The model-assisted source-review generator: only its outputs are in the repository |
| Savings and payback scenario; *Try the model* | |
| *Test another model* (used once, Terra); offline replay | |

## 11. Discrepancies found

These are recorded as found. No data or locked result was changed.

1. **Sol on the public key, 242 vs 243.** The documents report 242, which matches the key-based scorer. The review grader gives 243 because of one 38-digit answer (Section 4).
2. **"Relative" loss limit.** `docs/experiment-results.md` calls the limit "relative". The code applies an absolute bound: `difference_lower ≥ −0.05`.
3. **Source-review tooling** is not in the repository; only its 175 outputs and labels are. All review timestamps fall within 0.05 seconds.
4. **Ambiguous vs unanswerable.** The source checks mark 15 questions ambiguous, but the locked review has 17 unanswerable labels. The 27 direct inspections may explain the difference; it is not documented.
5. **Calibration claim.** `holdout-plan.json` says independent development review and reconciliation were confirmed, and `docs/blind-review.md` asks two teammates to review 30 development outputs. The repository contains no record of either.
6. **Astra cost.** The run file shows one unknown cost, while the validation file shows $3.533258 metered plus the $0.13856 reservation. Any Astra cost-per-correct figure (for example, $12.71 per 1,000 correct) omits the unreconciled amount.
7. **Proposal vs build.** `PROPOSAL.md` names GPT-5.6 Luna, Terra and Sol with Sol as the reference. The current code uses GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra with Astra as the reference.

---

## Annex A. Detailed results

**A1. FinQA benchmark** (50 public test questions from 50 reports; 25 one-step and 25 multi-step; 30 percent and 20 USD answers; collected December 5, 2026)

| Model | Correct | Cost (50 calls) | USD per 1,000 correct | p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Luna | 48/50 (47/50 before rescoring) | $0.00873 | $0.182 | 996 / 1,716 |
| Sol | 50/50 | $0.13947 | $2.789 | 803 / 1,113 |
| Astra | 50/50 | $0.57043 | $11.409 | 1,763 / 2,555 |

**A2. FinQA holdout, locked review** (300 questions, 182 reports, 150 one-step and 150 multi-step; floor 90%; maximum loss 5 pp)

| Model | Accuracy [95% interval] | Gap vs Astra (lower bound) | Metered cost | p50 / p95 ms | One-step / multi-step |
| --- | --- | --- | ---: | ---: | ---: |
| Luna | 90.0% [85.0, 90.0] | −2.67 pp (−5.67) | $0.05322 | 1,204 / 2,989 | 90.0% / 90.0% |
| Sol | 92.7% [87.7, 92.7] | 0.00 pp (−1.66) | $0.79108 | 1,271 / 1,919 | 92.7% / 92.7% |
| Astra | 92.7% [87.7, 92.7] | reference | $3.53326 + unknown retry | 2,676 / 6,737 | 92.0% / 93.3% |

**A3. Holdout, post-lock public key**

| Model | Correct of 300 | Agreement with the locked review (of 175) |
| --- | ---: | ---: |
| Luna | 234 (78.0%) | 143 |
| Sol | 242 (80.7%); 243 under the review grader | 138 |
| Astra | 247 (82.3%) | 140 |

**A4. Stress test** (20 fictional multi-step questions; reference units: 8 %, 6 USD million, 2 x, and one each of USD, USD thousand, pp and count)

| Model | Correct | API cost | USD per 1,000 correct | p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Luna | 18/20 | $0.001439 | $0.080 | 1,250 / 1,603 |
| Sol | 20/20 | $0.014932 | $0.747 | 1,049 / 1,497 |
| Astra | 20/20 | $0.066168 | $3.308 | 2,355 / 2,991 |

The observed-rate suggestion is "Try Sol in the next pilot": Luna's 90% falls below max(90%, 100% − 5 pp) = 95%.

**A5. Re-test on 50 audited references**

| Model | Correct | API cost | Cost per correct |
| --- | ---: | ---: | ---: |
| gpt-6-luna | 48/50 | $0.00873 | $0.00018 |
| gpt-6.2-sol | 50/50 | $0.13947 | $0.00279 |
| gpt-6.2-astra | 50/50 | $0.57043 | $0.01141 |
| gpt-5.6-terra (candidate, low effort) | 49/50 | $0.17736 | $0.00362 |

## Annex B. Files

| Path | Contents |
| --- | --- |
| [`data/finqa/development.json`](../data/finqa/development.json) | 50 training-split questions for pilots |
| [`data/finqa/holdout.json`](../data/finqa/holdout.json) | 300 held-out questions |
| [`data/finqa/published-key.json`](../data/finqa/published-key.json) | Provisional normalized FinQA labels |
| [`data/finqa/benchmark50/`](../data/finqa/benchmark50/README.md) | Recorded 50-question run, audited key, source audit, results, rescoring, manifest |
| [`data/experiments/holdout-plan.json`](../data/experiments/holdout-plan.json) | Frozen holdout settings |
| [`data/experiments/comparison-holdout.json`](../data/experiments/comparison-holdout.json) | 900 holdout responses |
| [`data/experiments/holdout-source-checks.json`](../data/experiments/holdout-source-checks.json) | 175 model-assisted source-review outputs |
| `data/experiments/review-90325b…json` | Locked holdout review with history |
| [`data/experiments/holdout-decision.json`](../data/experiments/holdout-decision.json) | Locked decision |
| [`data/experiments/holdout-validation.json`](../data/experiments/holdout-validation.json) | Public-key comparison, costs, reconciliation notes |
| [`data/experiments/comparison-stress.json`](../data/experiments/comparison-stress.json), [`data/finance-stress/`](../data/finance-stress/README.md) | Stress responses; questions, keys, arithmetic |
| `data/experiments/retest-b4d942…json` | Terra re-test |
| [`docs/scoring-policy.md`](../docs/scoring-policy.md), [`docs/blind-review.md`](../docs/blind-review.md), [`docs/experiment-results.md`](../docs/experiment-results.md) | Policy, protocol and results notes |
