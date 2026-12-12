# Working prototype and evaluation evidence

## Setup

Use Python 3.11 or 3.12. From a terminal:

```sh
git clone https://github.com/zy2737-oss/4577-AI-Engineer.git
cd 4577-AI-Engineer
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-relay.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501/. On Windows, create the environment with `py -3.11 -m venv .venv` and use `.venv\Scripts\python.exe` in place of `python` (activation is optional).

[requirements-relay.txt](../requirements-relay.txt) pins the application's direct dependencies; it is not a complete transitive lockfile. The separate root `requirements.lock.txt` belongs to the earlier setup and is not the application installation command. See the [project README](../README.md) for key setup and usage.

## Inspect results without new API calls

- **FinQA benchmark → Results:** 50 recorded questions.
- **Evaluation → Continue a previous evaluation:** choose the **Published** 300-question held-out decision report or 20-question stress-test report, then **Continue evaluation**.
- **FinQA benchmark → Results → Test another model → Model test:** inspect the recorded fourth-model comparison.

An API key is not required to view these published records. Starting a new evaluation, new candidate test or fresh question sends paid API requests and requires the user's own key. Never commit credentials.

## Evaluation files

| Evidence | Location |
| --- | --- |
| Dataset provenance, license and splits | [FinQA documentation](../data/finqa/README.md) |
| Development questions | [development.json](../data/finqa/development.json) |
| Held-out questions | [holdout.json](../data/finqa/holdout.json) |
| 50-question baseline and rescoring | [benchmark50](../data/finqa/benchmark50/README.md) |
| Frozen holdout plan | [holdout-plan.json](../data/experiments/holdout-plan.json) |
| 900 holdout responses | [comparison-holdout.json](../data/experiments/comparison-holdout.json) |
| Locked decision | [holdout-decision.json](../data/experiments/holdout-decision.json) |
| Post-lock validation | [holdout-validation.json](../data/experiments/holdout-validation.json) |
| Fictional stress questions and derivations | [Stress-set documentation](../data/finance-stress/README.md) |
| Stress responses | [comparison-stress.json](../data/experiments/comparison-stress.json) |
| Reviews, source checks and repeat-test records | [Published experiment directory](../data/experiments/) |
| Results and limitations | [Experiment report](../docs/experiment-results.md) |

## Local checks

From the repository root with the environment active:

```sh
python -m unittest discover -s tests -v
python -m relay benchmark
```

These commands inspect/test existing functionality; they do not request a new paid model evaluation. Running the saved benchmark reproduces its scoring, not the original model generation. A new isolated Python 3.11 environment on this Mac installed successfully and passed all 33 tests. Published reports also opened without credentials; see [audit details](submission-checks.md). A separate machine and other operating systems have not been tested.
