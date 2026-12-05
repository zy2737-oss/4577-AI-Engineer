# Relay implementation status · December 5, 2026

## Implemented

Relay now provides a local Streamlit workflow for evaluating a model switch without requiring an answer key during review. It normalizes model outputs, queues all disagreements, samples unanimous answers reproducibly, and records human verdicts with evidence and save history. The report estimates weighted accuracy, paired accuracy differences, cost per correct answer, and conservative uncertainty bounds.

The app defaults to a simulated blind-review demo with ten fictional questions and 30 scripted responses. The older labeled comparison remains available. FinQA preparation and separate answer-key export are implemented, as are report freezing and explicit post-review validation against a normalized key.

## Validation performed

Unit tests cover unit normalization, malformed answers, deterministic sampling, run/session binding, label rejection, weighted accuracy, paired differences, costs, and incomplete review handling. A Streamlit AppTest checked initial rendering and the frozen review form. A synthetic integration check exercised data separation, completed fixture review, report freezing, and unsealing; it recovered the fixture's exact accuracy under a full audit. These checks do not constitute a live model evaluation or independent human review.

## Remaining work

- Verify provider model IDs, rates, account access, and live inference before collecting responses.
- Run the FinQA pilot and have team members complete independent human reviews.
- Reconcile FinQA answer units and precision under a frozen scoring policy before final validation.
- Add review-time measurement and a second-reviewer reconciliation workflow.
- Prepare report-disjoint development and held-out samples with the intended difficulty breakdown.
- Add resumable collection, spending limits, and the proposed fresh-question workflow.

The current uncertainty bounds are conservative and assume independent source reports and correct human verdicts. They are not the cluster bootstrap proposed for the final study. See [the workflow guide](blind-review.md) for formulas and limitations. No live benchmark results, credentials, or personal review records are committed.
