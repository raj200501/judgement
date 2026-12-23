"""Exp 9e: list files that put each Exp 9 T and X item in its own judge context (PREREG.md, Addendum 4).

The item files are the Exp 9 items, unchanged: this script only writes one list file per item
(frontier/lists/u001.txt ...) and the mapping frontier/single_key.parquet, under $JUDGEMENT_DATA (default
~/judgement-data).
Each list is judged by a fresh judge with the Exp 9 instructions (JUDGE_INSTRUCTIONS.md, which already allow one item).

Usage: python build_single.py
"""
import os

import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/frontier"
SEED = 20261223 + 5  # list order only; each list holds one item, so the order cannot affect a label

key = pd.read_parquet(os.path.join(DATA, "key.parquet"))
tx = key[key.condition.isin(["T", "X"])].sample(frac=1, random_state=SEED).reset_index(drop=True)
assert len(tx) == 2 * key.run_id.nunique() == 456, len(tx)
rows = []
for i, r in enumerate(tx.itertuples()):
    name = f"u{i + 1:03d}"
    path = os.path.join(DATA, "items", r.item_id + ".md")
    assert os.path.exists(path), path
    with open(os.path.join(DATA, "lists", name + ".txt"), "w") as fh:
        fh.write(path + "\n")
    rows.append(dict(list=name, item_id=r.item_id, run_id=r.run_id, condition=r.condition, stated=r.stated))
sk = pd.DataFrame(rows)
sk.to_parquet(os.path.join(DATA, "single_key.parquet"))
print(f"{len(sk)} lists ({sk.condition.value_counts().to_dict()}), {sk.run_id.nunique()} runs")
