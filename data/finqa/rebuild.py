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

def write_splits(splits):
    keys = {}
    for split, rows in splits.items():
        public = []
        for row in rows:
            key = Decimal(row["expected"])
            unit = {"millions": "USD million", "ratio": "x", "percent": "%"}[row["unit"]]
            keys[row["id"]] = dict(value=str(key), unit=unit,
                                   decimals=None if row["exact"] else max(0, -key.as_tuple().exponent))
            public.append(dict(id=row["id"], report_id=row["report"], question=row["question"],
                               excerpt=row["context"], steps="One step" if row["steps"] == "one-step" else "Multi-step"))
        (ROOT / (split + ".json")).write_text(json.dumps(public, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "published-key.json").write_text(json.dumps(keys, indent=2) + "\n", encoding="utf-8")


def build(cache=None):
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
        parts = [rng.sample([x for x in pool if x["steps"]==kind], n//2)
                 for kind in ["one-step","multi-step"]]
        rows = [x for pair in zip(*parts) for x in pair]
        locked.update(x["report"] for x in rows)
        out[name] = rows
    write_splits(out)
    print("Prepared 50 development and 300 held-out questions.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path)
    build(parser.parse_args().cache)
