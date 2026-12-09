"""POST HOC (not pre-registered). Context and interpretation aids for RESULTS.md.

1. Length-outcome descriptives, the mechanism behind the phantom: within a task, failed attempts are longer.
2. Exact estimator response to a planted effect on each real behavior's own onsets. This uses the flip model of
   injection_recovery.py but no simulation noise, because the expected planted change is known.
   factor_E = E's coefficient on the expected change / delta, for a harmful (delta < 0) and a helpful (delta > 0)
   planted effect.
   If the WT estimate were a real effect of this type, LM would be expected near WT * factor_LM / factor_WT.
   When LM's 95% CI excludes that value, the WT "driver" is too large to be real, even allowing for how
   landmarking scales a real effect.
Writes results/posthoc.txt and results/posthoc_attenuation.csv.
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import setup, BEHAVIORS, STATE_DROP, RES, fmt_table

pop, S, ons, est = setup()
y = pop.y.values; L = pop.L.values; task = pop.task.values
lines = []
def out(s=""):
    print(s, flush=True); lines.append(s)

# ---- 1. length vs outcome ----
g = pop.groupby("instance_id")
rate = g.y.transform("mean").values
mixed = (rate > 0) & (rate < 1)
mt = pop[mixed]
ms = mt[mt.y == 1].groupby("instance_id").L.mean(); mf = mt[mt.y == 0].groupby("instance_id").L.mean()
md_s = mt[mt.y == 1].groupby("instance_id").L.median(); md_f = mt[mt.y == 0].groupby("instance_id").L.median()
yd = y - rate; Ld = L - g.L.transform("mean").values
out("1. Length vs outcome (Llama-70B population)")
out(f"   P(resolved | L <= 20) = {y[L <= 20].mean():.3f};  P(resolved | L > 20) = {y[L > 20].mean():.3f};  overall {y.mean():.3f}")
out(f"   mixed-outcome tasks: {mixed.sum()} runs, {mt.instance_id.nunique()} tasks; successes shorter on average in "
    f"{np.mean(ms < mf.loc[ms.index]):.3f} of them (median-length comparison: {np.mean(md_s < md_f.loc[md_s.index]):.3f})")
out(f"   within-task correlation of length and success (all runs): {np.corrcoef(Ld, yd)[0,1]:+.3f}; "
    f"within-task LPM slope: {100*(Ld@yd)/(Ld@Ld):+.2f}pp per extra step")

# ---- 2. exact response factors per behavior ----
rows = []
for name in BEHAVIORS:
    on = ons[name]; fired = on <= L; drop = STATE_DROP.get(name)
    ever = fired.astype(float); xl = est.lm_exposure(on); dl = est.lms_design(drop)
    r = est.all(on, drop=drop)
    row = dict(behavior=name, WT_pp=100 * r["WT"][0], LM_pp=100 * r["LM"][0], LM_lo=100 * (r["LM"][0] - 1.96 * r["LM"][1]),
               LM_hi=100 * (r["LM"][0] + 1.96 * r["LM"][1]))
    for sign, inc in [("harm", -y * fired / y[fired].mean()), ("help", (1 - y) * fired / (1 - y[fired]).mean())]:
        d = -1.0 if sign == "harm" else 1.0
        row[f"fWT_{sign}"] = est.wt_d.coef(ever, inc) / d
        row[f"fLM_{sign}"] = est.lm_d.coef(xl, inc[est.lm_i]) / d
        row[f"fLMalive_{sign}"] = est.lm_d.coef(xl, inc[est.lm_i] * xl) / d
    sgn = "harm" if row["WT_pp"] < 0 else "help"
    row["implied_LM_if_WT_real_pp"] = row["WT_pp"] * row[f"fLM_{sgn}"] / row[f"fWT_{sgn}"]
    row["LM_CI_excludes_implied"] = not (row["LM_lo"] <= row["implied_LM_if_WT_real_pp"] <= row["LM_hi"])
    rows.append(row)
A = pd.DataFrame(rows)
A.to_csv(os.path.join(RES, "posthoc_attenuation.csv"), index=False)
out("\n2. How LM scales a real effect planted on each behavior's own onsets (flip model; factor = estimator response / delta)")
out(fmt_table(A[["behavior", "WT_pp", "LM_pp", "LM_lo", "LM_hi", "fWT_harm", "fLM_harm", "fLMalive_harm", "fWT_help",
                 "fLM_help", "implied_LM_if_WT_real_pp", "LM_CI_excludes_implied"]], 2))
with open(os.path.join(RES, "posthoc.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
