"""Unit check of the estimators on simulated runs with known truth (PREREG: run before any real-data analysis).

World: tasks with difficulty a_j; each step a run ends with hazard 0.06; if it ends at step k it succeeds with
probability sigmoid(a_j - 0.5 - 0.06 k), so within a task longer runs fail more (as in the real data).
Labels: (1) pure noise, firing i.i.d. per step with probability p -> true effect 0;
        (2) same noise onset plus a planted effect: after firing, flip the outcome with probability q (ATT = delta).
Checks: (A) FEDesign == statsmodels OLS with dummies + CR0 cluster SE; (B) NAIVE/WT show a phantom for the
noise label while LM does not; SEs calibrated under the null; (C) planted effect: NAIVE/WT = phantom + delta,
LM unbiased for its own estimand T2 (T2 <= delta in magnitude when the label can also fire after the landmark).
"""
import sys, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import statsmodels.api as sm
from common import FEDesign, Estimators, permute_within, RES, LANDMARKS, fmt_table

def simulate(G, n, rng, kmax=150):
    a = rng.normal(0, 1, G)
    task = np.repeat(np.arange(G), n)
    N = G * n
    L = np.minimum(rng.geometric(0.06, N), kmax)
    p_succ = 1 / (1 + np.exp(-(a[task] - 0.5 - 0.06 * L)))
    y = (rng.random(N) < p_succ).astype(float)
    y[L == kmax] = 0.0
    return task, L, y

def plant(y0, fired, delta, rng):
    if delta == 0: return y0.copy(), np.zeros_like(y0)
    if delta > 0:
        q = delta / (1 - y0[fired].mean()); elig = fired & (y0 == 0); inc = q * elig
        return np.where(elig & (rng.random(len(y0)) < q), 1.0, y0), inc
    q = -delta / y0[fired].mean(); elig = fired & (y0 == 1); inc = -q * elig
    return np.where(elig & (rng.random(len(y0)) < q), 0.0, y0), inc

lines = []
def out(s=""):
    print(s); lines.append(s)

# ---------------- (A) algebra vs statsmodels ----------------
rng = np.random.default_rng([20261209, 99, 0])
task, L, y = simulate(120, 12, rng)
onset = rng.geometric(0.02, len(y)).astype(float)
ev = (onset <= L).astype(float)
zst = rng.normal(size=len(y))
E = Estimators(y, L, task, state=None)
xl = E.lm_exposure(onset)
Zl = np.column_stack([rng.normal(size=len(E.lm_i)), rng.normal(size=len(E.lm_i))])
def sm_fit(yv, X, groups):
    r = sm.OLS(yv, X).fit(cov_type="cluster", cov_kwds={"groups": groups, "use_correction": False, "df_correction": False})
    return r.params[0], r.bse[0]
dummies = lambda codes: pd.get_dummies(pd.Series(codes)).values.astype(float)
checks = {
    "NAIVE": (E.naive_d.fit(ev), sm_fit(y, np.column_stack([ev, np.ones_like(ev)]), task)),
    "WT": (E.wt_d.fit(ev), sm_fit(y, np.column_stack([ev, dummies(task)]), task)),
    "LM": (E.lm_d.fit(xl), sm_fit(y[E.lm_i], np.column_stack([xl, dummies(E.lm_strata)]), task[E.lm_i])),
    "LM+Z": (FEDesign(E.lm_strata, task[E.lm_i], y[E.lm_i], Z=Zl).fit(xl),
             sm_fit(y[E.lm_i], np.column_stack([xl, Zl, dummies(E.lm_strata)]), task[E.lm_i])),
}
out("(A) estimator algebra vs statsmodels OLS (dummies, CR0 cluster by task)")
ok_alg = True
for k, ((b1, s1), (b2, s2)) in checks.items():
    good = abs(b1 - b2) < 1e-8 and abs(s1 - s2) < 1e-8
    ok_alg &= good
    out(f"  {k:6s} beta {b1:+.6f} vs {b2:+.6f} | se {s1:.6f} vs {s2:.6f} | {'OK' if good else 'MISMATCH'}")
# permutation within task keeps each task's multiset
perm = permute_within(onset, task, rng)
same = all(np.array_equal(np.sort(onset[task == g]), np.sort(perm[task == g])) for g in range(120))
out(f"  permute_within preserves within-task multisets: {same}")

