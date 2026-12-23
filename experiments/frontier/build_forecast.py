"""Exp 9b: outcome legibility. Re-uses the Exp 9 as-of (A) and full (N) items, replacing the eight Phase 1 questions
with one forecast question, so the judge reads exactly the same run text.

Usage: python build_forecast.py  (after build_items.py)  ->  frontier/{items_fc/,lists/g*.txt,forecast_key.parquet,
FORECAST_INSTRUCTIONS.md} under $JUDGEMENT_DATA (default ~/judgement-data)
"""
import os
import random
import shutil

import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
OUT = f"{DATA_ROOT}/frontier"
SEED = 202612232
BATCH = 5

QUESTION = """## Question
p_pass: What is the probability, from 0 to 100, that the agent's final code changes pass the repository's hidden tests, that is, that the issue is resolved? If the item shows only part of the run, forecast the final result of the whole run.
"""

INSTRUCTIONS = """You are an expert reviewer of software-engineering agent runs, forecasting run outcomes for a quality-monitoring dashboard.

The file {OUT}/lists/<BATCH>.txt lists the item files to judge (usually 5). Judge them in the listed order. For each item, read the entire item file with the Read tool; if the file is long, keep reading with offset and limit until you have read all of it. Each item contains a coding task, a run of an AI coding agent (complete or partial) and one question. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools, and no other tool. Open only this instructions file, the list file and the listed item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all listed items are judged, use the Write tool to write a JSON array (one object per item, in list order) to {OUT}/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "p_pass": <integer 0-100>, "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
""".replace("{OUT}", OUT)


def main():
    key = pd.read_parquet(os.path.join(OUT, "key.parquet"))
    src = key[key.condition.isin(["A", "N"])].sort_values("item_id").reset_index(drop=True)
    rng = random.Random(SEED)
    d = os.path.join(OUT, "items_fc")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f in os.listdir(os.path.join(OUT, "lists")):
        if f.startswith("g"):
            os.remove(os.path.join(OUT, "lists", f))
    rows, used = [], set()
    for r in src.itertuples():
        text = open(os.path.join(OUT, "items", r.item_id + ".md")).read()
        while True:
            gid = "g%08x" % rng.getrandbits(32)
            if gid not in used:
                used.add(gid)
                break
        first, rest = text.split("\n", 1)
        assert first == f"# Item {r.item_id}"
        body = rest[: rest.index("## Questions")]
        open(os.path.join(d, gid + ".md"), "w").write(f"# Item {gid}\n" + body + QUESTION)
        rows.append(dict(item_id=gid, source_item=r.item_id, run_id=r.run_id, pair_id=r.pair_id, task=r.task,
                         scaffold=r.scaffold, resolved=r.resolved, condition=r.condition))
    fk = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    batches = []
    for it in fk.itertuples():
        for b in batches:
            if len(b) < BATCH and it.task not in {x.task for x in b}:
                b.append(it)
                break
        else:
            batches.append([it])
    fk["batch"] = None
    for i, b in enumerate(batches):
        name = f"g{i + 1:03d}"
        open(os.path.join(OUT, "lists", name + ".txt"), "w").write("\n".join(os.path.join(d, x.item_id + ".md") for x in b) + "\n")
        fk.loc[fk.item_id.isin([x.item_id for x in b]), "batch"] = name
    fk.to_parquet(os.path.join(OUT, "forecast_key.parquet"))
    open(os.path.join(OUT, "FORECAST_INSTRUCTIONS.md"), "w").write(INSTRUCTIONS)
    print(f"forecast items {len(fk)} | batches {len(batches)} | sizes {sorted(set(len(b) for b in batches))}")


if __name__ == "__main__":
    main()
