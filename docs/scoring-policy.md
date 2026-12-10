# Numeric scoring policy v2

Policy identifier: `inclusive-absolute-tolerance-v2`.

After converting a response into the reference unit, an answer is correct when:

```text
abs(response - reference) <= tolerance
```

There is no intermediate rounding. Both endpoints are included, symmetrically for positive and negative values. This is a declared acceptance interval, not a claim that the unrounded source value is known exactly. Wrong unit families, malformed responses, missing values, errors, refusals, and truncated answers still fail. Percentage changes and percentage-point differences remain distinct. Counts require an integer reference and zero tolerance.

## Declaring precision

For a published key with `decimals = d`, tolerance is `0.5 × 10^(-d)` in the reference unit. `decimals = null` means exact scoring. Existing per-question declarations are unchanged and listed in `data/finqa/benchmark50/rescore-v2.json`; the benchmark answer inspector also displays them.

In blind review, the default derives from the value the reviewer enters, without reading an answer key:

| Reviewer input | Declared decimal places | Suggested tolerance |
| --- | ---: | ---: |
| `33.3 %` | 1 | ±0.05 percentage points |
| `33.30 %` | 2 | ±0.005 percentage points |
| `-20 %` | 0 | ±0.5 percentage points |
| `183 count` | Exact | 0 |

Trailing zeros are significant. Reviewers should choose precision from the question and source before inspecting model answers. The UI allows an explicit tolerance override for exact measurements or a separately justified precision requirement. It displays anonymous verdicts before saving and records the reference, unit, tolerance, declared decimals (when automatically inferred), and policy identifier.

Historical saved reviews retain their original tolerances and locked verdicts. The report warns when a review predates this policy. The application does not silently rewrite human decisions. Changing the source or scoring policy for a formal study requires a new documented evaluation; do not tune tolerance after seeing which model wins.

## Why the review queue remains conservative

Queue construction still requires exact equality after unit conversion. It does not award correctness. Published-key scoring, blind-review verdicts, and post-lock key checks now share the same numeric acceptance function.

Close numeric answers are not automatically declared equivalent: approximate equality is not transitive, and two nearby answers can lie on opposite sides of a reference's acceptance interval. Treating them as an unreviewed agreement would incorrectly assume their paired correctness difference is zero. Consequently, the 50-question benchmark still has 21 mandatory questions and 29 unanimous questions. This repair changes verdicts, not sampling probabilities or existing queues. Reducing decimal-only reviews safely requires additional validated references or a redesigned sampling estimator.

## Before and after

The original reference for `GS/2012/page_142.pdf-1` is -20%, with zero decimal places. Previously -20.48% rounded to -20% and passed, while -20.5% rounded to -21% and failed. Under the explicitly inclusive ±0.5 interval, both pass. A response of -20.5001% still fails. The symmetric positive boundary behaves identically.

The 17.32% reference on `RSG/2016/page_139.pdf-1` retains two decimal places and ±0.005 tolerance: 17.3% still fails. The -5.9 versus +5.9 sign error also remains wrong. The correction is not a blanket relaxation of all numerical errors.

| Tier | Original | Rescored |
| --- | ---: | ---: |
| Luna | 47/50 (94%) | 48/50 (96%) |
| Sol | 50/50 (100%) | 50/50 (100%) |
| Astra | 50/50 (100%) | 50/50 (100%) |

At the existing 90% floor and five-point loss threshold, the observed-rate suggestion changes from Sol to Luna. The blind-review confidence-bound decision remains a separate calculation. Results were reanalyzed after feedback on the public benchmark: they must not be described as a preregistered held-out result. No model calls were repeated.

```sh
python -m relay.rescore
python -m unittest discover -s tests -v
```

Before the 300-question study, teammates must reconcile per-question precision using source/question requirements and freeze that policy. Existing recorded prompts were not retroactively changed and did not communicate all answer-key precision declarations. The current fix exposes and consistently applies those declarations; it does not establish a new prospective experiment.