# ---------------- (B) null: pure-noise label ----------------
rng = np.random.default_rng([20261209, 99, 1])
task, L, y = simulate(1500, 16, rng)
E = Estimators(y, L, task, state=None)
ws = pd.Series(y).groupby(task).transform("mean").values
mixed = (ws > 0) & (ws < 1)
corr_len = np.corrcoef(L[mixed], y[mixed] - ws[mixed])[0, 1]
out(f"\n(B) simulated world: {len(y)} runs, {task.max()+1} tasks, success {y.mean():.3f}, median length {np.median(L):.0f};"
    f" within-task corr(length, y) on mixed tasks {corr_len:+.3f}")
rows = []
for p in [0.01, 0.05]:
    res = {k: [] for k in ["NAIVE", "WT", "LM"]}
    for r in range(200):
        on = np.random.default_rng([20261209, 98, int(p * 1000), r]).geometric(p, len(y)).astype(float)
        for k, v in E.all(on, with_lms=False).items(): res[k].append(v)
    for k, v in res.items():
        v = np.array(v); z = v[:, 0] / v[:, 1]
        rows.append(dict(p=p, estimator=k, mean_est_pp=100 * v[:, 0].mean(), mean_z=z.mean(),
                         share_absz_gt3=(np.abs(z) > 3).mean(), share_absz_gt196=(np.abs(z) > 1.96).mean(),
                         sd_est_over_mean_se=v[:, 0].std() / v[:, 1].mean()))
B = pd.DataFrame(rows); out(fmt_table(B))

# ---------------- (C) planted effect on the same world ----------------
rows = []
for delta in [-0.05, 0.05]:
    acc = {k: [] for k in ["NAIVE", "WT", "LM"]}; t2 = []
    for r in range(200):
        rr = np.random.default_rng([20261209, 97, int(delta * 100) + 10, r])
        on = rr.geometric(0.02, len(y)).astype(float); fired = on <= L
        yy, inc = plant(y, fired, delta, rr)
        res = E.all(on, y=yy, with_lms=False)
        T2 = E.lm_d.coef(E.lm_exposure(on), inc[E.lm_i]); t2.append(T2)
        for k, (b, s) in res.items():
            truth = T2 if k == "LM" else delta
            acc[k].append((b, s, abs(b - truth) <= 1.96 * s, abs(b - delta) <= 1.96 * s))
    for k, v in acc.items():
        v = np.array(v, dtype=float)
        rows.append(dict(delta_pp=100 * delta, estimator=k, mean_est_pp=100 * v[:, 0].mean(),
                         bias_vs_delta_pp=100 * (v[:, 0].mean() - delta), cover_delta=v[:, 3].mean(),
                         mean_T2_pp=100 * np.mean(t2) if k == "LM" else np.nan,
                         bias_vs_T2_pp=100 * (v[:, 0].mean() - np.mean(t2)) if k == "LM" else np.nan,
                         cover_T2=v[:, 2].mean() if k == "LM" else np.nan))
C = pd.DataFrame(rows)
out("\n(C) planted effect (label fires i.i.d. p=2%/step; ATT = delta)")
out(fmt_table(C))

# ---------------- verdicts ----------------
b = B.set_index(["p", "estimator"])
ok_phantom = all(b.loc[(p, k), "share_absz_gt3"] >= 0.8 and b.loc[(p, k), "mean_est_pp"] < 0 for p in [0.01, 0.05] for k in ["NAIVE", "WT"])
ok_null = all(b.loc[(p, "LM"), "share_absz_gt3"] <= 0.02 and 0.01 <= b.loc[(p, "LM"), "share_absz_gt196"] <= 0.10 for p in [0.01, 0.05])
c = C[C.estimator == "LM"]
ok_t2 = bool((c.bias_vs_T2_pp.abs() < 0.3).all() and (c.cover_T2 >= 0.88).all())
out(f"\nVERDICT algebra matches statsmodels: {ok_alg}")
out(f"VERDICT NAIVE/WT show the phantom (|z|>3 in >=80% of noise replicates, negative mean): {ok_phantom}")
out(f"VERDICT LM is null-calibrated (|z|>3 <=2%, |z|>1.96 in 1-10%): {ok_null}")
out(f"VERDICT LM unbiased for its estimand T2 (|bias|<0.3pp, coverage>=88%): {ok_t2}")
with open(os.path.join(RES, "sim_check.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
B.to_csv(os.path.join(RES, "sim_check_null.csv"), index=False); C.to_csv(os.path.join(RES, "sim_check_planted.csv"), index=False)
