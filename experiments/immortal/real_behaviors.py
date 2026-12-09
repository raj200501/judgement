"""(c) Real behaviors (PREREG section c): NAIVE, WT, LM, LM+S with 95% cluster-robust CIs.

Also writes per-landmark LM estimates. For comparison it reproduces the pilot's landmark design (immortal_real.py):
checkpoints t in {10,15,20}, runs with n_steps > t, exposure counted in steps 1..t. That equals this module's LM
at landmarks {11,16,21}.
Writes results/real_behaviors.csv, results/real_by_landmark.csv and results/real_behaviors.txt.
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import setup, Estimators, FEDesign, BEHAVIORS, STATE_DROP, LANDMARKS, RES, fmt_table

pop, S, ons, est = setup()
y = pop.y.values; L = pop.L.values; task = pop.task.values
pilot = Estimators(y, L, task, landmarks=np.array([11, 16, 21]))
lines = []
def out(s=""):
    print(s, flush=True); lines.append(s)

rows, by_t = [], []
for name in BEHAVIORS:
    on = ons[name]; res = est.all(on, drop=STATE_DROP.get(name))
    res["LM_pilot_design"] = pilot.lm_d.fit(pilot.lm_exposure(on))
    r = dict(behavior=name, prev_ever=np.mean(on <= L), prev_lm=est.lm_exposure(on).mean(),
             median_onset=float(np.median(on[np.isfinite(on)])))
    for k, (b, s) in res.items():
        r[f"{k}_pp"] = 100 * b; r[f"{k}_lo"] = 100 * (b - 1.96 * s); r[f"{k}_hi"] = 100 * (b + 1.96 * s); r[f"{k}_z"] = b / s
    rows.append(r)
    for t in LANDMARKS:
        m = est.lm_t == t
        d = FEDesign(est.lm_strata[m], task[est.lm_i[m]], y[est.lm_i[m]])
        b, s = d.fit(est.lm_exposure(on)[m])
        by_t.append(dict(behavior=name, t=int(t), n_at_risk=int(m.sum()), prev_exposed=est.lm_exposure(on)[m].mean(),
                         est_pp=100 * b, se_pp=100 * s, z=b / s))
R = pd.DataFrame(rows); T = pd.DataFrame(by_t)
R["WT_driver"] = R.WT_z.abs() > 3
R["LM_driver"] = R.LM_z.abs() > 3
R["survives_LM"] = R.WT_driver & R.LM_driver & (np.sign(R.WT_pp) == np.sign(R.LM_pp))
R["survives_LM+S"] = R.WT_driver & (R["LM+S_z"].abs() > 3) & (np.sign(R.WT_pp) == np.sign(R["LM+S_pp"]))
R.to_csv(os.path.join(RES, "real_behaviors.csv"), index=False)
T.to_csv(os.path.join(RES, "real_by_landmark.csv"), index=False)

def ci(r, k):
    return f"{r[k+'_pp']:+6.2f} [{r[k+'_lo']:+6.2f},{r[k+'_hi']:+6.2f}] z{r[k+'_z']:+6.1f}"
out("(c) REAL BEHAVIORS: effect on resolve rate, pp [95% CI, cluster-robust by task]")
out(f"{'behavior':15s} {'ever':>5s} {'NAIVE':>34s} {'WT (within-task ever)':>34s} {'LM (landmarks 5..40)':>34s} {'LM+S':>34s}  survives")
for _, r in R.iterrows():
    out(f"{r.behavior:15s} {r.prev_ever:5.3f} {ci(r,'NAIVE'):>34s} {ci(r,'WT'):>34s} {ci(r,'LM'):>34s} {ci(r,'LM+S'):>34s}  "
        f"{'yes' if r.survives_LM else ('no' if r.WT_driver else '(not a WT driver)')}")
nW = int(R.WT_driver.sum()); nS = int(R.survives_LM.sum())
nWharm = int((R.WT_driver & (R.WT_pp < 0)).sum()); nSharm = int((R.survives_LM & (R.WT_pp < 0)).sum())
out(f"\nWT drivers (|z|>3): {nW}/10 ({nWharm} harmful). Surviving landmarking (LM |z|>3, same sign): {nS} ({nSharm} harmful)."
    f" Surviving LM+S: {int(R['survives_LM+S'].sum())}.")
out(f"LM drivers that are not WT drivers: {list(R.behavior[R.LM_driver & ~R.WT_driver])}")
out("\nPilot design (landmarks t in {10,15,20} with n_steps > t, exposure in steps 1..t) for comparison:")
out(fmt_table(R[["behavior", "WT_pp", "WT_z", "LM_pilot_design_pp", "LM_pilot_design_z", "LM_pp", "LM_z"]], 2))
nP = int((R.WT_driver & (R.WT_pp < 0) & ~((R.LM_pilot_design_z.abs() > 3) & (np.sign(R.LM_pilot_design_pp) == np.sign(R.WT_pp)))).sum())
out(f"Harmful WT drivers that vanish (|z|<=3 or sign flip) under the pilot landmark design: {nP} of {nWharm}")
out("\nPer-landmark LM estimates (pp; z in parentheses):")
pv = T.assign(cell=T.apply(lambda r: f"{r.est_pp:+.2f}({r.z:+.1f})", axis=1)).pivot(index="behavior", columns="t", values="cell")
out(pv.loc[list(BEHAVIORS)].to_string())
with open(os.path.join(RES, "real_behaviors.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
