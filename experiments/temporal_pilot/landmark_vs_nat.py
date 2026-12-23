"""Held-out validation (pilot protocol): which estimator, fit on TRAIN tasks, predicts the node-demeaned outcome at branch nodes of HELD-OUT tasks?
Adds: landmark within-task estimator (action class taken AT step t, among runs alive at t; strata task x t) and placebo-free ever-exposure."""
import pandas as pd, numpy as np, re
from collections import defaultdict
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet")
df = df[df.model_name=="swe-agent-llama-70b"].reset_index(drop=True)
df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h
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
classes = ["create_repro","search","navigate","edit","shell_inspect","run_python","create_other","other"]
rows=[]; traj_rows=[]; lm_rows=[]
for ctx, g in df.groupby("ctx"):
    seqs = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    ys = g.target.values.astype(float)
    for i, s in enumerate(seqs):
        acs = [aclass(a[0]) for a in s]
        traj_rows.append(dict(task=ctx, y=ys[i], L=len(s), **{f"has_{k}": (k in acs) for k in classes}))
        for t in range(min(len(s)-1, 15)):   # landmark at t: run alive at t (has a step t and continues), exposure = class at step t
            lm_rows.append(dict(task=ctx, t=t, y=ys[i], a=acs[t]))
    if len(g) < 4: continue
    nodes = {(): list(range(len(seqs)))}
    for d in range(12):
        new = {}
        for pref, idx in nodes.items():
            ch = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > d: ch[seqs[i][d]].append(i)
            if len(ch) >= 2 and 0 < ys[idx].mean() < 1:
                nid = f"{ctx}#{d}#{hash(pref)}"
                for a, v in ch.items():
                    for i in v: rows.append(dict(node=nid, task=ctx, aclass=aclass(a[0]), y=ys[i]))
            for a, v in ch.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new
R = pd.DataFrame(rows); T = pd.DataFrame(traj_rows); LM = pd.DataFrame(lm_rows)
LM["g"] = LM.task + "#" + LM.t.astype(str)
print("branch rows", len(R), "landmark rows", len(LM), "traj", len(T))
tasks = np.array(sorted(set(R.task.tolist())), dtype=object); rng = np.random.default_rng(1); rng.shuffle(tasks)
fold = {t: i % 5 for i, t in enumerate(tasks)}
R["fold"] = R.task.map(fold); T["fold"] = T.task.map(fold).fillna(-1); LM["fold"] = LM.task.map(fold).fillna(-1)
def fe(y, b, g):
    yd = y - y.groupby(g).transform("mean"); bd = b - b.groupby(g).transform("mean"); den = (bd**2).sum()
    return (bd*yd).sum()/den if den > 0 else 0.0
res = defaultdict(list); ests_all = defaultdict(dict)
for f in range(5):
    tr = R[R.fold != f]; te = R[R.fold == f]; Ttr = T[T.fold != f]; Ltr = LM[LM.fold != f]
    est = {k:{} for k in ["node_FE(natural exp.)","naive_ever","within_task_ever","landmark_within","landmark_naive"]}
    for a in classes:
        b = (tr.aclass == a).astype(float); est["node_FE(natural exp.)"][a] = fe(tr.y, b, tr.node)
        hb = Ttr[f"has_{a}"].astype(float)
        est["naive_ever"][a] = Ttr.y[hb==1].mean() - Ttr.y[hb==0].mean() if 0 < hb.mean() < 1 else 0.0
        est["within_task_ever"][a] = fe(Ttr.y, hb, Ttr.task)
        lb = (Ltr.a == a).astype(float)
        est["landmark_within"][a] = fe(Ltr.y, lb, Ltr.g)
        est["landmark_naive"][a] = fe(Ltr.y, lb, Ltr.t.astype(str))
    for name, e in est.items():
        p = te.aclass.map(e).fillna(0.0)
        pd_ = p - p.groupby(te.node).transform("mean"); yd = te.y - te.y.groupby(te.node).transform("mean")
        slope = (pd_*yd).sum()/(pd_**2).sum(); corr = np.corrcoef(pd_, yd)[0,1]
        res[name].append((slope, corr))
        for a in classes: ests_all[name].setdefault(a, []).append(e[a])
for name, v in res.items():
    v = np.array(v); print(f"{name:24s} held-out slope {v[:,0].mean():+.3f} ± {v[:,0].std():.3f}   corr {v[:,1].mean():+.4f} ± {v[:,1].std():.4f}")
E = pd.DataFrame({n: {a: np.mean(v) for a, v in d.items()} for n, d in ests_all.items()})
print((E*100).round(2).to_string())
