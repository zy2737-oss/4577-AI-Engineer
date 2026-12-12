# December 11 experiment results

## FinQA held-out evaluation

The run collected all 900 responses on 300 FinQA questions from 182 reports, 150 one-step and 150 multi-step. The source reports are disjoint from the development set and earlier recorded benchmark. The frozen comparison used GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra, a 90% accuracy floor, a five-percentage-point relative loss limit and the team's inclusive numeric tolerance.

After collection, 143 questions had different or unusable answers and 157 had matching answers. We reviewed every disagreement and a fixed random sample of 32 matching questions. Source-only model-assisted review produced references with quoted figures and reproducible calculations. Exceptions were inspected directly. The review did not use the FinQA key before locking. Seventeen reviewed questions did not support a unique numeric answer; a structured null response received credit, consistent with the original question-answering prompt. This source assessment is model-assisted, and its agreement with independent human reviewers has not been established.

| Model | Estimated task accuracy | 95% finite-set audit interval | Lower paired gap bound vs Astra | Estimated completed API cost on 300 questions |
| --- | ---: | ---: | ---: | ---: |
| Luna | 90.0% | 85.0–90.0% | −5.67 pp | $0.0532 |
| Sol | 92.7% | 87.7–92.7% | −1.66 pp | $0.7911 |
| Astra | 92.7% | 87.7–92.7% | Reference | $3.5333, plus uncertain retry |

One Astra call had an ambiguous earlier failed request with $0.13856 locally reserved; actual additional charges have not been reconciled. The decision report retains the unknown total rather than claiming exact cost per correct answer for Astra.

**Decision:** the reference has not established the 90% accuracy floor, and Luna's lower paired gap bound exceeds the allowed loss. The report therefore does not authorize a model switch.

### Post-lock validation

Against the bundled provisional FinQA keys, the same responses score 234/300 (78.0%), 242/300 (80.7%) and 247/300 (82.3%), respectively. Agreement with source-review verdicts on the 175 audited questions is 143/175, 138/175 and 140/175 respectively. Several questions contain missing figures or incorrect dates; other differences are precision or unit conventions. Further direct source inspection identified issues in the first review (e.g., a forecast denominator and a narrative versus table total). These differences are recorded separately and the original locked report is retained. Neither estimate establishes a production recommendation. The evaluation should be presented with both scoring approaches and their limitations.

## Private-style stress test

Twenty newly authored multi-step cases use fictional report figures and explicit precision requirements. They have calculation-backed keys established before collection. All 60 API responses were collected.

| Model | Correct | API cost | USD per 1,000 correct |
| --- | ---: | ---: | ---: |
| Luna | 18/20 | $0.001439 | $0.080 |
| Sol | 20/20 | $0.014932 | $0.747 |
| Astra | 20/20 | $0.066168 | $3.308 |

The small stress test is a separate controlled comparison, not part of the public holdout. See [questions and answer derivations](../data/finance-stress/README.md).

## Repeat testing

We tested GPT-5.6 Terra on the existing 50-question audited benchmark. Relay made 50 candidate requests and reused all 50 reference answers. The candidate answered 49/50 correctly with an estimated API cost of $0.177359 ($3.620 per 1,000 correct). Earlier model responses and reviewer work were reused. This demonstrates the repeat-testing workflow without another source-review queue.

## Open the results locally

- Evaluation → Continue a previous evaluation → 300 questions · Held-out · Decision report.
- Evaluation → Continue a previous evaluation → 20 questions · Private-style stress test · Scored report.
- FinQA benchmark → Results → Test another model → Model test (select GPT-5.6 Terra).

Select the entry marked **Published** and click **Continue evaluation**. Viewing these records works offline after installation.

The [published experiment files](../data/experiments/) include the [frozen settings](../data/experiments/holdout-plan.json), [900 holdout responses](../data/experiments/comparison-holdout.json), [source checks](../data/experiments/holdout-source-checks.json), locked review history, [decision](../data/experiments/holdout-decision.json), [post-lock validation and reconciliation notes](../data/experiments/holdout-validation.json), [stress responses with scoring inputs](../data/experiments/comparison-stress.json) and fourth-model responses. The [50-question benchmark](../data/finqa/benchmark50/) includes the earlier results and rescoring record. Exported copies omit provider request IDs. The run and review fingerprints in the published records refer to those copies. New evaluations and the local spending ledger stay in the ignored `runs/` directory.
