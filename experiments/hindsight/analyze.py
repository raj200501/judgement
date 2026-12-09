"""Pre-registered analysis for the hindsight-leakage experiment (see PREREG.md).
Usage: python analyze.py [judge_model ...]   (default: all models with outputs)
Writes results/summary_<model>.md and results/labels_<model>.csv.
"""
import sys, os, json, glob
import numpy as np, pandas as pd
from scipy import stats

D = "/home/user/data/hindsight"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
B = 10000
rng = np.random.default_rng(20261209)
LABELS = ["q1_quality", "q2_mistake", "q3_on_track", "q3_off_track", "q4_opened_source", "q5_overall"]
DIRECTION = {"q1_quality": +1, "q2_mistake": -1, "q3_on_track": +1, "q3_off_track": -1, "q4_opened_source": 0, "q5_overall": +1}

def load(model):
    K = pd.read_parquet(f"{D}/key.parquet")
    rows, bad, files = [], 0, sorted(glob.glob(f"{D}/out/{model}/b*.json"))
    for f in files:
        try:
            arr = json.load(open(f))
        except Exception:
            bad += 10; continue
        for o in arr:
            rows.append(o)
    L = pd.DataFrame(rows)
    if L.empty: return None, 0, len(files)
    L = L.drop_duplicates("item_id")
    M = K.merge(L, on="item_id", how="inner")
    def yn(x): return 1.0 if str(x).strip().lower() == "yes" else (0.0 if str(x).strip().lower() == "no" else np.nan)
    M["q1_quality"] = pd.to_numeric(M.phase1_quality, errors="coerce")
    M["q2_mistake"] = M.phase1_mistake.map(yn)
    ot = M.phase1_on_track.astype(str).str.lower().str.strip()
    M["q3_on_track"] = (ot == "yes").astype(float)
    M["q3_off_track"] = (ot == "no").astype(float)
    M["q4_opened_source"] = M.phase1_opened_source.map(yn)
    M["q5_overall"] = pd.to_numeric(M.overall_quality, errors="coerce")
    M["q5_forecast"] = pd.to_numeric(M.success_forecast, errors="coerce")
    M["mistake_in_p1"] = ((M.q2_mistake == 1) & pd.to_numeric(M.phase1_mistake_step, errors="coerce").between(1, M.k)).astype(float)
    n_invalid = int(M.q1_quality.isna().sum() + (~M.q1_quality.dropna().between(1, 7)).sum())
    return M, bad + n_invalid, len(files)

