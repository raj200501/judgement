"""(a) Placebo battery (PREREG section a): Bernoulli noise labels and onset-permuted real behaviors.

Every label here has zero true effect. A |z| > 3 result is a false "failure driver".
Writes results/placebo_replicates.csv, results/placebo_summary.csv, results/placebo_battery.txt.
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time
import numpy as np, pandas as pd
from common import setup, permute_within, rng_for, P_GRID, N_REP, BEHAVIORS, STATE_DROP, RES, fmt_table

t0 = time.time()
pop, S, ons, est = setup()
n = len(pop); L = pop.L.values; task = pop.task.values
rows = []
def record(family, label, r, onset, res):
    ever = onset <= L
    for k, (b, s) in res.items():
        rows.append(dict(family=family, label=label, rep=r, estimator=k, est=b, se=s, z=b / s,
                         prev_ever=ever.mean(), prev_lm=est.lm_exposure(onset).mean()))

for pi, p in enumerate(P_GRID):
    for r in range(N_REP):
        onset = rng_for(1, pi, r).geometric(p, n).astype(float)
        record("bernoulli", f"p={100*p:g}%", r, onset, est.all(onset))
    print(f"bernoulli p={p}: done ({time.time()-t0:.0f}s)", flush=True)
for bi, name in enumerate(BEHAVIORS):
    for r in range(N_REP):
        onset = permute_within(ons[name], task, rng_for(2, bi, r))
        record("permuted", name, r, onset, est.all(onset, drop=STATE_DROP.get(name)))
    print(f"permuted {name}: done ({time.time()-t0:.0f}s)", flush=True)

R = pd.DataFrame(rows)
R.to_csv(os.path.join(RES, "placebo_replicates.csv.gz"), index=False, float_format="%.6g")
order = {"NAIVE": 0, "WT": 1, "LM": 2, "LM+S": 3}
def summ(g):
    z = g.z.values
    return pd.Series(dict(n_rep=len(g), share_absz_gt3=np.mean(np.abs(z) > 3), share_z_lt_m3=np.mean(z < -3),
                          share_absz_gt196=np.mean(np.abs(z) > 1.96), mean_est_pp=100 * g.est.mean(),
                          est_p2_5_pp=100 * g.est.quantile(0.025), est_p97_5_pp=100 * g.est.quantile(0.975),
                          mean_z=g.z.mean(), mean_se_pp=100 * g.se.mean(), prev_ever=g.prev_ever.mean(),
                          prev_lm=g.prev_lm.mean()))
Sm = R.groupby(["family", "label", "estimator"], sort=False).apply(summ).reset_index()
lab_order = {**{f"p={100*p:g}%": i for i, p in enumerate(P_GRID)}, **{b: 10 + i for i, b in enumerate(BEHAVIORS)}}
Sm["lo"] = Sm.label.map(lab_order); Sm["o"] = Sm.estimator.map(order)
Sm = Sm.sort_values(["family", "lo", "o"]).drop(columns=["lo", "o"])
Sm.to_csv(os.path.join(RES, "placebo_summary.csv"), index=False)

lines = []
def out(s=""):
    print(s); lines.append(s)
out("(a) PLACEBO BATTERY: share of null labels flagged as drivers (|z|>3), 200 replicates per row")
cols = ["label", "estimator", "share_absz_gt3", "share_z_lt_m3", "share_absz_gt196", "mean_est_pp", "est_p2_5_pp",
        "est_p97_5_pp", "mean_z", "prev_ever"]
for fam in ["bernoulli", "permuted"]:
    out(f"\n-- {fam} --")
    out(fmt_table(Sm[Sm.family == fam][cols]))
# compact pivot
piv = Sm.pivot_table(index=["family", "label"], columns="estimator", values="share_absz_gt3", sort=False)[["NAIVE", "WT", "LM", "LM+S"]]
out("\nFalse-driver share (|z|>3) by estimator:"); out(piv.to_string(float_format=lambda v: f"{v:.3f}"))

b = Sm[Sm.family == "bernoulli"].set_index(["label", "estimator"]).share_absz_gt3
labels = [f"p={100*p:g}%" for p in P_GRID]
c1 = all(b[(l, "LM")] <= 0.07 for l in labels)
c1s = all(b[(l, "LM+S")] <= 0.07 for l in labels)
c2 = all(b[(l, k)] >= 0.80 for l in ["p=1%", "p=2%", "p=5%"] for k in ["NAIVE", "WT"])
pm = Sm[(Sm.family == "permuted") & (Sm.estimator == "LM")]
c3 = bool((pm.share_absz_gt3 <= 0.07).all())
out(f"\nC1 (LM false-driver share <= 7% at every p): {'PASS' if c1 else 'FAIL'}   [LM+S: {'PASS' if c1s else 'FAIL'}]")
out(f"C2 (NAIVE and WT >= 80% at p in 1,2,5%): {'PASS' if c2 else 'FAIL'}")
out(f"C3 (LM <= 7% for every onset-permuted behavior): {'PASS' if c3 else 'FAIL'}")
out(f"\nruntime {time.time()-t0:.0f}s")
with open(os.path.join(RES, "placebo_battery.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
