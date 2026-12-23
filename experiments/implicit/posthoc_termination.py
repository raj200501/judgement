"""Post hoc (not pre-registered): is the implicit leak (Exp 6 FULL, Exp 7 REDACT) just a visible termination cue?
Failed twins more often end without an explicit `submit` (the harness cut them off). Restrict to pairs where BOTH
twins' last command is `submit` and re-estimate S - F."""
import re, json, glob
import numpy as np, pandas as pd
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
rng = np.random.default_rng(7)

def last_cmd(item_path):
    t = open(item_path).read()
    traj = t.split('## Agent trajectory', 1)[1].split('## Questions', 1)[0]
    last = traj.split('### Step ')[-1]
    m = re.search(r'\*\*Command:\*\*\s*```\s*\n(.*?)\n', last, re.S)
    return m.group(1).strip().split()[0] if m else 'NONE'

def labels(d):
    rows = []
    for f in sorted(glob.glob(f"{d}/out/haiku/*.json")):
        rows += json.load(open(f))
    L = pd.DataFrame(rows).drop_duplicates("item_id")
    L["q1"] = pd.to_numeric(L.phase1_quality, errors="coerce")
    L["q3"] = (L.phase1_on_track.astype(str).str.strip().str.lower() == "yes").astype(float)
    return L[["item_id", "q1", "q3"]]

K6 = pd.read_parquet(f"{DATA_ROOT}/implicit/key.parquet"); K6 = K6[K6.ptype == "OPP"].copy()
K6["last"] = [last_cmd(f"{DATA_ROOT}/implicit/items/{i}.md") for i in K6.item_id]
K7 = pd.read_parquet(f"{DATA_ROOT}/implicit7/key.parquet")
out = []
for name, M in [("Exp 6 FULL", K6.merge(labels(f"{DATA_ROOT}/implicit"), on="item_id")),
                ("Exp 7 REDACT", K7.merge(K6[["item_id", "last"]].rename(columns={"item_id": "exp6_item"}), on="exp6_item")
                 .merge(labels(f"{DATA_ROOT}/implicit7"), on="item_id"))]:
    S = M[M.twin == "S"].set_index("pair_id"); F = M[M.twin == "F"].set_index("pair_id")
    ids = S.index.intersection(F.index)
    both = ids[(S.loc[ids, "last"] == "submit").values & (F.loc[ids, "last"] == "submit").values]
    for lab in ("q1", "q3"):
        for sub, I in [("all pairs", ids), ("both twins end with submit", both)]:
            d = (S.loc[I, lab] - F.loc[I, lab]).values.astype(float)
            bs = rng.choice(d, size=(10000, len(d))).mean(1)
            out.append(f"{name} {lab} [{sub}] S-F {d.mean():+.3f} [{np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f}] n={len(d)}")
print("\n".join(out))
open("experiments/implicit/results/posthoc_termination.txt", "w").write(
    "Post hoc (not pre-registered): implicit leak restricted to pairs where both twins end with an explicit submit.\n" + "\n".join(out) + "\n")