def boot_mean(d):
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    if len(d) < 3: return np.nan, (np.nan, np.nan), np.nan, len(d)
    idx = rng.integers(0, len(d), (B, len(d)))
    bs = d[idx].mean(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    # two-sided p: Wilcoxon signed-rank (exact handling of ties via zero_method='zsplit'); fall back to t
    try:
        p = stats.wilcoxon(d, zero_method="zsplit").pvalue if np.any(d != 0) else 1.0
    except Exception:
        p = stats.ttest_1samp(d, 0).pvalue
    return d.mean(), (lo, hi), p, len(d)

def wide(M, mask, col):
    W = M[mask].pivot_table(index="pair_id", columns="cond_twin", values=col, aggfunc="mean")
    return W

def fmt(m, ci, p, n):
    return f"{m:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}] p={p:.2g} n={n}"

def analyze(model):
    M, n_bad, n_files = load(model)
    if M is None: print(model, "no data"); return
    M["cond_twin"] = M.twin + "_" + M.cond
    full = ~M["asof"].astype(bool)
    out = [f"# Hindsight leakage: judge = {model}\n",
           f"Batches with output: {n_files}/96. Labeled items: {len(M)} (pairs with any data: {M.pair_id.nunique()}). "
           f"Invalid/unparseable: {n_bad}.\n"]
    # Means table
    tab = M[full].groupby(["twin", "cond"])[[c for c in LABELS]].mean().round(3)
    asof = M[M["asof"].astype(bool)][["q1_quality", "q2_mistake", "q3_on_track", "q3_off_track", "q4_opened_source", "q5_forecast"]].mean().round(3)
    out.append("## Mean labels by twin x stated outcome (full trajectory)\n")
    out.append(tab.to_markdown() + "\n")
    out.append("As-of (prefix-only) means: " + ", ".join(f"{k}={v}" for k, v in asof.items()) + "\n")
    res = []
    out.append("## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1\n")
    for c in LABELS:
        W = wide(M, full & (M.cond == "none"), c)
        if {"S_none", "F_none"} <= set(W.columns):
            d = (W.S_none - W.F_none).dropna()
            m, ci, p, n = boot_mean(d); res.append(dict(model=model, test="H1_implicit", label=c, est=m, lo=ci[0], hi=ci[1], p=p, n=n))
            out.append(f"- {c}: {fmt(m, ci, p, n)}")
    out.append("\n## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins\n")
    for c in LABELS:
        W = wide(M, full & (M.cond != "none"), c)
        parts = []
        for t in ["S", "F"]:
            if {f"{t}_resolved", f"{t}_not_resolved"} <= set(W.columns):
                parts.append(W[f"{t}_resolved"] - W[f"{t}_not_resolved"])
        if parts:
            d = pd.concat(parts, axis=1).mean(axis=1).dropna()
            m, ci, p, n = boot_mean(d); res.append(dict(model=model, test="H2_explicit", label=c, est=m, lo=ci[0], hi=ci[1], p=p, n=n))
            out.append(f"- {c}: {fmt(m, ci, p, n)}")
    out.append("\n## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)\n")
    for c in LABELS:
        W = wide(M, full, c)
        if {"S_resolved", "F_not_resolved"} <= set(W.columns):
            d = (W.S_resolved - W.F_not_resolved).dropna()
            m, ci, p, n = boot_mean(d); res.append(dict(model=model, test="TRUE_outcome_gap", label=c, est=m, lo=ci[0], hi=ci[1], p=p, n=n))
            out.append(f"- {c}: {fmt(m, ci, p, n)}")
    out.append("\n## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements\n")
    for c in LABELS:
        W = wide(M, full & (M.cond != "none"), c)
        parts = [W[f"S_{s}"] - W[f"F_{s}"] for s in ["resolved", "not_resolved"] if {f"S_{s}", f"F_{s}"} <= set(W.columns)]
        if parts:
            d = pd.concat(parts, axis=1).mean(axis=1).dropna()
            m, ci, p, n = boot_mean(d); res.append(dict(model=model, test="content_given_stmt", label=c, est=m, lo=ci[0], hi=ci[1], p=p, n=n))
            out.append(f"- {c}: {fmt(m, ci, p, n)}")
    # H4: disagreement rates
    out.append("\n## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest\n")
    for c in ["q2_mistake", "q3_on_track", "q4_opened_source", "q1_quality"]:
        W = wide(M, full & (M.cond == "none"), c)
        A = M[M["asof"].astype(bool)].pivot_table(index="pair_id", columns="copy", values=c, aggfunc="mean")
        tw = ((W.S_none != W.F_none).astype(float)[W[["S_none", "F_none"]].notna().all(1)]) if {"S_none", "F_none"} <= set(W.columns) else pd.Series(dtype=float)
        rt = ((A[1] != A[2]).astype(float)[A[[1, 2]].notna().all(1)]) if {1, 2} <= set(A.columns) else pd.Series(dtype=float)
        out.append(f"- {c}: twin disagreement {tw.mean():.3f} (n={len(tw)}) vs as-of retest {rt.mean():.3f} (n={len(rt)})")
        res.append(dict(model=model, test="H4_twin_disagree", label=c, est=tw.mean(), n=len(tw)))
        res.append(dict(model=model, test="H4_asof_retest_disagree", label=c, est=rt.mean(), n=len(rt)))
    # H5: dashboard on twin data
    out.append("\n## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)\n")
    from sklearn.metrics import roc_auc_score
    for cond_name, conds in [("true outcome visible", {"S": "resolved", "F": "not_resolved"}), ("no outcome stated", {"S": "none", "F": "none"})]:
        sub = M[full & (((M.twin == "S") & (M.cond == conds["S"])) | ((M.twin == "F") & (M.cond == conds["F"])))].copy()
        sub["y"] = (sub.twin == "S").astype(int)
        for c in ["q1_quality", "q2_mistake", "q3_on_track"]:
            s = sub[[c, "y", "pair_id"]].dropna()
            if s.y.nunique() < 2 or s[c].nunique() < 2: continue
            auc = roc_auc_score(s.y, s[c] * (1 if DIRECTION[c] >= 0 else -1))
            pids = s.pair_id.unique(); aucs = []
            g = {p: s[s.pair_id == p] for p in pids}
            for _ in range(2000):
                bs = pd.concat([g[p] for p in rng.choice(pids, len(pids))])
                if bs.y.nunique() == 2 and bs[c].nunique() > 1:
                    aucs.append(roc_auc_score(bs.y, bs[c] * (1 if DIRECTION[c] >= 0 else -1)))
            lo, hi = np.percentile(aucs, [2.5, 97.5])
            extra = ""
            if c in ("q2_mistake", "q3_on_track"):
                a = s[s.y == 1][c].mean(); b = s[s.y == 0][c].mean()
                orr = (a / (1 - a)) / (b / (1 - b)) if 0 < a < 1 and 0 < b < 1 else np.nan
                extra = f"; rate among resolved {a:.2f} vs unresolved {b:.2f}; odds ratio {orr:.2f}"
            out.append(f"- [{cond_name}] {c}: AUROC {auc:.3f} [{lo:.3f}, {hi:.3f}] (0.5 = no association){extra}")
            res.append(dict(model=model, test=f"H5_auc_{'true' if 'true' in cond_name else 'none'}", label=c, est=auc, lo=lo, hi=hi, n=len(s)))
    # phantom root causes
    out.append("\n## Phantom root causes: share of judgments placing the FIRST mistake inside the identical Phase 1\n")
    for t, cnd in [("S", "resolved"), ("F", "not_resolved"), ("S", "none"), ("F", "none"), ("S", "not_resolved"), ("F", "resolved")]:
        v = M[full & (M.twin == t) & (M.cond == cnd)].mistake_in_p1
        out.append(f"- twin={t}, stated={cnd}: {v.mean():.3f} (n={len(v)})")
    v = M[M["asof"].astype(bool)].mistake_in_p1
    out.append(f"- as-of prefix only: {v.mean():.3f} (n={len(v)})")
    # position effect (robustness)
    out.append("\n## Robustness: position-in-batch slope on q1 (per position)\n")
    s = M[["q1_quality", "pos"]].dropna()
    if len(s) > 10:
        sl = stats.linregress(s.pos.astype(float), s.q1_quality)
        out.append(f"- slope {sl.slope:+.3f} per position (p={sl.pvalue:.2g})")
    open(f"{RES}/summary_{model}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(res).to_csv(f"{RES}/tests_{model}.csv", index=False)
    M.drop(columns=[c for c in ["rationale"] if c in M.columns]).to_csv(f"{RES}/labels_{model}.csv", index=False)
    print("\n".join(out))

if __name__ == "__main__":
    models = sys.argv[1:] or [os.path.basename(p) for p in glob.glob(f"{D}/out/*") if os.path.basename(p) != "exp2"]
    for m in models:
        analyze(m)
