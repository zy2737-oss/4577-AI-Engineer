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

## Run an evaluation

1. **Set up evaluation.** Pick the 5-question pilot to try the workflow or use a larger FinQA set for the study. Relay sends the same questions to GPT-5.6 Luna, Terra and Sol. The five-question set makes up to 15 billable calls. Sol is the reference.
2. **Review answers.** Check disagreements and a sample of matching answers. Enter your answer, unit and source evidence once. Python grades the three anonymous responses. Mark ambiguous answers **Needs a second look** and revisit them before locking.
3. **See the decision.** Lock the review to see estimated accuracy, cost per correct answer, latency and the recommendation. A completed 300-question held-out evaluation can select a workflow default when the quality and cost thresholds pass.
4. **Try the model.** Use the report's next step to ask one model a fresh financial question. The report can save a qualifying model as the default for later use.

For an offline presentation, complete a pilot and lock its review in advance. At the start of the app, choose **Continue a previous evaluation** and reopen the saved run on that computer. Relay opens the report without an API call. You can also import an exported comparison to start a review on a different computer.

## Use your own key

In the sidebar, expand **OpenAI API key** and paste a key in **Session key**, or copy `.env.example` to `.env` and set `OPENAI_API_KEY` there. On a Mac, `python -m relay.credentials` opens a local window to save or replace the key in Keychain. The app checks the session field, environment, local .env and existing Relay Keychain entry in that order. Each teammate supplies their own key. You can review a completed run and open its report without one.

All live requests use the OpenAI Responses API. A local ledger limits reserved and estimated API costs to $20 per checkout. An interrupted run resumes from completed calls. Ambiguous charges stay reserved until reconciled with provider usage. The cost shown for a reused response represents the original call. Replaying it makes no new paid call. The limit applies to this copy of Relay, and the provider's billing dashboard is the authority for actual charges.

## Data included

The repository includes **50 development questions and 300 held-out questions**, plus the relevant financial-report text and tables. Both sets are balanced between one-step and multi-step questions. There are no overlapping source reports between the two sets. These are excerpts, not complete annual-report PDFs. A separately stored, provisionally normalized public answer key is available for cross-checking after review. See [data provenance, license and rebuild instructions](data/finqa/README.md).

**Upload my own questions** accepts a JSON array with the same fields as [the development set](data/finqa/development.json). Use `private/` for local inputs. The repository ignores this directory, `runs/`, `.env` and local Streamlit secrets. Saved comparisons and review downloads contain source material and reviewer entries, so keep personal exports in `private/` or `runs/`.

## Reproduce and inspect

```sh
python -m unittest discover -s tests -v
# Optional, billable, five bundled questions
python -m relay live --limit 5 --output runs/comparison-pilot.json
```

See the [review method and limits](docs/blind-review.md), [study status](docs/intermediate-status.md) and [project proposal](PROPOSAL.md).
