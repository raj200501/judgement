"""Find 'trajectory twins': two runs of the same task by the same model that share an identical action+observation
prefix of >= MIN_K steps, then diverge, with different final outcomes (one resolved, one not).
Any judge-label difference about the SHARED prefix is an error by construction (hindsight leakage)."""
import pandas as pd, numpy as np, itertools, json, sys
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
MIN_K = int(sys.argv[1]) if len(sys.argv) > 1 else 3
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet").reset_index().rename(columns={"index": "row"})
df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
def shared_len(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y: break
        n += 1
    return n
pairs = []
for ctx, g in df.groupby("ctx"):
    if g.target.nunique() < 2: continue
    S = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    rows, ys, lens = g.row.values, g.target.values, [len(s) for s in S]
    succ = [i for i in range(len(g)) if ys[i]]; fail = [i for i in range(len(g)) if not ys[i]]
    best = []
    for i in succ:
        for j in fail:
            k = shared_len(S[i], S[j])
            if k >= MIN_K and k < min(lens[i], lens[j]):
                best.append((k, i, j))
    # keep, per task, pairs with distinct members (greedy by longest shared prefix)
    used = set()
    for k, i, j in sorted(best, reverse=True):
        if i in used or j in used: continue
        used.update([i, j])
        pairs.append(dict(ctx=ctx, instance_id=g.instance_id.iloc[0], model=g.model_name.iloc[0], k_shared=k,
                          row_success=int(rows[i]), row_fail=int(rows[j]), len_success=lens[i], len_fail=lens[j]))
P = pd.DataFrame(pairs)
print("twin pairs:", len(P), " tasks:", P.instance_id.nunique(), " models:", P.model.value_counts().to_dict())
print("shared-prefix length:", P.k_shared.describe().round(1).to_dict())
P.to_parquet(f"{DATA_ROOT}/derived/twin_pairs.parquet"); print("saved")
