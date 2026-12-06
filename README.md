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

## Give a classroom demo

1. Open **Free demo → See a finished example** for a ready-made comparison of ten fictional questions. Budget, Standard and Premium are example tiers with scripted responses and simulated costs and timings.
2. Open **Free demo → Review anonymous answers** to try the reviewer role. Start the queue, read an excerpt, enter your answer with a unit and show the calculation. Python grades all three anonymized responses against your entry. Mark an ambiguous case **Needs a second look** to revisit it before locking.
3. For real responses, open **OpenAI comparison → 5-question pilot**. Click **Run comparison** to send up to 15 billable requests. The same questions go to GPT-5.6 Luna, Terra and Sol. Sol is the premium reference. Completed responses are saved locally and reused.
4. Review every disagreement or missing answer plus the frozen sample of matching answers. Click **Lock reviews and see the report** after completing the queue. Reviewers can then see model identities, estimated accuracy, cost per correct answer, latency and the evidence behind the decision. Export the report or reopen it under **Saved comparison**.
5. The 300-question held-out study can select a workflow default once the quality and cost rules pass. Save the choice and go to **Try a new question** to send one report excerpt to that model. The five-question pilot is for practicing the workflow.

## Use your own key

In the app, expand **API key** and paste a key in **Session key**, or copy `.env.example` to `.env` and set `OPENAI_API_KEY` there. On a Mac, `python -m relay.credentials` opens a local window to save or replace the key in Keychain. The app checks the session field, environment, local .env and existing Relay Keychain entry in that order. Each teammate supplies their own key. The free demo works without one.

All live requests use the OpenAI Responses API. A local ledger limits reserved and estimated API costs to $20 per checkout. An interrupted run resumes from completed calls. Ambiguous charges stay reserved until reconciled with provider usage. The cost shown for a reused response represents the original call. Replaying it makes no new paid call. The limit applies to this copy of Relay, and the provider's billing dashboard is the authority for actual charges.

## Data included

The repository includes **50 development questions and 300 held-out questions**, plus the relevant financial-report text and tables. Both sets are balanced between one-step and multi-step questions. There are no overlapping source reports between the two sets. These are excerpts, not complete annual-report PDFs. A separately stored, provisionally normalized public answer key is available for cross-checking after review. See [data provenance, license and rebuild instructions](data/finqa/README.md).

**My own questions** accepts a JSON array with the same fields as [the development set](data/finqa/development.json). Use `private/` for local inputs. The repository ignores this directory, `runs/`, `.env` and local Streamlit secrets. Saved comparisons and review downloads contain source material and reviewer entries, so keep personal exports in `private/` or `runs/`.

## Reproduce and inspect

```sh
python -m unittest discover -s tests -v
python -m relay demo
# Optional, billable, five bundled questions
python -m relay live --limit 5 --output runs/comparison-pilot.json
```

See the [review method and limits](docs/blind-review.md), [study status](docs/intermediate-status.md) and [project proposal](PROPOSAL.md).
