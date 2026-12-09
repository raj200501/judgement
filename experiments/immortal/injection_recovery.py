"""(b) Injection-recovery (PREREG section b).

Main design: each carrier's onsets are permuted within task, so the label has no effect of its own. Then a known
effect is planted: among runs whose carrier fires (onset <= L), outcomes are flipped with probability q, chosen so
that the effect on exhibiting runs (ATT) is exactly delta.
Secondary design: the same planting on the real (unpermuted) onsets. There we score only the increment
(est(delta) - est(0)) / delta.
Writes results/injection_main.csv, results/injection_real_onsets.csv and results/injection_recovery.txt.
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time
import numpy as np, pandas as pd
from common import setup, permute_within, rng_for, N_REP, STATE_DROP, RES, fmt_table

CARRIERS = ["created_repro", "edits>=3", "claimed_fixed"]
DELTAS = [-0.05, -0.02, 0.0, 0.02, 0.05]
EST = ["NAIVE", "WT", "LM", "LM+S"]
N_REP = int(os.environ.get("SMOKE_N_REP", N_REP))   # smoke tests only; the registered run uses 200

def plant(y0, fired, delta, u):
    """Flip outcomes of fired runs so the expected effect on the fired runs (ATT) is exactly delta."""
    if delta == 0:
        return y0, np.zeros_like(y0)
    if delta > 0:
        q = delta / (1 - y0[fired].mean()); elig = fired & (y0 == 0)
        return np.where(elig & (u < q), 1.0, y0), q * elig
    q = -delta / y0[fired].mean(); elig = fired & (y0 == 1)
    assert q <= 1
    return np.where(elig & (u < q), 0.0, y0), -q * elig

t0 = time.time()
pop, S, ons, est = setup()
n = len(pop); L = pop.L.values; task = pop.task.values; y0 = pop.y.values
lines = []
def out(s=""):
    print(s, flush=True); lines.append(s)

# PREREG rule: early/middle/late labels follow median onset step (outcome-free)
med = {c: float(np.median(ons[c][np.isfinite(ons[c])])) for c in CARRIERS}
relmed = {c: float(np.median((ons[c] / L)[ons[c] <= L])) for c in CARRIERS}
timing = dict(zip(sorted(CARRIERS, key=lambda c: med[c]), ["early", "middle", "late"]))
out("Carriers (median onset step among exhibitors; median onset as a fraction of run length):")
for c in CARRIERS:
    out(f"  {c:14s} {timing[c]:6s} median onset {med[c]:.0f}, relative {relmed[c]:.2f}, prevalence {np.mean(ons[c] <= L):.3f}")

def t2(onset, inc, drop):
    """Exact landmark estimands (pre-registered T2): FE coefficient of the expected planted change on the landmark
    exposure. Post-hoc diagnostic T_alive: the same with the change zeroed for not-yet-exposed rows, i.e. the planted
    effect on exposed runs in the landmark population (strata-weighted). T2/T_alive isolates the attenuation from
    later onsets counted as unexposed; T_alive/delta isolates the restriction to runs alive at t."""
    xl = est.lm_exposure(onset); il = inc[est.lm_i]; dl = est.lms_design(drop)
    return {"LM": est.lm_d.coef(xl, il), "LM+S": dl.coef(xl, il)}, \
           {"LM": est.lm_d.coef(xl, il * xl), "LM+S": dl.coef(xl, il * xl)}

# ---------------- main design: permuted carriers ----------------
rows = []
for ci, c in enumerate(CARRIERS):
    drop = STATE_DROP.get(c)
    for di, d in enumerate(DELTAS):
        for r in range(N_REP):
            rng = rng_for(3, ci, di, r)
            onset = permute_within(ons[c], task, rng)
            fired = onset <= L
            yy, inc = plant(y0, fired, d, rng.random(n))
            res = est.all(onset, y=yy, drop=drop)
            T2, TA = t2(onset, inc, drop)
            for k in EST:
                b, s = res[k]
                rows.append(dict(carrier=c, timing=timing[c], delta=d, rep=r, estimator=k, est=b, se=s,
                                 T2=T2.get(k, np.nan), Talive=TA.get(k, np.nan), realized_att=(yy - y0)[fired].mean()))
        print(f"  main {c} delta={d:+.2f} done ({time.time()-t0:.0f}s)", flush=True)
M = pd.DataFrame(rows)
M["truth"] = M.delta
M.to_csv(os.path.join(RES, "injection_replicates.csv.gz"), index=False, float_format="%.6g")

def summ(g):
    d = g.truth.iloc[0]; e = g.est.values; s = g.se.values
    o = dict(mean_est_pp=100 * e.mean(), bias_pp=100 * (e.mean() - d), rmse_pp=100 * np.sqrt(np.mean((e - d) ** 2)),
             cover_delta=np.mean(np.abs(e - d) <= 1.96 * s), share_absz_gt3=np.mean(np.abs(e / s) > 3),
             mean_se_pp=100 * s.mean(), mean_T2_pp=np.nan, bias_vs_T2_pp=np.nan, cover_T2=np.nan, mean_Talive_pp=np.nan)
    if g.T2.notna().all():
        o.update(mean_T2_pp=100 * g.T2.mean(), bias_vs_T2_pp=100 * (e - g.T2.values).mean(),
                 cover_T2=np.mean(np.abs(e - g.T2.values) <= 1.96 * s), mean_Talive_pp=100 * g.Talive.mean())
    return o
MS = pd.DataFrame([dict(carrier=c, timing=tm, delta=d, estimator=k, **summ(g))
                   for (c, tm, d, k), g in M.groupby(["carrier", "timing", "delta", "estimator"], sort=False)])
MS["delta_pp"] = 100 * MS.delta
MS.to_csv(os.path.join(RES, "injection_main.csv"), index=False)

# recovery slope and C4 verdicts
rec = []
for (c, k), g in MS.groupby(["carrier", "estimator"], sort=False):
    gi = g.set_index("delta")
    slope = (gi.loc[0.05, "mean_est_pp"] - gi.loc[-0.05, "mean_est_pp"]) / 10.0
    rr = dict(carrier=c, timing=timing[c], estimator=k, recovery_slope=slope,
              est_at_0_pp=gi.loc[0.0, "mean_est_pp"], min_cover_delta=gi.cover_delta.min(),
              cover_at_0=gi.loc[0.0, "cover_delta"])
    if "mean_T2_pp" in gi and gi.mean_T2_pp.notna().all():
        rr["T2_slope"] = (gi.loc[0.05, "mean_T2_pp"] - gi.loc[-0.05, "mean_T2_pp"]) / 10.0
        rr["min_cover_T2"] = gi.cover_T2.min()
        rr["Talive_slope(post-hoc)"] = (gi.loc[0.05, "mean_Talive_pp"] - gi.loc[-0.05, "mean_Talive_pp"]) / 10.0
        for dd in [-0.05, 0.05]:
            rr[f"Talive/delta@{100*dd:+.0f}"] = gi.loc[dd, "mean_Talive_pp"] / (100 * dd)
            rr[f"T2/Talive@{100*dd:+.0f}"] = gi.loc[dd, "mean_T2_pp"] / gi.loc[dd, "mean_Talive_pp"]
            rr[f"LM/delta@{100*dd:+.0f}"] = gi.loc[dd, "mean_est_pp"] / (100 * dd)
    rec.append(rr)
REC = pd.DataFrame(rec)
def verdict(r):
    if 0.75 <= r.recovery_slope <= 1.25 and r.min_cover_delta >= 0.85: return "recovers"
    if r.recovery_slope < 0.75: return "attenuates"
    return "neither"
REC["C4_verdict"] = REC.apply(verdict, axis=1)
REC["null_ok(cover@0>=0.90)"] = REC.cover_at_0 >= 0.90
REC.to_csv(os.path.join(RES, "injection_recovery_summary.csv"), index=False)

out("\n(b) INJECTION-RECOVERY, main design (carrier onsets permuted within task; truth = planted ATT delta)")
out(fmt_table(MS[["carrier", "timing", "delta_pp", "estimator", "mean_est_pp", "bias_pp", "rmse_pp", "cover_delta",
                  "mean_T2_pp", "cover_T2", "mean_Talive_pp"]]))
out("\nRecovery slope = (mean est at +5pp - mean est at -5pp)/10pp; T2_slope = same for LM's own estimand")
out(fmt_table(REC))

# ---------------- secondary: real onsets, increments only ----------------
rows = []
for ci, c in enumerate(CARRIERS):
    drop = STATE_DROP.get(c); onset = ons[c]; fired = onset <= L
    base = est.all(onset, drop=drop)
    for di, d in enumerate(DELTAS):
        if d == 0: continue
        acc = {k: [] for k in EST}; t2s = {"LM": [], "LM+S": []}; tas = {"LM": [], "LM+S": []}
        for r in range(N_REP):
            rng = rng_for(4, ci, di, r)
            yy, inc = plant(y0, fired, d, rng.random(n))
            res = est.all(onset, y=yy, drop=drop)
            for k in EST: acc[k].append(res[k][0])
            if r == 0:
                T2, TA = t2(onset, inc, drop)
                for k in T2: t2s[k].append(T2[k]); tas[k].append(TA[k])
        for k in EST:
            m = np.mean(acc[k])
            rows.append(dict(carrier=c, timing=timing[c], delta_pp=100 * d, estimator=k, est_at_0_pp=100 * base[k][0],
                             mean_est_pp=100 * m, increment_recovery=(m - base[k][0]) / d,
                             T2_over_delta=(t2s[k][0] / d) if k in t2s else np.nan,
                             Talive_over_delta=(tas[k][0] / d) if k in tas else np.nan))
    print(f"  real-onset {c} done ({time.time()-t0:.0f}s)", flush=True)
RS = pd.DataFrame(rows)
RS.to_csv(os.path.join(RES, "injection_real_onsets.csv"), index=False)
out("\nSecondary: planted on REAL onsets; increment recovery = (mean est(delta) - est(0))/delta")
piv = RS.pivot_table(index=["carrier", "timing", "delta_pp"], columns="estimator", values="increment_recovery", sort=False)[EST]
out(piv.to_string(float_format=lambda v: f"{v:.3f}"))
out("Landmark estimand on real onsets, as a fraction of delta: T2/delta (pre-registered) and T_alive/delta (post hoc):")
out(fmt_table(RS[RS.estimator == "LM"][["carrier", "timing", "delta_pp", "increment_recovery", "T2_over_delta",
                                        "Talive_over_delta"]]))

out("\nC4 verdicts for LM (recovers: slope in [0.75,1.25] and coverage >= 85% at every delta; attenuates: slope < 0.75):")
for _, r in REC[REC.estimator == "LM"].iterrows():
    out(f"  {r.carrier:14s} ({r.timing}): slope {r.recovery_slope:.2f}, min coverage {r.min_cover_delta:.2f}, "
        f"coverage at delta=0 {r.cover_at_0:.2f} -> {r.C4_verdict}; null ok: {r['null_ok(cover@0>=0.90)']}")
out(f"\nruntime {time.time()-t0:.0f}s")
with open(os.path.join(RES, "injection_recovery.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
