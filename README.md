# Relay

Relay helps an engineering team choose a model for a recurring workflow. Give it financial-report excerpts and questions, then compare the cost of getting a correct answer from three models. The reviewer can work directly from the source report, even when the team has no answer key.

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
| GPT-6 Luna | 47/50 (94%) | $0.0087 | $0.186 |
| GPT-6.2 Sol | 50/50 (100%) | $0.1395 | $2.789 |
| GPT-6.2 Astra | 50/50 (100%) | $0.5704 | $11.409 |

Open a disagreement to see the report excerpt, verified answer and each model response. **Review anonymous answers** lets you score the same recorded responses from the excerpts. Start the queue, enter a calculated answer and evidence, then lock the review to inspect its report. [Benchmark artifacts and method](data/finqa/benchmark50/README.md)

## Collect new responses

Open **OpenAI comparison → 5-question pilot** and click **Run comparison** to send up to 15 billable requests. The same questions go to GPT-6 Luna, GPT-6.2 Sol and GPT-6.2 Astra, with Astra as the reference. Completed responses are saved locally and reused.

Review every disagreement or missing answer plus the frozen sample of matching answers. After locking, the report shows model identities, estimated accuracy, cost per correct answer and latency. Export the report or reopen it under **Saved comparison**. A qualifying held-out study can set the model used by **Try a new question**.

## Use your own key

In the app, expand **API key** and paste a key in **Session key**, or copy `.env.example` to `.env` and set `OPENAI_API_KEY` there. On a Mac, `python -m relay.credentials` opens a local window to save or replace the key in Keychain. The app checks the session field, environment, local .env and existing Relay Keychain entry in that order. Each teammate supplies their own key.

All live requests use the OpenAI Responses API. A local ledger limits reserved and estimated API costs to $20 per checkout. An interrupted run resumes from completed calls. Ambiguous charges stay reserved until reconciled with provider usage. The cost shown for a reused response represents the original call. Replaying it makes no new paid call. The limit applies to this copy of Relay, and the provider's billing dashboard is the authority for actual charges.

## Data included

The repository includes **50 development questions and 300 prepared held-out questions**, plus the relevant financial-report excerpts. Both sets are balanced between one-step and multi-step questions and are report-disjoint from each other. The recorded 50-question benchmark was screened independently and shares 37 reports with the prepared holdout. A future independent evaluation needs a holdout that excludes the benchmark reports. [Data provenance, license and rebuild instructions](data/finqa/README.md)

**My own questions** accepts a JSON array with the same fields as [the development set](data/finqa/development.json). Use `private/` for local inputs. The repository ignores this directory, `runs/`, `.env` and local Streamlit secrets. Saved comparisons and review downloads contain source material and reviewer entries, so keep personal exports in `private/` or `runs/`.

## Reproduce and inspect

```sh
python -m unittest discover -s tests -v
python -m relay benchmark
# Optional, billable, five bundled questions
python -m relay live --limit 5 --output runs/comparison-pilot.json
```

See the [review method and limits](docs/blind-review.md), [study status](docs/intermediate-status.md) and [project proposal](PROPOSAL.md).
