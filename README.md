# Relay

Relay helps engineers decide whether a cheaper model can handle financial-report Q&A at an acceptable quality level. It compares Claude Haiku, Sonnet and Opus on the same questions, using Opus as the current model. Built for Columbia IEOR E4577.

[Project proposal](PROPOSAL.md) · [December 5 checkpoint status](docs/intermediate-status.md)

## Run the demo

From the repository root, with Python 3.11 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-relay.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Open [Relay on localhost](http://localhost:8501). The app loads ten fictional report questions and 30 scripted responses with simulated token counts and timings. It runs the scorer and calculates the comparison locally, without credentials or API calls. For a dependency-free terminal demo, run `python3 -m relay demo` with Python 3.11 or newer.

1. Compare correct answers per 100, cost per 1,000 correct answers, and median and p95 latency.
2. Under **Inspect answers**, open a disagreement and compare the expected value and unit with each raw response.
3. Raise **Minimum accuracy** from 90% to 95% to see the pilot decision change from trying Sonnet to reviewing the workflow.

## What works today

- The scorer checks both value and unit. It normalizes equivalent USD denominations and percent/basis-point values, checks counts exactly, and uses the answer key's decimal precision when specified. Percentage-point changes have their own unit.
- The report compares paired questions, shows results by question type and counts wrong or malformed responses as failures. Cost per 1,000 correct divides known API cost by the number of correct answers and scales by 1,000. It is unavailable for a model with zero correct answers or missing usage records.
- The pilot decision uses the observed accuracy floor, allowed loss versus Opus and cost per correct answer. The demo's values illustrate the decision rule. Report-level confidence bounds and held-out FinQA results are planned for the final milestone.

## Collect a live pilot

Set `ANTHROPIC_API_KEY` in your shell or in a local `.env` file. Then run:

```bash
python -m relay live --limit 3 --output runs/pilot.json
```

This sends the first three demo questions to each of the three Claude models, for up to nine billable calls. It sends the excerpt and question, while the answer key stays local. The runner writes a snapshot after each call with the raw answer, model ID, usage, estimated cost and elapsed time. An API error stops the pilot and preserves the partial snapshot. Open the resulting JSON via **Open a Relay run**. Each run requires a fresh output filename.

Use `--dataset path/to/questions.json` for a JSON array that follows the fields under `questions` in [the bundled run](relay/demo.json). The pilot accepts up to ten questions per run and uses the same prompt, effort and output limit for all three models. Standard rates are taken from [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing). Live access has yet to be verified with the team's Claude account.

[Week 1 Vertex AI setup](docs/week1-setup.md) is available for the separate course exercise.
