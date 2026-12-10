# Recorded FinQA benchmark

On December 5, 2026 Relay collected one response from GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra for each of 50 questions. All 150 calls used the OpenAI Responses API with low reasoning effort and standard processing. The same report excerpt and question went to each model. The prompt and rates are in the run settings. [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

The benchmark draws 50 different annual reports from the [official FinQA test split](https://github.com/czyssrs/FinQA/blob/0f16e2867befa6840783e58be38c9efb9229d742/dataset/test.json), using seed 4577 to order arithmetic candidates for screening. It contains 25 one-step and 25 multi-step questions, with 30 percentage answers and 20 USD answers. The program was independently recalculated and checked against the excerpt, question, source units and published reference before model calls. Original scoring converted compatible units and rounded to the published reference precision. Current results apply the December 10 inclusive tolerance correction described below. The verified references reflect a single source audit. [FinQA license](../LICENSE)

The benchmark had no reports in common with the earlier ten-question development pilot. It overlapped with 37 reports and 11 questions in the original 300-question holdout. The current holdout uses a new, report-disjoint set of replacements. The recorded benchmark is an exploratory test result.

- [Recorded run](run.json) contains excerpts, questions, model outputs, timing, token counts and estimated costs.
- [Audited answer key](answer-key.json) contains the values, units and precision used in scoring. [Source audit](source-audit.json) records the evidence and calculation for each question.
- [Results](results.json) gives accuracy, cost, subgroup results and paired outcome counts. The [manifest](manifest.json) records source and content hashes.

Run `python -m relay benchmark` from the repository root to score the recorded answers locally.

## December 10 precision correction

The same replies were rescored without API calls or changes to the source, answer key, or question set. The scorer now accepts an absolute difference of at most half the last declared decimal place, including both endpoints. An unspecified precision and counts still require an exact match. This removes the asymmetric rounding-boundary rejection of Luna's -20.5% against a -20% reference with zero decimal places.

Luna changes from 47/50 to 48/50; Sol and Astra remain 50/50. At a 90% accuracy floor and 5 percentage-point loss limit, the observed-rate suggestion changes from Sol to Luna. This is a post-hoc sensitivity analysis, not a new held-out result or a confidence-qualified production recommendation.

- [Original results](results-v1.json) preserve the earlier scoring output.
- [Rescore analysis](rescore-v2.json) lists every question's precision/tolerance and every changed verdict.
- [Scoring policy](../../../docs/scoring-policy.md) explains the rule, blind-review defaults, and conservative queue construction.

Reproduce results, analysis, and manifest hashes with `python -m relay.rescore`.
