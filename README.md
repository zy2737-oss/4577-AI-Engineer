# Relay

Relay helps an engineering team choose a model for a recurring workflow. Give it financial-report excerpts and questions, then compare the cost of getting a correct answer from three models. The reviewer can work directly from the source report, even when the team has no answer key.

## Final submission

The [deliverables folder](deliverables/) contains the [product brief](deliverables/product-brief.pdf), [presentation deck](deliverables/Relay_Final_Deck.pdf) and [technical appendix](deliverables/technical-appendix.pdf). See the [setup guide](deliverables/working-prototype.md), [demo video](docs/media/relay-demo.mp4) and [submission checks](deliverables/submission-checks.md).

## Results included in this checkout

Open the [experiment report](docs/experiment-results.md) on GitHub or after pulling. The recorded results also open in Relay without an API key or new requests.

| Experiment | Recorded result | Where to open it in Relay |
| --- | --- | --- |
| 300 held-out FinQA questions | 900 answers, 175 source reviews. No model cleared the evidence required to switch. | Evaluation → Continue a previous evaluation → 300 questions · Held-out · Decision report · Published |
| 20 private-style financial questions | Luna 18/20, Sol 20/20, Astra 20/20 | Evaluation → Continue a previous evaluation → 20 questions · Private-style stress test · Scored report · Published |
| 50-question FinQA benchmark | Luna 48/50, Sol 50/50, Astra 50/50 | FinQA benchmark → Results |
| Fourth model on the same 50 questions | GPT-5.6 Terra 49/50 using existing reviewed answers | FinQA benchmark → Results → Test another model → Model test |

For the first two entries, select the published report and click **Continue evaluation**. The [experiment files](data/experiments/) include recorded responses, review evidence, the locked decision and the post-lock comparison with the public key. The 175 source reviews were model-assisted. The two scoring methods give different accuracy estimates, and independent human agreement remains unverified.

## Demo video

[Watch or download the Relay demo](docs/media/relay-demo.mp4) (3 minutes 24 seconds). Download the MP4 if GitHub does not show an inline player.

## Start on your computer

Use Python 3.11 or 3.12. From the project folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-relay.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

In Windows PowerShell, create the environment with `py -3.11 -m venv .venv`. Use `.\.venv\Scripts\python.exe` in place of `python` for the last two commands. The browser opens the local app. The Week 1 Vertex setup is separate and documented [here](docs/week1-setup.md).

## Inspect the recorded benchmark

**FinQA benchmark** opens a recorded comparison on 50 public FinQA test questions. The answer key was checked against the source reports before the 150 OpenAI requests. Opening the benchmark requires no key and makes zero API calls.

| Model | Correct | Estimated cost for 50 requests | USD per 1,000 correct |
| --- | ---: | ---: | ---: |
| GPT-6 Luna | 48/50 (96%) | $0.0087 | $0.182 |
| GPT-6.2 Sol | 50/50 (100%) | $0.1395 | $2.789 |
| GPT-6.2 Astra | 50/50 (100%) | $0.5704 | $11.409 |

**December 10 scoring correction:** these figures rescore the same recorded responses using inclusive precision tolerances. One Luna verdict changed; the observed-rate pilot suggestion changes from Sol to Luna. This is a post-hoc sensitivity analysis, not new held-out evidence. [Before/after report and scoring policy](docs/scoring-policy.md)

Open a disagreement to see the report excerpt, verified answer and each model response. **Review anonymous answers** lets you score the same recorded responses from the excerpts. Start the queue, enter a calculated answer and evidence, then lock the review to inspect its report. [Benchmark artifacts and method](data/finqa/benchmark50/README.md)

## Collect new responses

Open **Evaluation** and choose a 5-, 10- or 30-question FinQA pilot, the 50-question development set, the 300-question holdout, the 20-question private-style stress test, or your own questions. **Run evaluation** sends the same questions to GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra, with Astra as the reference. The five-question pilot makes up to 15 billable requests. **Continue a previous evaluation** resumes a paused collection or reopens a saved report.

