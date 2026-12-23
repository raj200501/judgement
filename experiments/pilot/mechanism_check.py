"""Mechanism check for 'create_repro hurts': at the same branch nodes, compare downstream exit_context rate, steps, syntax-error edits."""
import pandas as pd, numpy as np, re
from collections import defaultdict
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
KEEP_ALL = os.environ.get("KEEP_ALL", "1") == "1"  # include ALL branch nodes (mixed-only selection conditions on the outcome)
cs = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet")
ft = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet", columns=["exit_status","n_steps","n_syntax_err_edits","n_edits","target"])
cs = cs.reset_index(drop=True); ft = ft.reset_index(drop=True)
cs["exit_ctx"] = ft.exit_status.str.contains("exit_context").astype(float).values
cs["steps"] = ft.n_steps.values; cs["synerr"] = ft.n_syntax_err_edits.values
cs["ctx"] = cs.instance_id + "|" + cs.issue_h + "|" + cs.sys_h + "|" + cs.model_name
rows = []
for ctx, g in cs.groupby("ctx"):
    if len(g) < 4: continue
    seqs = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    ys = g.target.values.astype(float); idxs = g.index.values
    nodes = {(): list(range(len(seqs)))}
    for d in range(12):
        new = {}
        for pref, idx in nodes.items():
            ch = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > d: ch[seqs[i][d]].append(i)
            if len(ch) >= 2 and (KEEP_ALL or 0 < ys[idx].mean() < 1):
                nid = f"{ctx}#{d}#{hash(pref)}"
                for a, v in ch.items():
                    isrepro = a[0].startswith("create") and re.search(r"repro|bug|issue|test", a[0], re.I) is not None
                    for i in v: rows.append(dict(node=nid, task=ctx, repro=float(isrepro), row=idxs[i]))
            for a, v in ch.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new
R = pd.DataFrame(rows).merge(cs[["exit_ctx","steps","synerr","target"]], left_on="row", right_index=True)
R["y"] = R.target.astype(float)
for out in ["y","exit_ctx","steps","synerr"]:
    yd = R[out] - R.groupby("node")[out].transform("mean"); bd = R.repro - R.groupby("node").repro.transform("mean")
    den = (bd**2).sum(); beta = (bd*yd).sum()/den; res = yd - beta*bd
    se = np.sqrt(((bd*res).groupby(R.task).sum()**2).sum())/den
    print(f"effect of choosing create_repro next on {out:9s}: {beta:+.4f} (se {se:.4f}, z {beta/se:+.2f})")
