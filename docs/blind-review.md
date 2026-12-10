# Review protocol

An engineer picks a recurring task and sets a quality floor and maximum loss against the premium reference before collection. A reviewer sees source material and anonymous A/B/C answers. A buyer gets a frozen report showing the cost and quality of a switch. Open-source teams can run the whole evaluation locally using their own provider account.

1. Normalize numeric answers into compatible units (including currency scales), preserving the distinction between a percent change and a percentage-point difference. Unparseable, missing or unequal answers go to mandatory review. Exact agreement is used to form the queue. A reviewer uses the shared inclusive absolute-tolerance rule in their chosen unit. The default is half the last decimal place typed; trailing zeros matter. The reviewer can explicitly override it. See [scoring policy](scoring-policy.md). Counts require exact integers.
2. Sample matching answers uniformly without replacement with seed 4577. The initial suggestion is 20%, rounded up; a nonempty agreement group needs at least one audited question. Freeze the queue and the thresholds. Different answers may both be wrong, and identical answers may share an error.
3. Derive one value, unit and tolerance from the source. Inspect the anonymous verdict preview before saving. Record the evidence and reviewer name. Python applies that label to all three answers. Ambiguous cases remain unresolved and block the final report. Edits retain a timestamped history. Locking makes those judgments read-only in the app. The local run files contain model mappings, so this is procedural blinding.
4. The estimated number correct is the number correct among required reviews plus the size of the agreement group times its audited success rate. Invert the finite-population hypergeometric distribution for a two-sided 95% interval on accuracy on the evaluated questions. This interval measures audit uncertainty. It does not measure uncertainty about other customers or future reports.
5. Compare each cheaper model against the run's reference tier on the same questions. Astra is the reference for new OpenAI runs. Agreements contribute zero to the accuracy difference. Resample entire source reports 3,000 times with a fixed seed and use the 2.5th percentile as the one-sided lower bound for each of the two planned comparisons. With a degenerate bootstrap use the team's conservative report-weighted Hoeffding bound. Report resampling assumes exchangeable source reports.
6. Divide all known attempt costs by estimated correct answers. Uncertain prior charges make the cost estimate unavailable. The report includes recorded median and p95 latency. An unobserved subgroup of matching answers has no subgroup accuracy estimate. After the held-out study the first tier clearing the absolute floor and paired loss bound at lower cost per correct qualifies for a switch. Keep the reference if it meets the floor and no cheaper tier qualifies.

## Independent validation

After locking, explicitly cross-check against the bundled published answers. Differences can arise from annotator error or conventions for units and rounding. Investigate using the original figures and keep the frozen result. For the final study two teammates should independently review the planned 30 development outputs and reconcile their labels before the held-out run. Separate local checkouts let them work independently.

For the recorded benchmark, verify a completed review against its audited answer key:

```sh
# Open Review anonymous answers, finish review and save the exported review history.
python -m relay.review_cli report data/finqa/benchmark50/run.json runs/review.json --output runs/frozen-report.json
python -m relay.review_cli unseal data/finqa/benchmark50/run.json runs/review.json runs/frozen-report.json \
  data/finqa/benchmark50/answer-key.json --output runs/validation.json
```

The CLI verifies the run, review and frozen decision before reading the key. Each key row uses value, unit and decimals, keyed by question ID.