The workspace guides you from setup to blind review, the decision report, and **Try the model**. Review every disagreement or missing answer plus the frozen sample of matching answers. After locking, the report shows model identities, estimated accuracy, cost per correct answer and latency. A qualifying report-disjoint holdout can set the workflow default. **Try the model** sends a single fresh report excerpt to the model you select.

## Test a new model on previously reviewed questions

Open **Test another model** on a locked decision report or on **FinQA benchmark → Results**. Choose a model or enter a new OpenAI model ID and its input, cached-input and output prices. The model needs to support the Responses API and structured numeric answers. Each question and excerpt goes to the candidate. The expected answer, reviewer evidence and earlier responses stay local.

Relay uses the original reviewed value, unit and tolerance to grade new responses. The report compares the candidate and the original models on exactly the same cases. Only resolved reviews under the current scoring policy qualify. The recorded benchmark uses its 50 audited references. Reusing a selected review subset can overrepresent difficult questions, so its score describes those cases. Use a fresh held-out evaluation for a formal switch decision.

Completed responses are saved locally as the test runs. Reopening the same source report with the same candidate and settings resumes an interrupted test or opens the completed comparison. **Download retest results** exports its model settings, reference provenance and paired verdicts.

## Estimate savings and review payback

Open **Savings and review payback** in either the benchmark report or a locked review report. Enter monthly question volume, review minutes per question, reviewer hourly cost, review count, and reassessment frequency. Relay shows projected API savings, initial review investment, payback time, and monthly savings after reserving for future evaluations. The future-evaluation API cost defaults to a fresh comparison even when the current run used cached replies. Export the assumptions and results as JSON. These are workload scenarios, not evidence that a cheaper model meets the quality bar.

## Use your own key

In the app, expand **API key** and paste a key in **Session key**, or copy `.env.example` to `.env` and set `OPENAI_API_KEY` there. On a Mac, `python -m relay.credentials` opens a local window to save or replace the key in Keychain. The app checks the session field, environment, local .env and existing Relay Keychain entry in that order. Each teammate supplies their own key.

All live requests use the OpenAI Responses API. A local ledger limits reserved and estimated API costs to $20 per checkout. An interrupted run resumes from completed calls. Ambiguous charges stay reserved until reconciled with provider usage. The cost shown for a reused response represents the original call. Replaying it makes no new paid call. The limit applies to this copy of Relay, and the provider's billing dashboard is the authority for actual charges.

## Data included

The repository includes **50 development questions and 300 prepared held-out questions**, plus the relevant financial-report excerpts. Both sets are balanced between one-step and multi-step questions. The 300-question holdout excludes every source report used by the development set or the recorded benchmark. [Data provenance, license and rebuild instructions](data/finqa/README.md)

**Upload my own questions** accepts CSV, Excel (`.xlsx`, first sheet), or JSON. Download the CSV template from the setup page and fill in `report_id`, `question`, and `excerpt`. Question IDs and step labels are optional. Preview the imported rows, then choose a development pilot or formal evaluation. Formal uploads require an unseen-data declaration and pass local source-overlap checks before collection; they can produce a workflow recommendation after review if the quality bounds pass. [Import rules and formal evaluation limits](docs/custom-evaluation.md). Use `private/` for local inputs. The repository ignores this directory, `runs/`, `.env` and local Streamlit secrets. Saved comparisons and review downloads contain source material and reviewer entries, so keep personal exports in `private/` or `runs/`.

## Reproduce and inspect

```sh
python -m unittest discover -s tests -v
python -m relay benchmark
# Optional, billable, five bundled questions
python -m relay live --limit 5 --output runs/comparison-pilot.json
```

See the [December 11 experiment results](docs/experiment-results.md), the [intermediate status note](docs/intermediate-status.md), [review method and limits](docs/blind-review.md) and [project proposal](PROPOSAL.md).
