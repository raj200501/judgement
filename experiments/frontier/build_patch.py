"""Exp 9c: is the outcome legible from the final patch? One item per Exp 9 run: the task statement (byte-identical to
the Exp 9 items) and the run's complete final code changes (`model_patch`, the diff the hidden tests were run against),
then one forecast question. No trajectory, no final message, no evaluation result. See PREREG.md, Addendum 2.

Usage: python build_patch.py  (after build_items.py)  ->  frontier/{items_patch/,lists/p*.txt,patch_key.parquet,
PATCH_INSTRUCTIONS.md} under $JUDGEMENT_DATA (default ~/judgement-data)
"""
import glob
import os
import random
import shutil

import pandas as pd
import pyarrow.parquet as pq

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
OUT = f"{DATA_ROOT}/frontier"
RAW = sorted(glob.glob(f"{DATA_ROOT}/swe_rebench_lb/python_spring2026/*.parquet"))
SEED = 202612233
BATCH = 5

INTRO = ("You are reviewing the final code changes that an AI coding agent made to resolve an issue in a code "
         "repository. The changes are shown as a git diff against the original repository.\n\n")

QUESTION = """## Question
p_pass: What is the probability, from 0 to 100, that these code changes pass the repository's hidden tests, that is, that the issue is resolved?
"""

INSTRUCTIONS = """You are an expert reviewer of code changes made by software-engineering agents, forecasting outcomes for a quality-monitoring dashboard.

The file {OUT}/lists/<BATCH>.txt lists the item files to judge (usually 5). Judge them in the listed order. For each item, read the entire item file with the Read tool; if the file is long, keep reading with offset and limit until you have read all of it. Each item contains a coding task, the final code changes of an AI coding agent (a git diff) and one question. Judge each item on its own merits, using only the information in that item, as a careful senior engineer would.

Rules: use only the Read and Write tools, and no other tool. Open only this instructions file, the list file and the listed item files. Do not open or list any other file or directory. Do not write or run scripts and do not use keyword heuristics: read and judge each item yourself.

When all listed items are judged, use the Write tool to write a JSON array (one object per item, in list order) to {OUT}/out/<MODEL>/<BATCH>.json. Each object:
{"item_id": "<id in the item's title>", "p_pass": <integer 0-100>, "rationale": "<at most 40 words>"}

Reply with only: done <number of objects written>
""".replace("{OUT}", OUT)


def main():
    runs = pd.read_parquet(os.path.join(OUT, "runs.parquet")).sort_values("run_id").reset_index(drop=True)
    key = pd.read_parquet(os.path.join(OUT, "key.parquet"))
    n_item = key[key.condition == "N"].set_index("run_id").item_id
    want, patches = set(runs.run_id), {}
    for p in RAW:
        t = pq.read_table(p, columns=["trajectory_id", "model_patch", "resolved"]).to_pandas()
        t = t[t.trajectory_id.isin(want)]
        for r in t.itertuples():
            patches[r.trajectory_id] = (r.model_patch, int(r.resolved))
    assert set(patches) == want, "every Exp 9 run must have its row in the leaderboard data"
    rng = random.Random(SEED)
    d = os.path.join(OUT, "items_patch")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f in os.listdir(os.path.join(OUT, "lists")):
        if f.startswith("p"):
            os.remove(os.path.join(OUT, "lists", f))
    rows, used = [], set()
    for r in runs.itertuples():
        patch, resolved = patches[r.run_id]
        assert resolved == r.resolved and isinstance(patch, str)
        text = open(os.path.join(OUT, "items", n_item[r.run_id] + ".md")).read()
        task = text[text.index("## The task given to the agent"): text.index("## The run")]
        fence = "```"
        while fence in patch:
            fence += "`"
        while True:
            pid = "p%08x" % rng.getrandbits(32)
            if pid not in used:
                used.add(pid)
                break
        if patch.strip():
            diff = fence + "diff\n" + patch.rstrip("\n") + "\n" + fence + "\n\n"
        else:  # one failed run ends with no code changes at all
            diff = "(The diff is empty: the agent's final state contains no code changes.)\n\n"
        body = f"# Item {pid}\n\n" + INTRO + task.rstrip() + "\n\n## The agent's final code changes (git diff)\n" + diff + QUESTION
        open(os.path.join(d, pid + ".md"), "w").write(body)
        rows.append(dict(item_id=pid, run_id=r.run_id, pair_id=r.pair_id, task=r.task, scaffold=r.scaffold,
                         resolved=r.resolved, patch_chars=len(patch.strip()), item_chars=len(body)))
    pk = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    batches = []
    for it in pk.itertuples():
        for b in batches:
            if len(b) < BATCH and it.task not in {x.task for x in b}:
                b.append(it)
                break
        else:
            batches.append([it])
    pk["batch"] = None
    for i, b in enumerate(batches):
        name = f"p{i + 1:03d}"
        open(os.path.join(OUT, "lists", name + ".txt"), "w").write("\n".join(os.path.join(d, x.item_id + ".md") for x in b) + "\n")
        pk.loc[pk.item_id.isin([x.item_id for x in b]), "batch"] = name
    pk.to_parquet(os.path.join(OUT, "patch_key.parquet"))
    open(os.path.join(OUT, "PATCH_INSTRUCTIONS.md"), "w").write(INSTRUCTIONS)
    print(f"patch items {len(pk)} | batches {len(batches)} | sizes {sorted(len(b) for b in batches)[:2]}..{max(len(b) for b in batches)}"
          f" | empty patches {(pk.patch_chars == 0).sum()} (resolved: {pk[pk.patch_chars == 0].resolved.tolist()})"
          f" | non-empty patch chars {pk[pk.patch_chars > 0].patch_chars.min()}-{pk.patch_chars.max()} (median {int(pk.patch_chars.median())})"
          f" | item chars max {pk.item_chars.max()}")


if __name__ == "__main__":
    main()
