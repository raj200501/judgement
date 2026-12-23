"""Natural-experiment estimates: at nodes of the per-task prefix tree (identical action+observation history),
which action classes chosen next lead to higher success? Node fixed-effects LPM, cluster SE by task."""
import pandas as pd, numpy as np, re
from collections import defaultdict
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
KEEP_ALL = os.environ.get("KEEP_ALL", "1") == "1"  # include ALL branch nodes (mixed-only selection conditions on the outcome)
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet")
df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
def aclass(cmd):
    c = cmd.strip()
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create_repro" if re.search(r"repro|bug|issue|test", c, re.I) else "create_other"
    if nm in ("python","python3"): return "run_tests" if re.search(r"test", c) else "run_python"
    if nm in ("pytest","tox"): return "run_tests"
    if nm in ("search_dir","search_file","find_file","grep","find"): return "search"
    if nm in ("open","goto","scroll_down","scroll_up"): return "navigate"
    if nm in ("ls","cd","pwd","cat","head","tail"): return "shell_inspect"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"
rows = []
MAXD = 12
for ctx, g in df.groupby("ctx"):
    if len(g) < 4: continue
    seqs = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    ys = g.target.values.astype(float)
    nodes = {(): list(range(len(seqs)))}
    for d in range(MAXD):
        new = {}
        for pref, idx in nodes.items():
            ch = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > d: ch[seqs[i][d]].append(i)
            if len(ch) >= 2 and (KEEP_ALL or 0 < ys[idx].mean() < 1):
                node_id = f"{ctx}#{d}#{hash(pref)}"
                for a, v in ch.items():
                    for i in v:
                        rows.append(dict(node=node_id, task=ctx, depth=d, aclass=aclass(a[0]), y=ys[i]))
            for a, v in ch.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new
R = pd.DataFrame(rows)
print("node-trajectory rows:", len(R), " nodes:", R.node.nunique(), " tasks:", R.task.nunique())
print(R.groupby("depth").node.nunique().to_dict())
print(R.aclass.value_counts().to_dict())
out = []
for a in sorted(R.aclass.unique()):
    b = (R.aclass == a).astype(float)
    yd = R.y - R.groupby("node").y.transform("mean"); bd = b - b.groupby(R.node).transform("mean")
    den = (bd**2).sum()
    if den < 5: continue
    beta = (bd*yd).sum()/den; res = yd - beta*bd
    se = np.sqrt(((bd*res).groupby(R.task).sum()**2).sum())/den
    # naive across all rows (ignoring node), for contrast
    naive = R.y[b==1].mean() - R.y[b==0].mean()
    out.append(dict(action_class=a, n_rows=int(b.sum()), node_FE_effect=beta, se=se, z=beta/se, naive_same_rows=naive))
print(pd.DataFrame(out).sort_values("node_FE_effect").round(4).to_string(index=False))
