# Label-free review workflow

This prototype implements disagreement review plus a random audit of unanimous answers. The default app uses fictional, scripted data, not experimental results. Model calls still require an API key. The existing labeled demo remains available through the sidebar toggle.

## Start

```sh
.venv/bin/python -m streamlit run app.py
```

Freeze a queue, enter a reviewer name, independently derive each answer from the source, and grade answers A/B/C. Save each review. Model aliases are shuffled reproducibly per question. The report/export expander reveals model identities, so reviewers should leave it closed until review ends. Local session files also contain the alias mapping: this is workflow blinding, not an access-control system.

Sessions persist in ignored `runs/review-<run hash>.json`. Reopening the same run resumes its queue. Every save appends to a review history. The manifest includes mandatory IDs, the agreement population, sampled IDs, seed, and sample size. Inclusion probability is 1 for mandatory cases and sample size / agreement population for agreement cases. A run fingerprint prevents silently reusing verdicts after responses change. Unresolved or missing selected verdicts block estimates.

## Prepare FinQA

Download an official dataset JSON from https://github.com/czyssrs/FinQA. Then:

```sh
python -m relay.finqa /path/to/train.json --count 20 --seed 4577 --output runs/finqa-pilot-20.json --key runs/private/finqa-pilot-20-raw-key.json
python -m relay live --dataset runs/finqa-pilot-20.json --limit 20 --output runs/finqa-live.json
```

The second command makes billable API requests. Verify configured model IDs and rates on the account before running it; this change does not validate provider availability or introduce a spending cap. The current runner stops on an API error and requires a new output path; automatic resume remains future work.

Sampling uses numeric `exe_ans` entries; it does not inspect their values to select difficulty. It saves source SHA-256 and seed. Only question, full table, pre/post text, IDs and an `Unclassified` step label enter public data. Retrieval annotations, answer and program are excluded. Report clusters use company/year, not page ID. Use `--exclude-run runs/finqa-pilot-20.json` when preparing a held-out file to avoid reusing development reports. Stratified one-step/multi-step sampling is not implemented.

Upload the completed live run to the app. Input files with no responses cannot yet be reviewed. The local 20-question input prepared during development is a real FinQA sample, but no live responses or human verdicts have been collected.

## Statistics

Canonical answers use exact Decimal values and unit scales. Percent and percentage-point units remain distinct. No hidden-label precision or inferred rounding is used to establish agreement. This can send extra equivalent rounded answers for review, which is conservative. Invalid, refused, truncated, or missing-format responses never count as agreement. Every question with any difference among the three outputs is mandatory. The remaining unanimous population is sampled uniformly without replacement.

For each model, estimated correct count is mandatory correct count plus agreement population times audited agreement accuracy. Paired differences sum human correctness differences over mandatory cases and divide by the full run size. Equal normalized answers must have equal correctness verdicts. All attempted call costs are included; unknown costs prevent a cost-based recommendation.

Bounds use conservative Hoeffding inequalities, rather than the proposal's pending cluster bootstrap. Agreement audit uncertainty uses sampling-without-replacement concentration (zero at census). Generalization uncertainty treats source reports as independent clusters with fixed observed question-count weights. For weights w, accuracy radius is sqrt(sum(w²) log(1/.025)/2); difference radius is sqrt(2 sum(w²) log(1/.025)). Accuracy additionally includes agreement-population-weighted audit radius sqrt(log(2/.025)/(2m)). These are deliberately wide with few reports. Individual accuracy tails combine audit and report uncertainty; displayed lower/upper endpoints are not a simultaneous 95% interval across all models and metrics. The two one-sided difference bounds use .025 each. These assumptions do not correct human mislabeling, public-data contamination, or nonrepresentative report sampling.

The switching rule requires Opus and candidate lower accuracy bounds to meet the floor, candidate difference lower bound to meet the loss tolerance, and estimated cost per correct answer to improve. Cost bounds transform accuracy bounds with total observed spend held fixed; a null upper cost means accuracy lower bound is zero, not free inference. Cost improvement itself uses a point estimate, not a significance test. Labor cost is excluded. Small runs are for workflow validation, not strong switching claims.

## Freeze and unseal

For the bundled labeled fixture, create an isolated key and blind run:

```sh
python -m relay.review_cli prepare relay/demo.json --output runs/blind.json --key runs/private/key.json
```

After completing review in the app, export its session. Freeze the report, then explicitly unseal:

```sh
python -m relay.review_cli report runs/blind.json runs/exported-review.json --output runs/frozen-report.json
python -m relay.review_cli unseal runs/blind.json runs/exported-review.json runs/frozen-report.json runs/private/key.json --output runs/validation.json
```

Unsealing checks run/session hashes and requires the exact frozen report. It reports true accuracy, estimated accuracy, estimation error, and reviewer agreement without changing verdicts. This is an audit trail, not cryptographic protection against a user editing every artifact.

FinQA's raw answer key has no reliable uniform unit/precision schema. A dataset custodian must reconcile it into `{question_id: {value, unit, decimals}}` using source units and a frozen scoring policy before this scorer can validate it. Keep that file separate from reviewers. Do not silently infer units from `exe_ans`. Review labor measurement, second-reviewer reconciliation UI, formal adjudication, and FinQA unit reconciliation remain outstanding.

## Checks

```sh
python -m unittest discover -s tests -v
python -m relay demo
```
