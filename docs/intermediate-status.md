# Relay intermediate status

## Done

Relay runs locally and supports collecting model answers, resuming a run, reviewing answers, and comparing accuracy and cost. Reviewers can open a recorded benchmark with 150 API responses on 50 FinQA questions without an API key. [Recorded results and sources](../data/finqa/benchmark50/README.md)

## Next

Check the scoring rules with independent teammate reviews, then collect and review responses on the prepared holdout. [Evaluation data](../data/finqa/README.md)

## Blockers

The final model comparison depends on teammates completing independent reviews and resolving cases with ambiguous answer units or rounding.

## December 10 product updates

Custom CSV/XLSX/JSON imports now preview analyst questions and allow a declared formal evaluation, with dataset fingerprints and checks against known local development exposure. Benchmark and locked-review reports now include monthly API savings, estimated review labor, initial payback, and a reserve for repeated evaluations. These remain scenario estimates; no new paid experiments or customer interviews were performed for this update. See [custom evaluation and economics](custom-evaluation.md).
