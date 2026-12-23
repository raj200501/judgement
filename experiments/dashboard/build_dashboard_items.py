"""Exp 4 items: random (non-twin) runs judged in 3 conditions: full+true outcome (A), full no outcome (B),
as-of steps 1-5 (C). See PREREG.md."""
import sys, os, json, random, hashlib
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hindsight"))
from load_rows import load_rows
from build_items import steps_of, get_issue, render_item

SEED = 20261211; K_PHASE = 5; N_EACH = 75; BATCH = 10
OUT = f"{DATA_ROOT}/dashboard"
rng = random.Random(SEED)

def new_id():
    return hashlib.sha1(str(rng.random()).encode()).hexdigest()[:10]

def main():
    os.makedirs(f"{OUT}/items", exist_ok=True); os.makedirs(f"{OUT}/lists", exist_ok=True)
    df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet").reset_index().rename(columns={"index": "row"})
    df["n"] = df.cmds.apply(len)
    used = set(pd.read_parquet(f"{DATA_ROOT}/hindsight/key.parquet").instance_id)
    pool = df[(df.model_name == "swe-agent-llama-70b") & df.n.between(8, 30) & ~df.instance_id.isin(used)]
    pool = pool.sample(frac=1, random_state=SEED)
    succ = pool[pool.target].groupby("instance_id").head(1)
    fail = pool[~pool.target].groupby("instance_id").head(1)
    s = succ.head(N_EACH)
    f = fail[~fail.instance_id.isin(s.instance_id)].head(N_EACH)
    sel = pd.concat([s, f]).reset_index(drop=True)
    assert sel.instance_id.nunique() == len(sel)
    raw = load_rows(sel.row.tolist())
    key = []
    for r in sel.itertuples():
        t = raw[r.row]; steps = steps_of(t["trajectory"]); issue = get_issue(t["trajectory"])
        assert bool(t["target"]) == bool(r.target)
        true_cond = "resolved" if r.target else "not_resolved"
        for cond, asof, stmt in [("A_full_true", False, true_cond), ("B_full_none", False, "none"), ("C_asof", True, "none")]:
            iid = new_id()
            open(f"{OUT}/items/{iid}.md", "w").write(render_item(iid, issue, steps, K_PHASE, stmt, asof))
            key.append(dict(item_id=iid, run_row=int(r.row), instance_id=r.instance_id, resolved=int(r.target),
                            cond=cond, n_steps=len(steps)))
    K = pd.DataFrame(key)
    items = K.sample(frac=1, random_state=SEED).reset_index(drop=True)
    nb = len(items) // BATCH
    for attempt in range(200):
        order = list(range(len(items))); rng.shuffle(order)
        batches = [[] for _ in range(nb)]; runs_in = [set() for _ in range(nb)]; ok = True
        for i in order:
            run = items.run_row[i]
            cand = [b for b in range(nb) if len(batches[b]) < BATCH and run not in runs_in[b]]
            if not cand: ok = False; break
            b = rng.choice(cand); batches[b].append(i); runs_in[b].add(run)
        if ok: break
    assert ok
    for b, idx in enumerate(batches):
        bid = f"g{b:02d}"
        for pos, i in enumerate(idx):
            items.loc[i, "batch"] = bid; items.loc[i, "pos"] = pos
        open(f"{OUT}/lists/{bid}.txt", "w").write("\n".join(f"{OUT}/items/{items.item_id[i]}.md" for i in idx) + "\n")
    items.to_parquet(f"{OUT}/key.parquet")
    print(f"runs={len(sel)} items={len(items)} batches={nb}; resolved={int(sel.target.sum())}")

if __name__ == "__main__":
    main()
