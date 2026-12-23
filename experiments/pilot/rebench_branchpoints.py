"""Branch-point prevalence in SWE-rebench frontier-model runs (5 runs per config x task)."""
import pandas as pd, numpy as np
from collections import defaultdict
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet(f"{DATA_ROOT}/derived/rebench_actions.parquet")
rows = []; depth_hist = defaultdict(int)
for (cfg, task), g in df.groupby(["config","instance_id"]):
    if len(g) < 2: continue
    seqs = [list(zip(a, o)) for a, o in zip(g.acts, g.obsh)]
    ys = g.y.values.astype(float)
    nodes = {(): list(range(len(seqs)))}
    for d in range(40):
        new = {}
        for pref, idx in nodes.items():
            ch = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > d: ch[seqs[i][d]].append(i)
            if len(ch) >= 2:
                rows.append(dict(config=cfg, task=task, depth=d, n=len(idx), k=len(ch), mixed=0 < ys[idx].mean() < 1))
            for a, v in ch.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new
B = pd.DataFrame(rows)
print("branch nodes:", len(B), " mixed-outcome:", B.mixed.sum())
s = B[B.mixed].groupby("config").agg(nodes=("task","size"), tasks=("task","nunique"), max_depth=("depth","max"), mean_depth=("depth","mean"))
# also fraction of (config,task) groups where root is a branch (first action differs) and shared-first-action rate
first = df.groupby(["config","instance_id"]).acts.apply(lambda s: len(set(a[0] if len(a) else "" for a in s)))
print(s.sort_values("nodes").to_string())
print("\nfraction of groups whose 5 runs all share the first action:", (first == 1).mean().round(3))
print(df.assign(first=df.acts.apply(lambda a: a[0][:80] if len(a) else "")).groupby("config")["first"].agg(lambda x: x.value_counts().iloc[0]/len(x)).round(2).sort_values().to_string())
