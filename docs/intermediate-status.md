# Relay intermediate status · December 5, 2026

## Done

Relay has a runnable Streamlit workflow for reviewing a three-model financial-report Q&A benchmark. The checkpoint scores 30 scripted answers on ten fictional questions, calculates accuracy, cost per correct answer and latency, and lets the reviewer inspect disagreements and change the quality threshold. A Claude API pilot runner can write the same run format for review in the app. The bundled demo uses simulated responses, usage and latency.

## Next

Run a small live Claude pilot, then prepare the report-disjoint FinQA development and held-out sets. Audit scorer agreement with two reviewers and freeze scoring before the held-out run. Add report-level confidence bounds, then wire the recommended model into the app's fresh-question flow.

## Blockers

The checkpoint environment has no Claude API key configured. Live permissions, billing and the first real provider response still need verification on the team's account. The offline demo runs without those credentials.
