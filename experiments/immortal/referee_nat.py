"""(d) Natural-experiment referee (PREREG section d).

At a branch node, sibling runs of the same context share an identical command+observation history and then take
different next actions. Outcome differences between the branches estimate the causal value of the action for this
agent (hindsight_audit.natural_experiments). We include ALL nodes, with no mixed-outcome filter. We ask whether the
landmark estimates move toward these natural-experiment (NE) estimates, compared with the within-task "ever"
estimates.
Writes results/referee_mapped.csv, results/referee_classes.csv, results/referee_heldout.csv and
results/referee_nat.txt.
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.compute as pc
from common import (setup, class_onsets, class_at_step, FEDesign, Estimators, CLASSES, CLS_CODE, aclass, STATE_DROP,
                    RES, REPO, DERIVED, MODEL, rng_for, fmt_table)
sys.path.insert(0, REPO)
from hindsight_audit.trajectory import Step, Trajectory
from hindsight_audit.twins import branch_nodes, BranchNode
from hindsight_audit.natural_experiments import node_effects, joint_effects, heldout_calibration

MAXD = 12
MAPPED = [("created_repro", "create_repro", True), ("n_search>=6", "search", True), ("edits>=3", "edit", True),
          ("python_runs>=3", "run_python", False), ("ran_tests", "run_tests", False)]
t0 = time.time()
lines = []
def out(s=""):
    print(s, flush=True); lines.append(s)

pop, S, ons, est = setup()
n = len(pop); y = pop.y.values; L = pop.L.values; task = pop.task.values

# ---------------- primary node set: full prefix trie, all nodes ----------------
tab = pq.read_table(os.path.join(DERIVED, "nebius_cmdseq.parquet"), columns=["cmds", "obsh"])
cm = pc.list_slice(tab.column("cmds"), 0, MAXD).to_pylist(); ob = pc.list_slice(tab.column("obsh"), 0, MAXD).to_pylist()
del tab
ctx_n = pop.ctx.map(pop.ctx.value_counts()).values
use = np.flatnonzero(ctx_n >= 4)
trajs = [Trajectory(id=int(i), group=pop.ctx.iat[i], outcome=float(y[i]),
                    steps=[Step(c, o) for c, o in zip(cm[pop.row.iat[i]], ob[pop.row.iat[i]])]) for i in use]
del cm, ob
nodes = branch_nodes(trajs, max_depth=MAXD)
NE, R = node_effects(trajs, nodes, classify=lambda k: aclass(k[0]))
J = joint_effects(R)
out(f"(d) primary node set: {len(nodes)} branch nodes (all, no outcome filter), {len(R)} node-run rows, "
    f"{R.group.nunique()} contexts, {len(trajs)} runs; depth range {R.depth.min()}-{R.depth.max()} ({time.time()-t0:.0f}s)")

# ---------------- secondary node set: decision_nodes.parquet (70B, all rows) ----------------
dn = pd.read_parquet(os.path.join(DERIVED, "decision_nodes.parquet"))
dn = dn[dn.model == MODEL].reset_index(drop=True)
class _T:
    __slots__ = ("outcome",)
    def __init__(self, o): self.outcome = o
tgt = pd.read_parquet(os.path.join(DERIVED, "nebius_features.parquet"), columns=["target"]).target.values.astype(float)
alltr = [_T(v) for v in tgt]
inpop = set(pop.row.values.tolist())
assert all(set(r.rows_A) <= inpop and set(r.rows_B) <= inpop for r in dn.itertuples())
nodes1 = [BranchNode(r.ctx, int(r.depth), {(r.cmd_A, r.class_A): list(r.rows_A), (r.cmd_B, r.class_B): list(r.rows_B)})
          for r in dn.itertuples()]
NE1, R1 = node_effects(alltr, nodes1, classify=lambda k: k[1], min_rows=10)
out(f"secondary node set: decision_nodes.parquet, {len(dn)} 70B nodes (two largest different-class branches, >=3 runs each), {len(R1)} rows")

# ---------------- observational estimates with class-defined exposure ----------------
con = class_onsets(S, n)
C = class_at_step(S, n, MAXD)
pt_i = np.concatenate([np.flatnonzero(L >= t) for t in range(1, MAXD + 1)])
pt_t = np.concatenate([np.full(int((L >= t).sum()), t) for t in range(1, MAXD + 1)])
pt_cls = C[pt_i, pt_t - 1]

def obs_class_effects(sub):
    """Per-class NAIVE/WT/LM-ever/LM-point estimates fitted on the runs in `sub` (population indices)."""
    e = Estimators(y[sub], L[sub], task[sub])
    m = np.isin(pt_i, sub)
    dp = FEDesign(task[pt_i[m]] * MAXD + (pt_t[m] - 1), task[pt_i[m]], y[pt_i[m]])
    res = {}
    for c in CLASSES:
        r = e.all(con[c][sub], with_lms=False)
        r["LM-point"] = dp.fit((pt_cls[m] == CLS_CODE[c]).astype(float))
        res[c] = r
    return res

full = obs_class_effects(np.arange(n))
ne = NE.set_index("action_class"); ne1 = NE1.set_index("action_class")
rows = []
for c in CLASSES:
    r = dict(action_class=c, ne_rows=int(ne.n_rows.get(c, 0)), NE_pp=100 * ne.effect.get(c, np.nan),
             NE_se_pp=100 * ne.se.get(c, np.nan), NE_joint_pp=100 * J.get(c, np.nan),
             NE_decnodes_pp=100 * ne1.effect.get(c, np.nan), NE_decnodes_se_pp=100 * ne1.se.get(c, np.nan),
             prev_ever=float(np.mean(con[c] <= L)))
    for k in ["NAIVE", "WT", "LM", "LM-point"]:
        b, s = full[c][k]; r[f"{k}_pp"] = 100 * b; r[f"{k}_se_pp"] = 100 * s
    rows.append(r)
CT = pd.DataFrame(rows).rename(columns={"NAIVE_pp": "NAIVE_ever_pp", "NAIVE_se_pp": "NAIVE_ever_se_pp", "WT_pp": "WT_ever_pp",
                                        "WT_se_pp": "WT_ever_se_pp", "LM_pp": "LM_ever_pp", "LM_se_pp": "LM_ever_se_pp"})
CT.to_csv(os.path.join(RES, "referee_classes.csv"), index=False)

# ---------------- primary comparison: mapped behaviors ----------------
rows = []
for b, c, primary in MAPPED:
    r = est.all(ons[b], drop=STATE_DROP.get(b))
    ne_c, ne_s = ne.effect.get(c, np.nan), ne.se.get(c, np.nan)
    wt, lm = r["WT"][0], r["LM"][0]
    rows.append(dict(behavior=b, action_class=c, primary=primary, NE_pp=100 * ne_c, NE_se_pp=100 * ne_s,
                     NE_decnodes_pp=100 * ne1.effect.get(c, np.nan), NE_decnodes_se_pp=100 * ne1.se.get(c, np.nan),
                     NAIVE_pp=100 * r["NAIVE"][0], WT_pp=100 * wt, WT_se_pp=100 * r["WT"][1], LM_pp=100 * lm,
                     LM_se_pp=100 * r["LM"][1], LMS_pp=100 * r["LM+S"][0],
                     absdiff_WT_NE=100 * abs(wt - ne_c), absdiff_LM_NE=100 * abs(lm - ne_c),
                     LM_closer=abs(lm - ne_c) < abs(wt - ne_c),
                     LM_closer_decnodes=abs(lm - ne1.effect.get(c, np.nan)) < abs(wt - ne1.effect.get(c, np.nan))))
MP = pd.DataFrame(rows)
MP.to_csv(os.path.join(RES, "referee_mapped.csv"), index=False)

# ---------------- held-out calibration, 5 folds by task ----------------
insts = np.array(sorted(pop.instance_id.unique()), dtype=object)
rng = rng_for(5); rng.shuffle(insts)
fold_of = {s: k % 5 for k, s in enumerate(insts)}
pfold = pop.instance_id.map(fold_of).values
R["fold"] = R.group.str.split("|").str[0].map(fold_of)
names = ["NE_joint", "NAIVE_ever", "WT_ever", "LM_ever", "LM_point"]
preds = {k: [] for k in names}
for k in range(5):
    sub = np.flatnonzero(pfold != k)
    oc = obs_class_effects(sub)
    eff = {"NE_joint": joint_effects(R[R.fold != k])}
    for nm, key in [("NAIVE_ever", "NAIVE"), ("WT_ever", "WT"), ("LM_ever", "LM"), ("LM_point", "LM-point")]:
        eff[nm] = {c: (0.0 if not np.isfinite(oc[c][key][0]) else oc[c][key][0]) for c in CLASSES}
    te = R[R.fold == k]
    yd = te.y - te.groupby("node").y.transform("mean")
    for nm in names:
        p = te.cls.map(eff[nm]).fillna(0.0)
        preds[nm].append(pd.DataFrame(dict(pred=p - p.groupby(te.node).transform("mean"), y=yd, group=te.group)))
    print(f"  fold {k} done ({time.time()-t0:.0f}s)", flush=True)
rows = []
for nm in names:
    P = pd.concat(preds[nm]); den = float((P.pred ** 2).sum())
    slope = float((P.pred * P.y).sum() / den); res = P.y - slope * P.pred
    se = float(np.sqrt(((P.pred * res).groupby(P.group).sum() ** 2).sum()) / den)
    rows.append(dict(estimator=nm, slope=slope, slope_se=se, corr=float(np.corrcoef(P.pred, P.y)[0, 1]), n_rows=len(P)))
HC = heldout_calibration(R.drop(columns="fold"), n_folds=5, seed=0)
rows.append(dict(estimator="NE_joint (heldout_calibration as shipped, folds by context, seed 0)", slope=HC["slope"],
                 slope_se=HC["se"], corr=np.nan, n_rows=HC["n"]))
HO = pd.DataFrame(rows)
HO.to_csv(os.path.join(RES, "referee_heldout.csv"), index=False)

# ---------------- report ----------------
out("\nPrimary comparison (behavior label vs NE effect of choosing its action class next), pp:")
out(fmt_table(MP[["behavior", "action_class", "primary", "NE_pp", "NE_se_pp", "NE_decnodes_pp", "NAIVE_pp", "WT_pp",
                  "LM_pp", "LMS_pp", "absdiff_WT_NE", "absdiff_LM_NE", "LM_closer", "LM_closer_decnodes"]], 2))
k5 = int(MP[MP.primary].LM_closer.sum())
out(f"\nC5: LM closer to NE than WT for {k5} of 3 primary pairs -> {'PASS (LM moves toward NE)' if k5 >= 2 else 'FAIL'}")
out(f"    (decision_nodes.parquet as referee: {int(MP[MP.primary].LM_closer_decnodes.sum())} of 3)")
out("\nAll classes: NE (node-FE per class, all nodes) vs observational estimates with the same class definition, pp:")
out(fmt_table(CT[["action_class", "ne_rows", "NE_pp", "NE_se_pp", "NE_joint_pp", "NE_decnodes_pp", "prev_ever",
                  "NAIVE_ever_pp", "WT_ever_pp", "LM_ever_pp", "LM-point_pp", "LM-point_se_pp"]], 2))
ok = CT[(CT.ne_rows >= 200)].dropna(subset=["NE_pp"])
for k in ["NAIVE_ever_pp", "WT_ever_pp", "LM_ever_pp", "LM-point_pp"]:
    v = ok.dropna(subset=[k])
    out(f"  {k:14s}: sign agreement with NE {np.mean(np.sign(v[k]) == np.sign(v.NE_pp)):.2f}, mean |est-NE| "
        f"{np.mean(np.abs(v[k] - v.NE_pp)):.2f}pp, corr {np.corrcoef(v[k], v.NE_pp)[0,1]:+.2f} (classes with >=200 node rows: {len(v)})")
out("\nHeld-out calibration on branch nodes of held-out tasks (slope 1 = calibrated, 0 = no predictive value):")
out(fmt_table(HO, 3))
out(f"\nruntime {time.time()-t0:.0f}s")
with open(os.path.join(RES, "referee_nat.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
