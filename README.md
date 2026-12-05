# Relay

Relay helps engineering teams decide whether a cheaper language model can replace their current model for a recurring workflow without an unacceptable loss in quality. The first use case is financial-report question answering, comparing Claude Haiku and Sonnet against Opus.

The current prototype focuses on teams that do not have a labeled evaluation set. It sends model disagreements to a human reviewer, audits a random sample of matching answers, and uses those reviews to estimate accuracy, cost per correct answer, and uncertainty. Built for Columbia IEOR E4577.

[Project proposal](PROPOSAL.md) · [Blind-review workflow and statistical assumptions](docs/blind-review.md) · [Implementation status](docs/intermediate-status.md)

## Run the offline demo

From the repository root, using Python 3.11 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-relay.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Open [Relay on localhost](http://localhost:8501). No API key or paid calls are needed for the demo.

**The bundled demo contains ten fictional financial-report questions and 30 scripted model responses. Costs, usage, and timings are simulated. These are demonstration fixtures, not evidence of real model performance.**

### Review workflow

1. Leave **Label-free review demo** enabled. Choose an agreement-audit sample size and random seed, then click **Freeze review queue**.
2. Select a question and read its source excerpt. Enter your reviewer name, independently calculated answer, and supporting calculation.
3. Mark each anonymous answer A/B/C as **Correct**, **Wrong**, or **Unresolved**, then click **Save review**. Complete every selected question before requesting an estimate.
4. Open **Decision report and export** to inspect estimates and export the review manifest or report. This section reveals model identities, so reviewers should open it after their review is complete.

Reviews are saved locally under `runs/` and resume when the same run is opened again. This directory is excluded from Git. To explore the earlier answer-key-based comparison, disable **Label-free review demo**. A terminal version of that older demo is also available:

```bash
python -m relay demo
```

## Implemented features

| Feature | Current behavior |
| --- | --- |
| Label separation | Version 2 question records contain source material and public metadata only. Answer keys are stored separately. |
| Answer normalization | Exact numeric comparisons after compatible unit conversions; malformed outputs enter mandatory review. |
| Review selection | Review every question with any model disagreement and a reproducible random sample of unanimous answers. |
| Human review | Anonymous answer labels, independent answers, evidence, unresolved verdicts, persistent progress, and a save history. |
| Evaluation | Sampling-weighted accuracy, paired accuracy differences, all-attempt API costs, and conservative uncertainty bounds. |
| Recommendation | Require quality bounds to pass and estimated cost per correct answer to improve before suggesting a cheaper-model pilot. |
| Final validation | Freeze a completed report, then explicitly unseal a normalized answer key to measure estimation error and reviewer agreement. |
| FinQA preparation | Reproducible numeric-question sampling, source-file fingerprints, and optional exclusion of development reports. |

Small samples can produce wide bounds and an inconclusive recommendation. The statistical assumptions and limitations are documented in the [workflow guide](docs/blind-review.md). Human review time is not included in API cost metrics.

## Prepare and run a real experiment

Download an official dataset JSON from [FinQA](https://github.com/czyssrs/FinQA), then prepare a small pilot:

```bash
python -m relay.finqa /path/to/train.json --count 20 --seed 4577 \
  --output runs/finqa-pilot-20.json \
  --key runs/private/finqa-pilot-20-raw-key.json
```

Set `ANTHROPIC_API_KEY` in your environment or local `.env` file. Verify the model IDs and rates in `relay/benchmark.py` against your provider account before collecting responses:

```bash
python -m relay live --dataset runs/finqa-pilot-20.json --limit 20 \
  --output runs/finqa-live.json
```

**This command makes billable API requests.** The runner supports up to 350 questions and saves a snapshot after each attempt. It stops on an API error, preserves partial results, and requires a fresh output filename for each run. Automatic resume and a spending cap are not implemented. Upload a completed run using **Open a Relay run** to begin review.

FinQA's raw answers require explicit unit and precision reconciliation before final answer-key scoring. They are not automatically converted into validated scoring labels. No live FinQA benchmark or team human-review results are included in this repository.

## Tests and project files

```bash
python -m unittest discover -s tests -v
python -m compileall -q relay app.py
```

- `app.py` and `relay/review_ui.py`: Streamlit comparison and human-review interfaces.
- `relay/review.py`: queue generation, persistence, weighted estimates, and decision bounds.
- `relay/finqa.py` and `relay/review_cli.py`: dataset preparation, report freezing, and post-review validation.
- `relay/live.py`: model calls and usage logging.
- `relay/demo.json` and `relay/blind_demo.json`: labeled and label-free versions of the simulated fixture.

Keep API credentials, private answer keys, live run logs, and personal review records out of Git. The existing `.gitignore` excludes `.env`, `.venv/`, and `runs/`.

[Week 1 Vertex AI setup](docs/week1-setup.md) covers the separate course exercise. The [proposal](PROPOSAL.md) describes the intended final study; the current implementation uses the conservative bounds documented in the workflow guide rather than the proposal's planned cluster bootstrap.
