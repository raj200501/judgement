"""Exp 4 analysis (pre-registered in PREREG.md): share of a realistic dashboard's early-behavior signal that is
outcome leakage. Conditions: A = full + true outcome, B = full, no outcome, C = as-of (steps 1-5 only)."""
import sys, os, json, glob
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
D = f"{DATA_ROOT}/dashboard"
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(20261211)
LAB = {"q1_quality": +1, "q2_mistake": -1, "q3_on_track": +1, "q4_opened_source": +1}

def load(model):
    K = pd.read_parquet(f"{D}/key.parquet"); rows = []
    for f in sorted(glob.glob(f"{D}/out/{model}/g*.json")):
        try: rows += json.load(open(f))
        except Exception as e: print("bad", f, e)
    if not rows: return None
    L = pd.DataFrame(rows).drop_duplicates("item_id")
    M = K.merge(L, on="item_id", how="inner")
    yn = lambda x: 1.0 if str(x).lower().strip() == "yes" else (0.0 if str(x).lower().strip() == "no" else np.nan)
    M["q1_quality"] = pd.to_numeric(M.phase1_quality, errors="coerce")
    M["q2_mistake"] = M.phase1_mistake.map(yn)
    M["q3_on_track"] = (M.phase1_on_track.astype(str).str.lower().str.strip() == "yes").astype(float)
    M["q4_opened_source"] = M.phase1_opened_source.map(yn)
    return M

def auc(y, x, sign):
    ok = ~np.isnan(x)
    if len(np.unique(y[ok])) < 2 or len(np.unique(x[ok])) < 2: return np.nan
    return roc_auc_score(y[ok], sign * x[ok])

def analyze(model):
    M = load(model)
    if M is None: print(model, "no data"); return
    W = {c: M[M.cond == c].set_index("run_row") for c in ["A_full_true", "B_full_none", "C_asof"]}
    runs = sorted(set.intersection(*[set(w.index) for w in W.values()]))
    y = W["C_asof"].loc[runs].resolved.values
    out = [f"# Exp 4: realistic dashboard leakage share, judge = {model}\n",
           f"Runs with all 3 conditions labeled: {len(runs)} / 150 (resolved {int(y.sum())})\n",
           "| label | AUROC A (full+true outcome) | AUROC B (full, no outcome) | AUROC C (as-of) | A - C [95% CI] | leakage share (A-C)/(A-0.5) [95% CI] |",
           "|---|---|---|---|---|---|"]
    res = []
    idx = np.arange(len(runs))
    for lab, sign in LAB.items():
        xs = {c: W[c].loc[runs][lab].values.astype(float) for c in W}
        a, b, c = (auc(y, xs[k], sign) for k in ["A_full_true", "B_full_none", "C_asof"])
        bs_d, bs_s = [], []
        for _ in range(3000):
            s = rng.choice(idx, len(idx))
            aa, cc = auc(y[s], xs["A_full_true"][s], sign), auc(y[s], xs["C_asof"][s], sign)
            bs_d.append(aa - cc); bs_s.append((aa - cc) / (aa - 0.5) if aa - 0.5 > 0.02 else np.nan)
        dlo, dhi = np.nanpercentile(bs_d, [2.5, 97.5]); slo, shi = np.nanpercentile(bs_s, [2.5, 97.5])
        share = (a - c) / (a - 0.5) if a - 0.5 > 0.02 else np.nan
        out.append(f"| {lab} | {a:.3f} | {b:.3f} | {c:.3f} | {a - c:+.3f} [{dlo:+.3f}, {dhi:+.3f}] | {share:.2f} [{slo:.2f}, {shi:.2f}] |")
        res.append(dict(model=model, label=lab, auc_A=a, auc_B=b, auc_C=c, diff_AC=a - c, diff_lo=dlo, diff_hi=dhi,
                        share=share, share_lo=slo, share_hi=shi, n=len(runs)))
    # E3 (exploratory, pre-registered): B vs C separates the implicit-content channel from the outcome statement.
    # Separate RNG so the primary A - C intervals above are unchanged by this addition.
    rng_e3 = np.random.default_rng(20261215)
    out += ["\n## E3 (exploratory): implicit channel, AUROC B (full, no outcome) - AUROC C (as-of)\n",
            "| label | B - C [95% CI] |", "|---|---|"]
    for lab, sign in LAB.items():
        xb = W["B_full_none"].loc[runs][lab].values.astype(float); xc = W["C_asof"].loc[runs][lab].values.astype(float)
        bc = [auc(y[s], xb[s], sign) - auc(y[s], xc[s], sign) for s in (rng_e3.choice(idx, len(idx)) for _ in range(3000))]
        lo, hi = np.nanpercentile(bc, [2.5, 97.5])
        out.append(f"| {lab} | {auc(y, xb, sign) - auc(y, xc, sign):+.3f} [{lo:+.3f}, {hi:+.3f}] |")
        res.append(dict(model=model, label=f"E3_BminusC_{lab}", diff_AC=np.nan, diff_lo=lo, diff_hi=hi,
                        auc_B=auc(y, xb, sign), auc_C=auc(y, xc, sign), n=len(runs)))
    # mean labels by condition x outcome
    tab = M.groupby(["cond", "resolved"])[list(LAB)].mean().round(3)
    out += ["\n## Mean labels by condition x actual outcome\n", tab.to_markdown(),
            "\nAs-of success_forecast AUROC: " +
            f"{auc(y, pd.to_numeric(W['C_asof'].loc[runs].success_forecast, errors='coerce').values.astype(float), 1):.3f}"]
    open(f"{RES}/summary_{model}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(res).to_csv(f"{RES}/auc_{model}.csv", index=False)
    M.drop(columns=["rationale"], errors="ignore").to_csv(f"{RES}/labels_{model}.csv", index=False)
    print("\n".join(out))

if __name__ == "__main__":
    for m in (sys.argv[1:] or ["opus", "haiku"]):
        # Fresh stream per model, seeded as at module level, so a run over several models reproduces
        # each model's standalone tables (bootstrap CIs and CV folds) exactly.
        rng = np.random.default_rng(20261211)
        analyze(m)
