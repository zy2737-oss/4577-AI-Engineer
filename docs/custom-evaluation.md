# Custom question imports and savings scenarios

## Import a question table

In Evaluation, select **Upload my own questions** and download the CSV template. Excel can open the template; save it as UTF-8 CSV or `.xlsx`. Relay reads the first workbook sheet. PDF extraction is not included.

| Column | Required | Meaning |
| --- | --- | --- |
| report_id | Yes | Stable source-document identifier, shared by all questions from that report. |
| question | Yes | The analyst's question. |
| excerpt | Yes | Source text and relevant table values needed to answer it. |
| id | No | Unique question identifier; generated deterministically when omitted. |
| steps | No | One step, Multi-step, or Unclassified (default). |

The reader supports quoted CSV fields and UTF-8 BOMs. It rejects missing fields, duplicate IDs, answer-key columns, unknown columns, invalid step labels, and workbook formulas. Limits are 350 questions, 5 MB uploaded bytes, 50 MB expanded XLSX contents, and 40,000 characters of question plus excerpt per row. Use a clean first sheet with at most five columns and 351 rows including the header. Values from other workbook sheets are not imported. Sources are previewed before any model calls.

An imported file is not automatically a valid held-out study. Use a development pilot while tuning prompts, precision rules, or workload selection. For formal evaluation, use unseen reports, set thresholds, and confirm the freeze declaration before collecting responses. Keep the same report ID across related questions and files. Source excerpts with equal normalized text are also checked, even if their IDs differ.

Formal runs save the dataset fingerprint, scoring policy version, declaration, and thresholds with the model settings. The same declaration is checked during resume and before allowing the model choice to be saved. The check includes bundled development/benchmark reports and local `comparison-*.json` pilot files. Previously exposed data cannot qualify simply by changing the purpose selector. The system cannot detect development on other computers, paraphrased sources, relabeled reports with different excerpts, or training-set contamination. The user is responsible for truthful study declarations and stable report IDs.

Formal eligibility does not guarantee a cheaper-model recommendation. Human review, agreement audits, accuracy bounds, paired quality differences, and cost requirements still apply. A small set can remain inconclusive. Formal evaluation does not eliminate the need to reconcile source-specific precision rules before the experiment.

## Savings and payback

The report uses recorded model spend divided by all benchmark questions to estimate cost per incoming question. It does not use cost per correct answer as the cost of an incoming request.

```text
monthly model spend = monthly question volume × recorded model spend / benchmark questions
monthly gross savings = reference monthly spend − candidate monthly spend
review labor = reviewed questions × minutes per review / 60 × hourly cost
initial investment = initial evaluation API cost + review labor
initial payback months = initial investment / positive monthly gross savings
monthly recurring reserve = (future evaluation API cost + review labor) / reassessment months
monthly savings after review reserve = monthly gross savings − monthly recurring reserve
```

For a locked human-review run, the initial API investment uses its recorded new-call cost, so replaying cached replies does not incur that cost again. For the published benchmark it uses the recorded collection spend. Future evaluation cost defaults to a full fresh comparison rather than zero for a cached run, and is editable. Review labor is a user-entered estimate, not a measured stopwatch. The default review count is the actual selected/reviewed count for a review report; the benchmark defaults to a full 50-question review and lets the user change it.

Unknown model costs block savings estimates. Unknown initial evaluation spend makes initial payback unavailable. Zero or negative gross savings have no payback; negative recurring net savings remain visible. The estimate assumes comparable production workload, token usage, prices, and recurring review effort. It excludes integration expense, subscriptions, taxes, and the business cost of errors. Use the quality report independently before adopting a model. Exported scenario JSON contains the assumptions and derived values; changing the scenario does not modify the locked quality report.
