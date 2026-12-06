"""Open the bundled FinQA benchmark and its verified references."""

import json
from pathlib import Path

from .benchmark import load_run, read_json


DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "finqa" / "benchmark50"
RUN_PATH = DIRECTORY / "run.json"
KEY_PATH = DIRECTORY / "answer-key.json"


def benchmark_run():
    return read_json(RUN_PATH.read_bytes())


def benchmark_key():
    return read_json(KEY_PATH.read_bytes())


def scored_benchmark():
    run = benchmark_run()
    key = benchmark_key()
    if {row["id"] for row in run["questions"]} != set(key):
        raise ValueError("The audited answers do not cover the bundled benchmark.")
    return load_run(json.dumps(dict(
        run,
        schema_version=1,
        questions=[row | key[row["id"]] for row in run["questions"]],
    )))
