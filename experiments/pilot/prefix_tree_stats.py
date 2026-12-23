"""How often do multiple attempts on the same task share an identical action+observation prefix and then diverge?
Such branch points are natural experiments created by LLM sampling randomness."""
import pandas as pd, numpy as np
from collections import defaultdict
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet")
print("distinct system prompts:", df.sys_h.nunique(), " distinct issue texts per instance (max):", df.groupby("instance_id").issue_h.nunique().max())
# group by (instance, issue_h, sys_h, model) to ensure identical starting context
df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
stats = defaultdict(int)
branch_rows = []
for ctx, g in df.groupby("ctx"):
    if len(g) < 2: continue
    stats["groups>=2"] += 1
    # trie over steps: key = tuple of (cmd, obsh) up to t
    seqs = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    ys = g.target.values.astype(float)
    models = g.model_name.values
    # iterate depth-wise: nodes = dict prefix->indices
    nodes = {(): list(range(len(seqs)))}
    depth = 0
    while nodes and depth < 60:
        new = {}
        for pref, idx in nodes.items():
            children = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > depth:
                    children[seqs[i][depth]].append(i)
            # count branch point if >=2 distinct children each with >=1 traj (and node has >=2 traj)
            if len(children) >= 2:
                sizes = sorted([len(v) for v in children.values()], reverse=True)
                branch_rows.append(dict(ctx=ctx, depth=depth, n=len(idx), k=len(children), sizes=sizes[:5],
                                        node_sr=ys[idx].mean(), child_sr=[ys[v].mean() for v in children.values()][:5]))
            for a, v in children.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new; depth += 1
B = pd.DataFrame(branch_rows)
print(dict(stats))
print("branch points total:", len(B))
B["n_children_ge2"] = B.sizes.apply(lambda s: sum(x >= 2 for x in s))
B["informative"] = B.node_sr.between(0.001, 0.999)
print("branch points with >=2 children of size>=2:", (B.n_children_ge2 >= 2).sum())
print("... and mixed outcomes at node:", ((B.n_children_ge2 >= 2) & B.informative).sum())
print("depth distribution of informative branch points:", B[(B.n_children_ge2>=2)&B.informative].depth.describe().to_dict())
print("distinct tasks with informative branch points:", B[(B.n_children_ge2>=2)&B.informative].ctx.nunique())
print("node size of informative bps:", B[(B.n_children_ge2>=2)&B.informative].n.describe().to_dict())
B.to_pickle(f"{DATA_ROOT}/derived/nebius_branchpoints.pkl")
