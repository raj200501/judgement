"""Same-outcome twins (A/A placebo for the twin invariance test): two runs of the same task by the same model that share
an identical action+observation prefix of >= MIN_K steps, then diverge, with the SAME final outcome (both resolved or
both not). Same rule as experiments/twins/find_twins.py otherwise (greedy by longest shared prefix, distinct members)."""
import sys, pandas as pd
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
MIN_K = int(sys.argv[1]) if len(sys.argv) > 1 else 4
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
    if len(g) < 2: continue
    S = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    rows, ys, lens = g.row.values, g.target.values.astype(int), [len(s) for s in S]
    for yv in (0, 1):
        idx = [i for i in range(len(g)) if ys[i] == yv]
        best = []
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                k = shared_len(S[i], S[j])
                if k >= MIN_K and k < min(lens[i], lens[j]):
                    best.append((k, i, j))
        used = set()
        for k, i, j in sorted(best, reverse=True):
            if i in used or j in used: continue
            used.update([i, j])
            pairs.append(dict(ctx=ctx, instance_id=g.instance_id.iloc[0], model=g.model_name.iloc[0], k_shared=k, y=yv,
                              row_a=int(rows[i]), row_b=int(rows[j]), len_a=lens[i], len_b=lens[j]))
P = pd.DataFrame(pairs)
print("same-outcome twin pairs:", len(P), " tasks:", P.instance_id.nunique(), " by outcome:", P.y.value_counts().to_dict())
P.to_parquet(f"{DATA_ROOT}/derived/same_twins.parquet"); print("saved")
