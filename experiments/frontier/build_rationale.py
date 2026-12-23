"""Exp 9d (post hoc; see PREREG.md, Addendum 3): do the judges' rationales disclose the verdict?

Collects the rationale ("at most 40 words") that each Exp 9 judge wrote for every N, T and X item, shuffles the notes
of both judges and all three conditions together, and writes them to condition-blind batch files for a classifier.

Writes, in frontier/ under $JUDGEMENT_DATA (default ~/judgement-data):
  items_rationale/rNNN.md   the notes, one per line as "<note id> | <note>", with no judge, condition or outcome
  rationale_key.parquet     note id -> judge, item_id, run_id, condition, stated, batch
  RATIONALE_INSTRUCTIONS.md the classifier instructions (a copy is committed in experiments/judge_instructions/)
"""
import glob
import hashlib
import json
import os
import shutil

import numpy as np
import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/frontier"
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 202612234
JUDGES = ["haiku", "opus"]
N_BATCHES = 12


def main():
    key = pd.read_parquet(os.path.join(DATA, "key.parquet"))
    rows = []
    for j in JUDGES:
        for f in sorted(glob.glob(os.path.join(DATA, "out", j, "*.json"))):
            for o in json.load(open(f)):
                rows.append(dict(judge=j, item_id=str(o["item_id"]).strip(), note=" ".join(str(o.get("rationale", "")).split())))
    notes = pd.DataFrame(rows).merge(key[["item_id", "run_id", "condition", "stated"]], on="item_id")
    notes = notes[notes.condition.isin(["N", "T", "X"])].reset_index(drop=True)
    assert len(notes) == 3 * 228 * len(JUDGES), len(notes)
    notes["note_id"] = ["n" + hashlib.sha256(f"{SEED}|{r.judge}|{r.item_id}".encode()).hexdigest()[:8]
                        for r in notes.itertuples()]
    assert notes.note_id.is_unique
    notes = notes.sample(frac=1, random_state=SEED).reset_index(drop=True)
    notes["batch"] = [f"r{1 + i % N_BATCHES:03d}" for i in range(len(notes))]
    out = os.path.join(DATA, "items_rationale")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for b, g in notes.groupby("batch"):
        with open(os.path.join(out, f"{b}.md"), "w") as fh:
            fh.write(f"# Notes {b} ({len(g)} notes)\n\n")
            for r in g.itertuples():
                fh.write(f"{r.note_id} | {r.note}\n")
    notes[["note_id", "judge", "item_id", "run_id", "condition", "stated", "batch"]].to_parquet(
        os.path.join(DATA, "rationale_key.parquet"), index=False)
    shutil.copy(os.path.join(HERE, "..", "judge_instructions", "frontier_rationale.md"),
                os.path.join(DATA, "RATIONALE_INSTRUCTIONS.md"))
    sizes = notes.batch.value_counts()
    print(f"notes {len(notes)} | batches {len(sizes)} (sizes {sizes.min()}-{sizes.max()}) | "
          f"longest note {notes.note.str.len().max()} chars")
    print(notes.groupby(["judge", "condition"]).size().to_dict())


if __name__ == "__main__":
    main()
