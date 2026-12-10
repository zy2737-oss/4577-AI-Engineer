# Recorded FinQA benchmark

On December 5, 2026 Relay collected one response from GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra for each of 50 questions. All 150 calls used the OpenAI Responses API with low reasoning effort and standard processing. The same report excerpt and question went to each model. The prompt and rates are in the run settings. [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

The benchmark draws 50 different annual reports from the [official FinQA test split](https://github.com/czyssrs/FinQA/blob/0f16e2867befa6840783e58be38c9efb9229d742/dataset/test.json), using seed 4577 to order arithmetic candidates for screening. It contains 25 one-step and 25 multi-step questions, with 30 percentage answers and 20 USD answers. The program was independently recalculated and checked against the excerpt, question, source units and published reference before model calls. Scoring converts compatible units and uses an inclusive tolerance of half the final declared decimal place. For example, a whole-percent answer has a tolerance of ±0.5 percentage points. The verified references reflect a single source audit. [FinQA license](../LICENSE)

The benchmark had no reports in common with the earlier ten-question development pilot. It overlapped with 37 reports and 11 questions in the original 300-question holdout. The current holdout uses a new, report-disjoint set of replacements. The recorded benchmark is an exploratory test result.

Under the unified precision rule, Luna scores 48/50 (96%) rather than 47/50: its `-20.5%` answer is within the ±0.5 interval for a whole-percent reference of `-20%`. At the demo thresholds of 90% minimum accuracy and at most five percentage points below Astra, the exploratory recommendation changes from Sol to the lower-cost Luna.

- [Recorded run](run.json) contains excerpts, questions, model outputs, timing, token counts and estimated costs.
- [Audited answer key](answer-key.json) contains the values, units and precision used in scoring. [Source audit](source-audit.json) records the evidence and calculation for each question.
- [Results](results.json) gives accuracy, cost, subgroup results and paired outcome counts. The [manifest](manifest.json) records source and content hashes.

Run `python -m relay benchmark` from the repository root to score the recorded answers locally.
