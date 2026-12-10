"""Rebuild the bundled FinQA subsets from the pinned public release (standard library)."""
import argparse
import json
import random
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
REV = "0f16e2867befa6840783e58be38c9efb9229d742"
BASE = f"https://raw.githubusercontent.com/czyssrs/FinQA/{REV}/dataset/"
SEED = 4577

def convert(row):
    qa = row["qa"]
    question = qa["question"].strip()
    label = qa["answer"].strip().replace(",", "")
    if not re.fullmatch(r"-?\d+(?:\.\d+)?\s*%?", label):
        return
    pct = label.endswith("%")
    q = question.lower()
    if pct and re.search(r"percent|growth rate|rate of", q):
        unit = "percent"
    elif not pct and re.search(r"\bratio\b", q):
        unit = "ratio"
    elif not pct and "million" in q and not re.search(r"percent|ratio|per share", q):
        unit = "millions"
    else:
        return
    target = Decimal(label.rstrip("%").strip())
    try:
        executed = Decimal(str(qa["exe_ans"]))
    except InvalidOperation:
        return
    quantum = Decimal(1).scaleb(target.as_tuple().exponent)
    candidates = [executed, executed*100] if pct else [executed]
    if min(abs(x-target) for x in candidates) > quantum/2 + Decimal(".00051"):
        return
    context = "\n".join([*row["pre_text"], *(" | ".join(r) for r in row["table"]), *row["post_text"]])
    return dict(id=row["id"], report="/".join(row["id"].split("/")[:2]), question=question,
                context=context, expected=str(target), unit=unit,
                exact=not pct and executed == target and target == target.to_integral_value(),
                steps="multi-step" if len(qa["steps"])>1 else "one-step")

def write_splits(splits, output):
    output.mkdir(parents=True, exist_ok=True)
    keys = {}
    for split, rows in splits.items():
        public = []
        for row in rows:
            key = Decimal(row["expected"])
            unit = {"millions": "USD million", "ratio": "x", "percent": "%"}[row["unit"]]
            decimals = None if row["exact"] else max(0, -key.as_tuple().exponent)
            keys[row["id"]] = dict(value=str(key), unit=unit, decimals=decimals)
            public.append(dict(id=row["id"], report_id=row["report"], question=row["question"],
                               excerpt=row["context"], steps="One step" if row["steps"] == "one-step" else "Multi-step",
                               unit=unit, decimals=decimals))
        (output / (split + ".json")).write_text(json.dumps(public, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "published-key.json").write_text(json.dumps(keys, indent=2) + "\n", encoding="utf-8")


def clean_holdout(original, pool, excluded_reports):
    retained_ids = {row["id"] for row in original if row["report"] not in excluded_reports}
    used_reports = {row["report"] for row in original if row["id"] in retained_ids}
    rng = random.Random(SEED + 1)
    replacements = {}
    for step in ("multi-step", "one-step"):
        missing = sum(row["steps"] == step and row["id"] not in retained_ids for row in original)
        eligible = sorted((row for row in pool if row["steps"] == step
                           and row["report"] not in excluded_reports and row["id"] not in retained_ids),
                          key=lambda row: row["id"])
        if len(eligible) < missing:
            raise ValueError(f"Only {len(eligible)} eligible replacements for {missing} {step} rows")
        rng.shuffle(eligible)
        chosen = []
        for row in eligible:
            if len(chosen) == missing:
                break
            if row["report"] not in used_reports:
                chosen.append(row)
                used_reports.add(row["report"])
        chosen_ids = {row["id"] for row in chosen}
        remainder = (row for row in eligible if row["id"] not in chosen_ids)
        chosen.extend(next(remainder) for _ in range(missing - len(chosen)))
        replacements[step] = iter(chosen)
    return [row if row["id"] in retained_ids else next(replacements[row["steps"]]) for row in original]


def build(cache=None, output=ROOT):
    rng = random.Random(SEED)
    out = {}
    locked = set()
    for name, src, n in [("holdout","test",300),("development","train",50)]:
        if cache:
            raw = json.loads((cache / (src+".json")).read_text())
        else:
            with urlopen(BASE+src+".json", timeout=120) as response:
                raw = json.load(response)
        pool = [case for row in raw if (case:=convert(row)) and case["report"] not in locked]
        if name == "holdout":
            holdout_pool = pool
        parts = [rng.sample([x for x in pool if x["steps"]==kind], n//2)
                 for kind in ["one-step","multi-step"]]
        rows = [x for pair in zip(*parts) for x in pair]
        locked.update(x["report"] for x in rows)
        out[name] = rows
    benchmark = json.loads((ROOT / "benchmark50" / "run.json").read_bytes())
    blocked = {row["report_id"] for row in benchmark["questions"]}
    blocked.update(row["report"] for row in out["development"])
    original = out["holdout"]
    out["holdout"] = clean_holdout(original, holdout_pool, blocked)
    write_splits(out, output)
    replacements = sum(old["id"] != new["id"] for old, new in zip(original, out["holdout"]))
    print(f"Prepared 50 development and 300 held-out questions; replaced {replacements} previously exposed holdout questions.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    build(args.cache, args.output)
