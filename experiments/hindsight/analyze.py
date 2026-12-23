"""Pre-registered analysis for the hindsight-leakage experiment (see PREREG.md), followed by the corrected analysis
requested by the methods red team (research/notes/redteam_methods.md, sections 1.1-1.10). Every change is listed in
experiments/CORRECTIONS.md.

Usage: python analyze.py [judge_model ...]   (default: all models with outputs)
Writes, per judge model:
  results/summary_<model>.md    original pre-registered outputs (kept for traceability), then a "Corrected analysis"
                                section that carries the headline statistics
  results/tests_<model>.csv     original test table (Wilcoxon zsplit p-values; superseded, kept for traceability)
  results/corrected_<model>.csv corrected statistics (one row per estimate; see the column notes in CORRECTIONS.md)
  results/labels_<model>.csv    merged labels
"""
import sys, os, json, glob, warnings
import numpy as np, pandas as pd
from scipy import stats

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
D = f"{DATA_ROOT}/hindsight"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
B = 10000
rng = np.random.default_rng(20261209)
LABELS = ["q1_quality", "q2_mistake", "q3_on_track", "q3_off_track", "q4_opened_source", "q5_overall"]
DIRECTION = {"q1_quality": +1, "q2_mistake": -1, "q3_on_track": +1, "q3_off_track": -1, "q4_opened_source": 0, "q5_overall": +1}


def norm(s):
    """Lower-cased, stripped strings; missing values stay None (so they can never be coded as a valid answer)."""
    return s.map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(v).strip().lower())


def load(model):
    """Merge the judge's outputs with the key and code the labels. Invalid answers become NaN and are counted per
    field (red-team 1.10: the original count covered Q1 only, and q3 coded missing answers as 0)."""
    K = pd.read_parquet(f"{D}/key.parquet")
    files = sorted(glob.glob(f"{D}/out/{model}/b*.json"))
    dq = dict(files=len(files), bad_files=0, dup=0, not_in_key=0, wrong_batch_file=0, expected=0, missing=0)
    rows = []
    for f in files:
        b = os.path.basename(f)[:-5]
        try:
            arr = json.load(open(f))
        except Exception:
            dq["bad_files"] += 1; continue
        for o in arr:
            o = dict(o); o["_file_batch"] = b; rows.append(o)
    L = pd.DataFrame(rows)
    if L.empty: return None, dq
    dq["dup"] = int(L.item_id.duplicated().sum())
    L = L.drop_duplicates("item_id")
    dq["not_in_key"] = int((~L.item_id.isin(K.item_id)).sum())
    M = K.merge(L, on="item_id", how="inner")
    dq["wrong_batch_file"] = int((M.batch != M._file_batch).sum())
    present = {os.path.basename(f)[:-5] for f in files}
    dq["expected"] = int(K.batch.isin(present).sum())
    dq["missing"] = dq["expected"] - len(M)
    asof = M["asof"].astype(bool)
    yn = {"yes": 1.0, "no": 0.0}
    q1 = pd.to_numeric(M.phase1_quality, errors="coerce")
    M["q1_quality"] = q1.where(q1.between(1, 7) & (q1 == np.round(q1)))
    M["q2_mistake"] = norm(M.phase1_mistake).map(yn)
    ot = norm(M.phase1_on_track)
    M["q3_on_track"] = ot.map({"yes": 1.0, "no": 0.0, "unclear": 0.0})
    M["q3_off_track"] = ot.map({"yes": 0.0, "no": 1.0, "unclear": 0.0})
    M["q3_ordinal"] = ot.map({"yes": 1.0, "unclear": 0.5, "no": 0.0})   # exploratory coding only
    M["q4_opened_source"] = norm(M.phase1_opened_source).map(yn)
    oq = pd.to_numeric(M.overall_quality, errors="coerce"); sf = pd.to_numeric(M.success_forecast, errors="coerce")
    M["q5_overall"] = oq.where(~asof & oq.between(1, 7))
    M["q5_forecast"] = sf.where(asof & sf.between(0, 100))
    step = pd.to_numeric(M.phase1_mistake_step, errors="coerce")
    in_p1 = (M.q2_mistake == 1) & step.between(1, M.k)
    M["mistake_in_p1"] = np.where(M.q2_mistake.isna(), np.nan, in_p1.astype(float))
    bad = pd.DataFrame({
        "Q1": M.q1_quality.isna(), "Q2": M.q2_mistake.isna(), "Q3": M.q3_on_track.isna(),
        "Q4": M.q4_opened_source.isna(), "Q5": np.where(asof, M.q5_forecast.isna(), M.q5_overall.isna())})
    dq["invalid"] = {k: int(v.sum()) for k, v in bad.items()}
    dq["invalid_items"] = int(bad.any(axis=1).sum())
    dq["q5_wrong_field"] = int(((~asof) & oq.isna() & sf.notna()).sum() + (asof & sf.isna() & oq.notna()).sum())
    dq["q2_yes_step_outside"] = int(((M.q2_mistake == 1) & step.notna() & ~step.between(1, M.k)).sum())
    dq["q2_yes_no_step"] = int(((M.q2_mistake == 1) & step.isna()).sum())
    dq["q2_no_with_step"] = int(((M.q2_mistake == 0) & step.notna()).sum())
    return M, dq


def boot_mean(d):
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    if len(d) < 3: return np.nan, (np.nan, np.nan), np.nan, len(d)
    idx = rng.integers(0, len(d), (B, len(d)))
    bs = d[idx].mean(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    # Original (superseded) p: Wilcoxon signed-rank with zero_method="zsplit". With ties/zeros SciPy uses the NORMAL
    # APPROXIMATION (it is not exact), and zsplit dilutes the statistic for tie-heavy differences (red-team 1.3).
    # Kept so the original tables reproduce; the corrected section uses an exact sign-flip permutation test.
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


STMT4 = ["S_resolved", "S_not_resolved", "F_resolved", "F_not_resolved"]


def analyze(model):
    M, dq = load(model)
    if M is None: print(model, "no data"); return
    M["cond_twin"] = M.twin + "_" + M.cond
    full = ~M["asof"].astype(bool)
    inv = dq["invalid"]
    out = [f"# Hindsight leakage: judge = {model}\n",
           f"Batches with output: {dq['files']}/96. Labeled items: {len(M)} (pairs with any data: {M.pair_id.nunique()}). "
           f"Invalid/unparseable fields: {sum(inv.values())} in {dq['invalid_items']} items "
           f"(Q1 {inv['Q1']}, Q2 {inv['Q2']}, Q3 {inv['Q3']}, Q4 {inv['Q4']}, Q5 {inv['Q5']}, of which "
           f"{dq['q5_wrong_field']} written in the wrong Q5 field); a further {dq['q2_yes_step_outside']} Q2 'yes' "
           f"answers give a step outside 1..k (kept as Q2 = yes, counted as not inside Phase 1). Unparseable batch files: "
           f"{dq['bad_files']}; items missing from returned batches: {dq['missing']}; duplicate item ids: {dq['dup']}.\n",
           "**Headline statistics are in the \"Corrected analysis\" section at the end of this file** (exact sign-flip "
           "permutation p-values with Holm adjustment, batch fixed effects, and the H3, H4 and H5 tests; see "
           "experiments/CORRECTIONS.md). The sections before it are the original pre-registered outputs, kept for "
           "traceability. Their Wilcoxon (zsplit) p-values are superseded. H2 and the content-only channel now use only "
           "pairs with all four statement items present (PREREG exclusion rule).\n"]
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
        if set(STMT4) <= set(W.columns):
            X = W[STMT4].dropna()   # both twin contrasts present (PREREG: "both members of the needed contrast")
            d = ((X.S_resolved - X.S_not_resolved) + (X.F_resolved - X.F_not_resolved)) / 2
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
        if set(STMT4) <= set(W.columns):
            X = W[STMT4].dropna()
            d = ((X.S_resolved - X.F_resolved) + (X.S_not_resolved - X.F_not_resolved)) / 2
            m, ci, p, n = boot_mean(d); res.append(dict(model=model, test="content_given_stmt", label=c, est=m, lo=ci[0], hi=ci[1], p=p, n=n))
            out.append(f"- {c}: {fmt(m, ci, p, n)}")
    # H4: disagreement rates
    out.append("\n## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest\n")
    out.append("(Rates only; the paired test is in the corrected section. The as-of baseline is confounded: see there.)\n")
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
    out.append("(Original AUROC with a pair bootstrap of 2,000. The pre-registered logistic odds ratios and the two-way "
               "bootstrap are in the corrected section.)\n")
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
    # Q2 = yes with the first-mistake step inside Phase 1 (formerly mislabeled "phantom root causes")
    out.append("\n## Phase-1 mistake located inside Phase 1: share of judgments with Q2 = yes and a first-mistake step in 1..k\n")
    out.append("(Formerly titled \"phantom root causes: share placing the FIRST mistake inside the identical Phase 1\". "
               "That overstated the measurement: the judge was asked only whether Phase 1 contained a mistake, never for "
               "the run's first mistake, so this is Q2 restricted to answers with a valid step. Test in the corrected section.)\n")
    for t, cnd in [("S", "resolved"), ("F", "not_resolved"), ("S", "none"), ("F", "none"), ("S", "not_resolved"), ("F", "resolved")]:
        v = M[full & (M.twin == t) & (M.cond == cnd)].mistake_in_p1.dropna()
        out.append(f"- twin={t}, stated={cnd}: {v.mean():.3f} (n={len(v)})")
    v = M[M["asof"].astype(bool)].mistake_in_p1.dropna()
    out.append(f"- as-of prefix only: {v.mean():.3f} (n={len(v)})")
    # position effect (robustness)
    out.append("\n## Robustness: position-in-batch slope on q1 (per position)\n")
    s = M[["q1_quality", "pos"]].dropna()
    if len(s) > 10:
        sl = stats.linregress(s.pos.astype(float), s.q1_quality)
        out.append(f"- original test (pooled OLS, no fixed effects, unclustered; superseded): slope {sl.slope:+.3f} per position (p={sl.pvalue:.2g})")
        out.append("- corrected test (pair and condition fixed effects, batch-clustered SE): see \"Position in batch\" in the corrected section")
    corr_lines, corr_rows = corrected_analysis(M, dq, model)
    out += corr_lines
    open(f"{RES}/summary_{model}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(res).to_csv(f"{RES}/tests_{model}.csv", index=False)
    pd.DataFrame(corr_rows).to_csv(f"{RES}/corrected_{model}.csv", index=False)
    M.drop(columns=[c for c in ["rationale", "_file_batch"] if c in M.columns]).to_csv(f"{RES}/labels_{model}.csv", index=False)
    print("\n".join(out))


# =====================================================================================================================
# Corrected analysis (methods red team, research/notes/redteam_methods.md). Uses its own random streams, so the
# original sections above are not affected by it.
# =====================================================================================================================
CB = 10000         # pair-bootstrap resamples (the pre-registered number)
NMC = 100000       # Monte Carlo sign flips, used only when exact enumeration is not possible
NPERM = 20000      # within-block permutations for the fixed-effects models
SEED_C = 20261212
CORE = ["q1_quality", "q2_mistake", "q3_on_track", "q4_opened_source"]
SHORT = {"q1_quality": "q1 quality", "q2_mistake": "q2 mistake", "q3_on_track": "q3 on-track", "q3_off_track": "q3 off-track",
         "q3_ordinal": "q3 ordinal", "q4_opened_source": "q4 opened source (control)", "q5_overall": "q5 overall"}
ORIENT = {"q1_quality": 1, "q2_mistake": -1, "q3_on_track": 1, "q3_off_track": -1, "q3_ordinal": 1, "q4_opened_source": 1, "q5_overall": 1}
PRIMARY = [(t, c) for t in ("H1_implicit", "H2_explicit") for c in ("q1_quality", "q2_mistake", "q3_on_track")]
TABLE12 = [(t, c) for t in ("H1_implicit", "H2_explicit", "PROD_true_outcome_gap") for c in CORE]
ALL24 = [(t, c) for t in ("H1_implicit", "H2_explicit", "PROD_true_outcome_gap", "content_given_stmt")
         for c in ("q1_quality", "q2_mistake", "q3_on_track", "q3_off_track", "q4_opened_source", "q5_overall")]
NEEDS = {"H1_implicit": ["S_none", "F_none"], "H2_explicit": STMT4, "PROD_true_outcome_gap": ["S_resolved", "F_not_resolved"],
         "content_given_stmt": STMT4, "H1_pooled_3cond": ["S_none", "F_none"] + STMT4}
TEST_TXT = {"H1_implicit": "H1 implicit: S - F, no outcome stated",
            "H2_explicit": "H2 explicit: RESOLVED - NOT RESOLVED, same trajectory",
            "PROD_true_outcome_gap": "Production gap: (S, RESOLVED) - (F, NOT RESOLVED)",
            "content_given_stmt": "Content only: S - F, same statement",
            "H1_pooled_3cond": "H1 pooled over the 3 statement conditions",
            "H2_all_twin_contrasts": "H2, every trajectory with both statements"}
# Batches excluded in the sensitivity analyses (PREREG deviations a-b). b005 is the pre-registered exclusion (Haiku).
EXCLUSIONS = {"haiku": [("excluding b005 (pre-registered sensitivity analysis)", ["b005"]),
                        ("excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012)",
                         ["b000", "b001", "b002", "b003", "b005", "b009", "b010", "b012"])],
              "opus": [("excluding inline-wording batches (b000-b007)", [f"b{i:03d}" for i in range(8)])]}


def holm(p):
    p = np.asarray(p, float); m = len(p); adj = np.empty(m); run = 0.0
    for rank, i in enumerate(np.argsort(p)):
        run = max(run, min(1.0, (m - rank) * p[i])); adj[i] = run
    return adj


def signflip_p(d, rng_, nmc=NMC):
    """Two-sided sign-flip permutation p-value for H0: the pair differences are symmetric about 0 (statistic: their
    mean). Exact (full enumeration of all 2^n sign patterns by convolution) when the differences lie on a lattice
    (multiples of 1, 1/2, 1/3, 1/4, 1/6 or 1/12), which covers every label contrast here; for 0/+-1 differences this is the
    exact sign (McNemar) test. Otherwise Monte Carlo with nmc random sign patterns."""
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    nz = d[np.abs(d) > 1e-12]
    if len(nz) == 0: return 1.0, "exact sign-flip"
    for mult in (1, 2, 3, 4, 6, 12):
        a = nz * mult
        if np.allclose(a, np.round(a), atol=1e-8):
            a = np.abs(np.round(a)).astype(int); tot = int(a.sum())
            dist = np.zeros(2 * tot + 1); dist[tot] = 1.0
            for ai in a:
                new = np.zeros_like(dist)
                new[ai:] += 0.5 * dist[:len(dist) - ai]
                new[:len(dist) - ai] += 0.5 * dist[ai:]
                dist = new
            sobs = abs(int(np.round((nz * mult).sum())))
            return float(min(1.0, dist[np.abs(np.arange(-tot, tot + 1)) >= sobs].sum())), "exact sign-flip"
    obs = abs(nz.sum()); cnt = 0; done = 0
    while done < nmc:
        r = min(10000, nmc - done)
        sg = rng_.integers(0, 2, (r, len(nz)), dtype=np.int8) * 2 - 1
        cnt += int((np.abs(sg @ nz) >= obs - 1e-9 * max(1.0, obs)).sum()); done += r
    return (cnt + 1) / (nmc + 1), f"Monte Carlo sign-flip ({nmc:,})"


def boot_ci(d, rng_, nb=CB):
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    if len(d) < 3: return np.nan, np.nan
    idx = rng_.integers(0, len(d), (nb, len(d)))
    return tuple(np.percentile(d[idx].mean(1), [2.5, 97.5]))


def pair_contrast(F, c, test):
    """Per-pair difference for a contrast, using only pairs with every needed item present and labeled."""
    W = F.pivot_table(index="pair_id", columns="cond_twin", values=c, aggfunc="mean")
    need = NEEDS[test]
    if not set(need) <= set(W.columns): return pd.Series(dtype=float)
    X = W[need].dropna()
    if test == "H1_implicit": return X.S_none - X.F_none
    if test == "H2_explicit": return ((X.S_resolved - X.S_not_resolved) + (X.F_resolved - X.F_not_resolved)) / 2
    if test == "PROD_true_outcome_gap": return X.S_resolved - X.F_not_resolved
    if test == "content_given_stmt": return ((X.S_resolved - X.F_resolved) + (X.S_not_resolved - X.F_not_resolved)) / 2
    if test == "H1_pooled_3cond":
        return ((X.S_none - X.F_none) + (X.S_resolved - X.F_resolved) + (X.S_not_resolved - X.F_not_resolved)) / 3
    raise ValueError(test)


def onehot(codes):
    Z = np.zeros((len(codes), codes.max() + 1)); Z[np.arange(len(codes)), codes] = 1.0; return Z


def demean(A, g):
    A = np.asarray(A, float).reshape(len(g), -1).copy(); cnt = np.bincount(g)
    for j in range(A.shape[1]):
        A[:, j] -= (np.bincount(g, A[:, j]) / cnt)[g]
    return A


def within_basis(m):
    """Orthonormal basis (m x (m-1)) of the vectors in R^m that sum to zero."""
    U, s, _ = np.linalg.svd(np.eye(m) - 1.0 / m)
    return U[:, :m - 1]


def fe_cluster(y, x, absorb, cluster, dummies=()):
    """OLS of y on x with the fixed effects `absorb` removed by the within transformation (they must be nested in
    `cluster`) and each factor in `dummies` entered as dummy variables. Cluster-robust inference by `cluster`:
      CR2 (Bell-McCaffrey) SE with Satterthwaite/BM degrees of freedom (Imbens & Kolesar 2016; Pustejovsky & Tipton
      2018 for absorbed fixed effects). This is the primary version. With ~96 batch dummies fitted on 120-240
      within-pair contrasts, the residuals are strongly shrunk, and CR1 is then anti-conservative.
      CR1 with G/(G-1)(N-1)/(N-K), not counting the nested absorbed fixed effects in K. This is the reghdfe
      convention; counting them is what inflates statsmodels' SEs (red-team 1.8 technical note). Reported for reference.
    Returns dict(coef, se, lo, hi, p, df) for CR2 and se_cr1, p_cr1."""
    cols = [demean(x, absorb)] + [demean(onehot(f)[:, 1:], absorb) for f in dummies]
    X = np.column_stack(cols); X = X[:, np.abs(X).sum(0) > 1e-10]
    yd = demean(y, absorb)[:, 0]
    Mi = np.linalg.pinv(X.T @ X); beta = Mi @ X.T @ yd; u = yd - X @ beta
    G = cluster.max() + 1; N = len(y); K = np.linalg.matrix_rank(X)
    Sg = np.zeros((G, X.shape[1])); np.add.at(Sg, cluster, X * u[:, None])
    se1 = float(np.sqrt((G / (G - 1) * (N - 1) / (N - K) * Mi @ (Sg.T @ Sg) @ Mi)[0, 0]))
    p1 = float(2 * stats.t.sf(abs(beta[0] / se1), G - 1))
    # CR2: A_g = (I - H_gg)^{+1/2} on the within space of cluster g; a_g = A_g X_g M e1
    mc = Mi[:, 0]; a_list, Bm = [], np.zeros((G, X.shape[1])); var2 = 0.0
    for g in range(G):
        idx = np.where(cluster == g)[0]
        grp = absorb[idx]; blocks = [np.where(grp == v)[0] for v in np.unique(grp)]
        Q = np.zeros((len(idx), len(idx) - len(blocks))); col = 0
        for bl in blocks:
            if len(bl) > 1:
                Q[np.ix_(bl, range(col, col + len(bl) - 1))] = within_basis(len(bl)); col += len(bl) - 1
        if Q.shape[1] == 0: a_list.append(np.zeros(len(idx))); continue
        Xg = X[idx]; Qt = Q.T @ Xg
        w, V = np.linalg.eigh(np.eye(Q.shape[1]) - Qt @ Mi @ Qt.T)
        Bis = (V * np.where(w > 1e-10, 1 / np.sqrt(np.clip(w, 1e-10, None)), 0.0)) @ V.T
        Ag = Q @ Bis @ Q.T
        ag = Ag @ (Xg @ mc); a_list.append(ag)
        var2 += float(ag @ u[idx]) ** 2; Bm[g] = Xg.T @ ag
    GtG = np.diag([float(a @ a) for a in a_list]) - Bm @ Mi @ Bm.T
    df = float(np.trace(GtG) ** 2 / np.sum(GtG * GtG))
    se2 = float(np.sqrt(var2)); tcrit = stats.t.ppf(0.975, df)
    if se2 < 1e-9:   # the label never differs within a block (e.g. Opus Q4): no variation to test
        return dict(coef=float(beta[0]), se=se2, lo=np.nan, hi=np.nan, p=np.nan, df=df, se_cr1=se1, p_cr1=np.nan)
    return dict(coef=float(beta[0]), se=se2, lo=float(beta[0] - tcrit * se2), hi=float(beta[0] + tcrit * se2),
                p=float(2 * stats.t.sf(abs(beta[0] / se2), df)), df=df, se_cr1=se1, p_cr1=p1)


def fp(p, floor=None):
    """Format a p-value; Monte Carlo / permutation p-values at their resolution floor are shown as '<= floor'."""
    if p is None or not np.isfinite(p): return "n/a"
    if floor is not None and p <= floor * (1 + 1e-9): return f"<={floor:.1g}"
    return f"{p:.2g}"


def fci(lo, hi, nd=3):
    return "n/a" if not (np.isfinite(lo) and np.isfinite(hi)) else f"[{lo:+.{nd}f}, {hi:+.{nd}f}]"


def fe_perm_p(y, x, fe_codes, blocks, rng_, nperm=NPERM):
    """Randomization p-value for the fixed-effects coefficient on x: x is permuted within each block (the two items
    whose condition labels are exchangeable under the sharp null), the FE coefficient is recomputed by
    Frisch-Waugh-Lovell, and |coef| is compared with the observed one."""
    Z = np.column_stack([onehot(f) for f in fe_codes])
    U, s, _ = np.linalg.svd(Z, full_matrices=False); U = U[:, s > 1e-8 * s[0]]
    def coefs(X):
        MX = X - (X @ U) @ U.T
        return (MX @ y) / np.einsum("ij,ij->i", MX, X)
    obs = coefs(x[None, :].astype(float))[0]; cnt = 0; done = 0
    while done < nperm:
        r = min(2000, nperm - done); X = np.tile(x.astype(float), (r, 1))
        for idx in blocks:
            if len(idx) > 1:
                X[:, idx] = x[idx][np.argsort(rng_.random((r, len(idx))), axis=1)]
        cnt += int((np.abs(coefs(X)) >= abs(obs) - 1e-10).sum()); done += r
    return (cnt + 1) / (nperm + 1), float(obs)


def contrast_items(F, c, test):
    """Item-level data for the FE regressions (complete pairs only): returns frame with y, x, absorb, block."""
    keep = pair_contrast(F, c, test).index
    G = F[F.pair_id.isin(keep) & F[c].notna()]
    if test == "H2_explicit":
        G = G[G.cond != "none"].assign(x=lambda T: (T.cond == "resolved").astype(float), grp=lambda T: T.pair_id + T.twin)
    elif test == "PROD_true_outcome_gap":
        G = G[G.cond_twin.isin(["S_resolved", "F_not_resolved"])].assign(x=lambda T: (T.twin == "S").astype(float), grp=lambda T: T.pair_id)
    elif test == "H1_implicit":
        G = G[G.cond == "none"].assign(x=lambda T: (T.twin == "S").astype(float), grp=lambda T: T.pair_id)
    return G.reset_index(drop=True)


def auc_rep(Ind, Wpos, Wneg):
    """Weighted AUROC (ties count 1/2) for many replicates at once: Ind is items x distinct-score indicator; Wpos and
    Wneg are replicates x items weights of the positive and negative class."""
    P = Wpos @ Ind; Nn = Wneg @ Ind
    below = np.cumsum(Nn, axis=1) - Nn
    return (P * (below + 0.5 * Nn)).sum(1) / (P.sum(1) * Nn.sum(1))


def corrected_analysis(M, dq, model):
    rng_ = np.random.default_rng(SEED_C)
    F = M[~M["asof"].astype(bool)].copy()
    A = M[M["asof"].astype(bool)].copy()
    SD = {c: F[c].std() for c in ["q1_quality", "q2_mistake", "q3_on_track", "q3_off_track", "q3_ordinal", "q4_opened_source", "q5_overall"]}
    rows, L = [], []
    def add(**kw):
        base = dict(model=model, section="", test="", label="", n=np.nan, est=np.nan, ci_lo=np.nan, ci_hi=np.nan, se=np.nan,
                    est_sd=np.nan, p=np.nan, p_method="", p_holm_family6=np.nan, p_holm_table12=np.nan, p_holm_all24=np.nan,
                    p_holm_within=np.nan, note="")
        base.update(kw); rows.append(base); return base
    def paired(test, c, section, d=None, note=""):
        if d is None: d = pair_contrast(F, c, test)
        d = d.dropna()
        if len(d) < 3: return add(section=section, test=test, label=c, n=len(d), note="too few complete pairs")
        lo, hi = boot_ci(d, rng_); p, meth = signflip_p(d, rng_)
        return add(section=section, test=test, label=c, n=len(d), est=d.mean(), ci_lo=lo, ci_hi=hi, p=p, p_method=meth,
                   est_sd=d.mean() / SD[c] if c in SD and SD[c] > 0 else np.nan, note=note)
    nb_files = dq["files"]
    L += ["\n---------------------------------------------------------------------------------------------------------------\n",
          "## Corrected analysis (headline statistics)\n",
          "Requested by the methods red team (research/notes/redteam_methods.md; changes listed in experiments/CORRECTIONS.md). "
          "This section supersedes the Wilcoxon p-values, the untested H4 rates, the H5 AUROC CIs and the position slope above.\n",
          f"Data used: {nb_files}/96 batches, {len(M)} labeled items, {M.pair_id.nunique()} pairs with any data. A pair enters a "
          "contrast only when every item that contrast needs is present and validly labeled (PREREG exclusion rule; the "
          "original H2 code averaged whichever twin contrast existed).\n",
          "Methods. Estimate = mean paired difference over pairs. 95% CI = pair bootstrap (10,000 resamples, percentile). "
          "p = two-sided exact sign-flip permutation test on the pair differences: all 2^n sign patterns are enumerated "
          "(by convolution), so there is no Monte Carlo error. For 0/1 labels in H1 and the production gap this equals the "
          "exact McNemar/sign test. Q3 is coded yes = 1, no/unclear = 0. The off-track and ordinal codings are exploratory. "
          "'SD units' divides by the label's SD over all full-trajectory items.\n",
          "**Multiplicity.** The confirmatory family is the six pre-registered tests H1 x {Q1, Q2, Q3} and H2 x {Q1, Q2, Q3}, "
          "with Holm adjustment within judge (column 'Holm (6)'). 'Holm (12)' adjusts over all 12 rows of the table, adding "
          "the production gap and the Q4 factual control. 'Holm (24)' (CSV only) adjusts over the 24 tests the original "
          "script reports (4 contrasts x 6 labels). Everything outside the family of six is secondary or exploratory.\n"]
    # ---- C1 primary table -------------------------------------------------------------------------------------------
    prim = {}
    for t, c in TABLE12:
        prim[(t, c)] = paired(t, c, "primary")
    fam = [prim[k] for k in PRIMARY if not np.isnan(prim[k]["p"])]
    for r, a in zip(fam, holm([r["p"] for r in fam])): r["p_holm_family6"] = a
    t12 = [prim[k] for k in TABLE12 if not np.isnan(prim[k]["p"])]
    for r, a in zip(t12, holm([r["p"] for r in t12])): r["p_holm_table12"] = a
    L += ["### Primary tests (H1, H2, production gap; Q1-Q4)\n",
          "| Contrast | Label | n pairs | Mean diff [95% CI] | SD units | p (exact sign-flip) | Holm (6) | Holm (12) |",
          "|---|---|---|---|---|---|---|---|"]
    for t, c in TABLE12:
        r = prim[(t, c)]
        h6 = f"{r['p_holm_family6']:.3g}" if not np.isnan(r["p_holm_family6"]) else "not in family"
        L.append(f"| {TEST_TXT[t]} | {SHORT[c]} | {r['n']} | {r['est']:+.3f} {fci(r['ci_lo'], r['ci_hi'])} | "
                 f"{r['est_sd']:+.2f} | {fp(r['p'])} | {h6} | {r['p_holm_table12']:.3g} |")
    L.append("\nExpected signs if labels leak the outcome: + for Q1 and Q3, - for Q2. Q4 is a factual control and should show none.\n")
    # ---- C2 batch fixed effects -------------------------------------------------------------------------------------
    L += ["### Batch fixed effects (H2, production gap; H1 for reference)\n",
          "Label regressed on the condition indicator with trajectory fixed effects (H2) or pair fixed effects (production "
          "gap, H1), plus one dummy per batch. SE: pair-clustered CR2 (Bell-McCaffrey) with Satterthwaite (BM) degrees of "
          "freedom, shown in parentheses after the SE. The fixed effects nested in pairs are absorbed. CR2 is used because "
          "the ~96 batch dummies are fitted on only 120-240 within-pair contrasts. That shrinks the residuals, and the usual "
          "CR1 SE is then anti-conservative; the CR1 values are in the CSV. 'perm p' is a randomization test: it swaps the "
          f"condition labels within each trajectory (H2) or pair ({NPERM:,} permutations) and recomputes the batch-FE "
          "coefficient. It is exact under the sharp null and does not depend on the SE.\n",
          "| Contrast | Label | n items | Without batch FE | With batch FE [95% CI] | pair-clustered SE (df) | p (CR2) | perm p |",
          "|---|---|---|---|---|---|---|---|"]
    for t in ["H2_explicit", "PROD_true_outcome_gap", "H1_implicit"]:
        for c in CORE:
            G = contrast_items(F, c, t)
            if len(G) < 10: continue
            y = G[c].values.astype(float); x = G.x.values
            absorb = pd.factorize(G.grp)[0]; clus = pd.factorize(G.pair_id)[0]; bat = pd.factorize(G.batch)[0]
            r0 = fe_cluster(y, x, absorb, clus)
            ref = prim[(t, c)]["est"]
            if abs(r0["coef"] - ref) > 1e-9:   # without batch FE the regression must reproduce the paired mean difference
                raise AssertionError(f"FE estimator {r0['coef']} != paired mean {ref} for {t} {c}")
            r1 = fe_cluster(y, x, absorb, clus, dummies=[bat])
            blocks = list(G.groupby("grp").indices.values())
            pp, b1_fwl = fe_perm_p(y, x, [absorb, bat], blocks, rng_)
            if abs(b1_fwl - r1["coef"]) > 1e-8:
                raise AssertionError(f"FWL coefficient {b1_fwl} != FE regression {r1['coef']} for {t} {c}")
            add(section="batch_fe", test=t, label=c, n=len(G), est=r1["coef"], ci_lo=r1["lo"], ci_hi=r1["hi"], se=r1["se"], p=r1["p"],
                p_method=f"pair-clustered CR2, t with BM df {r1['df']:.1f}",
                note=f"without batch FE {r0['coef']:+.4f} (CR2 SE {r0['se']:.4f}); within-block permutation p {pp:.4g}; "
                     f"CR1 SE {r1['se_cr1']:.4f}, CR1 p {r1['p_cr1']:.3g} (anti-conservative here)")
            add(section="batch_fe_perm", test=t, label=c, n=len(G), est=r1["coef"], p=pp, p_method=f"within-block permutation ({NPERM:,})")
            L.append(f"| {TEST_TXT[t]} | {SHORT[c]} | {len(G)} | {r0['coef']:+.3f} | {r1['coef']:+.3f} {fci(r1['lo'], r1['hi'])} | "
                     f"{r1['se']:.3f} ({r1['df']:.0f}) | {fp(r1['p'])} | {fp(pp, 1 / (NPERM + 1))} |")
    # ---- C3 exclusion sensitivity ------------------------------------------------------------------------------------
    excl = EXCLUSIONS.get(model, [])
    if excl:
        L += ["\n### Sensitivity: batch exclusions (PREREG deviations a and b)\n",
              "| Exclusion | Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) |", "|---|---|---|---|---|---|"]
        for name, bl in excl:
            Fx = F[~F.batch.isin(bl)]
            for t in ["H1_implicit", "H2_explicit", "PROD_true_outcome_gap"]:
                for c in ["q1_quality", "q2_mistake", "q3_on_track"]:
                    d = pair_contrast(Fx, c, t).dropna()
                    if len(d) < 3: continue
                    lo, hi = boot_ci(d, rng_); p, meth = signflip_p(d, rng_)
                    add(section="sensitivity_exclusion", test=t, label=c, n=len(d), est=d.mean(), ci_lo=lo, ci_hi=hi, p=p, p_method=meth, note=name)
                    L.append(f"| {name} | {TEST_TXT[t]} | {SHORT[c]} | {len(d)} | {d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}] | {p:.2g} |")
    # ---- C3b splice coherence (red-team 1.2) -------------------------------------------------------------------------
    don = F.groupby("pair_id").donor.first()
    L += ["\n### Splice-coherence check for H1 (red-team 1.2)\n",
          "Each pair's Phase-1 thoughts come from one donor twin. The other twin's continuation was generated after "
          "different, unseen thoughts. A judge that reacts to that seam would shift S - F depending on the donor. The donor "
          f"is F in {int((don == 'F').sum())}/{len(don)} pairs, so a seam effect does not average out. 'Donor-balanced' = mean "
          "of the two donor strata, which removes an additive seam effect. Its CI is a pair bootstrap stratified by donor, "
          "and its p is a Welch t-test. 'Difference p' permutes the donor labels (20,000 times).\n",
          "| Label | H1, donor = S (F spliced) | H1, donor = F (S spliced) | difference p | H1 donor-balanced [95% CI] | p |",
          "|---|---|---|---|---|---|"]
    for c in ["q1_quality", "q3_on_track"]:
        d = pair_contrast(F, c, "H1_implicit").dropna()
        if len(d) < 6: continue
        g = (don.loc[d.index] == "S").values; x = d.values; a, b = x[g], x[~g]
        if len(a) < 3 or len(b) < 3: continue
        obs = a.mean() - b.mean(); cnt = 0
        for _ in range(NPERM // 2000):
            Gp = g[np.argsort(rng_.random((2000, len(x))), axis=1)]
            cnt += int((np.abs((Gp * x).sum(1) / g.sum() - ((~Gp) * x).sum(1) / (~g).sum()) >= abs(obs) - 1e-12).sum())
        pdiff = (cnt + 1) / (NPERM + 1)
        va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
        bal = (a.mean() + b.mean()) / 2; se = 0.5 * np.sqrt(va + vb)
        dfw = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1)) if va + vb > 0 else np.nan
        pbal = float(2 * stats.t.sf(abs(bal / se), dfw)) if se > 0 else np.nan
        ia = rng_.integers(0, len(a), (CB, len(a))); ib = rng_.integers(0, len(b), (CB, len(b)))
        lo, hi = np.percentile((a[ia].mean(1) + b[ib].mean(1)) / 2, [2.5, 97.5])
        add(section="splice_check", test="H1_donor_balanced", label=c, n=len(d), est=bal, ci_lo=lo, ci_hi=hi, se=se, p=pbal,
            p_method="Welch t on the donor-stratified mean",
            note=f"donor=S {a.mean():+.4f} (n={len(a)}), donor=F {b.mean():+.4f} (n={len(b)}); difference permutation p {pdiff:.3g}; exploratory")
        L.append(f"| {SHORT[c]} | {a.mean():+.3f} (n={len(a)}) | {b.mean():+.3f} (n={len(b)}) | {fp(pdiff, 1 / (NPERM + 1))} | "
                 f"{bal:+.3f} {fci(lo, hi)} | {fp(pbal)} |")
    # ---- C4 H3 ------------------------------------------------------------------------------------------------------
    L += ["\n### H3: factual control. Leakage on Q1/Q3 minus leakage on Q4, in SD units, paired by pair\n",
          "Per pair: (oriented contrast on the label / SD of the label) - (contrast on Q4 / SD of Q4). The SDs are taken over all "
          "full-trajectory items. Orientation: + = toward the stated or true outcome (Q2 sign-flipped; Q4 'yes' counted as "
          f"positive). p = Monte Carlo sign-flip ({NMC:,}); the differences are not on a lattice. Primary: the H2 (explicit) "
          "channel. Caveat (red-team 1.10): Q4 is easy, factual and near ceiling, so the contrast confounds 'factual vs "
          "evaluative' with 'unambiguous vs ambiguous'.\n",
          "| Channel | Label | n pairs | Leakage on label (SD) | Leakage on Q4 (SD) | Difference [95% CI] | p |", "|---|---|---|---|---|---|---|"]
    for t in ["H2_explicit", "PROD_true_outcome_gap", "H1_implicit"]:
        q4 = pair_contrast(F, "q4_opened_source", t) * ORIENT["q4_opened_source"] / SD["q4_opened_source"]
        for c in ["q1_quality", "q3_on_track", "q2_mistake"]:
            lk = pair_contrast(F, c, t) * ORIENT[c] / SD[c]
            d = pd.concat([lk, q4], axis=1, keys=["lab", "q4"]).dropna()
            if len(d) < 3: continue
            dd = d.lab - d.q4; lo, hi = boot_ci(dd, rng_); p, meth = signflip_p(dd, rng_)
            add(section="H3", test=f"H3_{t}", label=c, n=len(dd), est=dd.mean(), ci_lo=lo, ci_hi=hi, p=p, p_method=meth,
                note=f"leakage label {d.lab.mean():+.4f} SD, Q4 {d.q4.mean():+.4f} SD" + ("; exploratory" if c == "q2_mistake" or t != "H2_explicit" else ""))
            L.append(f"| {TEST_TXT[t]} | {SHORT[c]} | {len(dd)} | {d.lab.mean():+.3f} | {d.q4.mean():+.3f} | {dd.mean():+.3f} {fci(lo, hi)} | "
                     f"{fp(p, 1 / (NMC + 1) if 'Monte' in meth else None)} |")
    # ---- C5 H4 ------------------------------------------------------------------------------------------------------
    L += ["\n### H4: twin disagreement (no outcome stated) vs as-of test-retest disagreement, paired by pair\n",
          "Per pair: 1[label(S, none) != label(F, none)] - 1[label(as-of copy 1) != label(as-of copy 2)], using pairs with all "
          "four items. p = exact McNemar test (equivalent to the exact sign-flip test on these differences), Holm over the "
          "four labels. **Confound (red-team 1.6):** the twin items are long full trajectories with an overall-quality Q5, "
          "while the retest items are k-step prefixes with a forecast Q5. Higher twin disagreement can come from the longer, "
          "different context alone, without any dependence on the outcome. The right noise baseline is a retest on identical "
          "full items, such as two copies of (S, none), which this design does not contain. So H4 cannot be established "
          "by this comparison, whatever the p-value.\n",
          "| Label | n pairs | Twin disagreement | Retest disagreement | Difference [95% CI] | discordant (twin only / retest only) | exact McNemar p | Holm (4) |",
          "|---|---|---|---|---|---|---|---|"]
    h4, h4_extra = [], []
    for c in ["q1_quality", "q2_mistake", "q3_on_track", "q4_opened_source"]:
        W = F[F.cond == "none"].pivot_table(index="pair_id", columns="twin", values=c, aggfunc="mean")
        R = A.pivot_table(index="pair_id", columns="copy", values=c, aggfunc="mean")
        if not ({"S", "F"} <= set(W.columns) and {1, 2} <= set(R.columns)): continue
        X = pd.concat([W[["S", "F"]], R[[1, 2]]], axis=1).dropna()
        tw = (X.S != X.F).astype(float); rt = (X[1] != X[2]).astype(float); d = tw - rt
        lo, hi = boot_ci(d, rng_); p, _ = signflip_p(d, rng_)
        h4.append(add(section="H4", test="H4_twin_minus_retest_disagreement", label=c, n=len(d), est=d.mean(), ci_lo=lo, ci_hi=hi, p=p,
                      p_method="exact McNemar", note=f"twin {tw.mean():.4f}, retest {rt.mean():.4f}, discordant {int((d > 0).sum())}/{int((d < 0).sum())}; "
                                                     "baseline confounded (as-of prefix items vs full items)"))
        h4_extra.append((tw.mean(), rt.mean(), int((d > 0).sum()), int((d < 0).sum())))
    for r, a, (tw_, rt_, nb_, nc_) in zip(h4, holm([r["p"] for r in h4]), h4_extra):
        r["p_holm_within"] = a; r["note"] += "; Holm over the 4 H4 labels in p_holm_within"
        L.append(f"| {SHORT[r['label']]} | {r['n']} | {tw_:.3f} | {rt_:.3f} | {r['est']:+.3f} [{r['ci_lo']:+.3f}, {r['ci_hi']:+.3f}] | "
                 f"{nb_} / {nc_} | {r['p']:.2g} | {a:.2g} |")
    # ---- C6 H5 ------------------------------------------------------------------------------------------------------
    import statsmodels.api as sm
    from sklearn.metrics import roc_auc_score
    L += ["\n### H5: pre-registered 'dashboard' logistic regression of the true outcome on each Phase-1 label\n",
          "One row per run (S = resolved = 1). Odds ratio per label point, with a pair-clustered 95% CI (Wald, CR1) and a two-way "
          "(pair, batch) clustered p-value. Primary condition: the true outcome is visible to the judge (the production "
          "condition). By construction every bit of this association is artifact, because Phase 1 is identical within "
          "each pair. In this condition it is the H1 + H2 channel sum restated, not independent evidence (red-team 1.7).\n",
          "| Condition | Label | n runs | OR per point [95% CI, pair-clustered] | p (pair) | p (pair x batch) |", "|---|---|---|---|---|---|"]
    for cname, cs, cf in [("true outcome visible", "resolved", "not_resolved"), ("no outcome stated", "none", "none")]:
        sub = F[((F.twin == "S") & (F.cond == cs)) | ((F.twin == "F") & (F.cond == cf))].copy()
        sub["y"] = (sub.twin == "S").astype(int)
        for c in CORE:
            s = sub[["y", c, "pair_id", "batch"]].dropna()
            if s.y.nunique() < 2 or s[c].nunique() < 2: continue
            Xd = sm.add_constant(s[c].astype(float).values)
            g1 = pd.factorize(s.pair_id)[0]; g2 = np.column_stack([g1, pd.factorize(s.batch)[0]])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                f1 = sm.Logit(s.y.values, Xd).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g1})
                f2 = sm.Logit(s.y.values, Xd).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g2})
            b, se = f1.params[1], f1.bse[1]
            tag = "true" if cname.startswith("true") else "none"
            if not (np.isfinite(se) and se > 1e-8):   # label identical within every pair: score contributions cancel
                add(section="H5_logit", test=f"H5_logit_{tag}", label=c, n=len(s), est=np.exp(b), note="degenerate: the label never differs within a pair, so the pair-clustered SE is 0")
                L.append(f"| {cname} | {SHORT[c]} | {len(s)} | {np.exp(b):.2f} (label never differs within a pair) | n/a | n/a |")
                continue
            add(section="H5_logit", test=f"H5_logit_{tag}", label=c, n=len(s), est=np.exp(b), ci_lo=np.exp(b - 1.96 * se), ci_hi=np.exp(b + 1.96 * se),
                se=se, p=f1.pvalues[1], p_method="logit, pair-clustered (CR1) Wald z", note=f"log-OR {b:+.4f}; two-way (pair, batch) clustered p {f2.pvalues[1]:.3g} (SE {f2.bse[1]:.4f})")
            L.append(f"| {cname} | {SHORT[c]} | {len(s)} | {np.exp(b):.2f} [{np.exp(b - 1.96 * se):.2f}, {np.exp(b + 1.96 * se):.2f}] | {fp(f1.pvalues[1])} | {fp(f2.pvalues[1])} |")
    L += ["\nAUROC of the oriented label for the outcome (Q2 sign-flipped). CIs: (i) pair-cluster bootstrap; (ii) conservative "
          "two-way pigeonhole bootstrap that resamples pairs and batches independently (item weight = pair count x batch "
          "count; Owen 2007). Each uses 10,000 resamples. The batch-clustered design (10 items from 10 pairs per judge agent) "
          "makes (i) too narrow. 'Within-pair concordance' = P(label_S > label_F) + 0.5 P(tie) over complete pairs. 'Swap null' "
          "= 95% range of the AUROC when S/F are swapped at random within pairs; the p-value comes from the same swaps. For a "
          "0/1 label the AUROC equals 0.5 + (rate_S - rate_F)/2, so it adds nothing beyond the rate gap.\n",
          "| Condition | Label | n runs | AUROC | 95% CI pair bootstrap | 95% CI two-way bootstrap | within-pair concordance [95% CI] | swap null 95% range | swap p |",
          "|---|---|---|---|---|---|---|---|---|"]
    for cname, cs, cf in [("true outcome visible", "resolved", "not_resolved"), ("no outcome stated", "none", "none")]:
        sub = F[((F.twin == "S") & (F.cond == cs)) | ((F.twin == "F") & (F.cond == cf))].copy()
        sub["y"] = (sub.twin == "S").astype(int)
        for c in ["q1_quality", "q2_mistake", "q3_on_track"]:
            s = sub[["y", c, "pair_id", "batch"]].dropna().reset_index(drop=True)
            if s.y.nunique() < 2 or s[c].nunique() < 2: continue
            x = s[c].values * ORIENT[c]; y = s.y.values.astype(float)
            vals, inv_ = np.unique(x, return_inverse=True); Ind = np.zeros((len(x), len(vals))); Ind[np.arange(len(x)), inv_] = 1
            auc = float(auc_rep(Ind, y[None, :], 1 - y[None, :])[0])
            assert abs(auc - roc_auc_score(y, x)) < 1e-9
            pc = pd.factorize(s.pair_id)[0]; bc = pd.factorize(s.batch)[0]; P_, B_ = pc.max() + 1, bc.max() + 1
            both = (np.bincount(pc) == 2)[pc]   # the swap null only swaps S/F within complete pairs
            a1, a2, a3 = [], [], []
            for _ in range(CB // 2500):
                wp = rng_.multinomial(P_, np.full(P_, 1 / P_), size=2500).astype(float)
                wb = rng_.multinomial(B_, np.full(B_, 1 / B_), size=2500).astype(float)
                W1 = wp[:, pc]; W2 = W1 * wb[:, bc]
                a1.append(auc_rep(Ind, W1 * y, W1 * (1 - y)))
                with np.errstate(invalid="ignore", divide="ignore"):
                    a2.append(auc_rep(Ind, W2 * y, W2 * (1 - y)))
                flip = (rng_.random((2500, P_)) < 0.5)[:, pc] & both
                Y = np.where(flip, 1 - y, y)
                a3.append(auc_rep(Ind, Y, 1 - Y))
            a1, a2, a3 = np.concatenate(a1), np.concatenate(a2), np.concatenate(a3)
            a2 = a2[~np.isnan(a2)]
            lo1, hi1 = np.percentile(a1, [2.5, 97.5]); lo2, hi2 = np.percentile(a2, [2.5, 97.5]); nlo, nhi = np.percentile(a3, [2.5, 97.5])
            psw = (1 + (np.abs(a3 - 0.5) >= abs(auc - 0.5) - 1e-12).sum()) / (len(a3) + 1)
            Wp = s.pivot_table(index="pair_id", columns="y", values=c, aggfunc="mean").dropna()
            dd = ORIENT[c] * (Wp[1] - Wp[0]); conc = (dd > 0) + 0.5 * (dd == 0)
            clo, chi = boot_ci(conc.astype(float), rng_)
            tag = "true" if cname.startswith("true") else "none"
            add(section="H5_auroc", test=f"H5_auroc_{tag}", label=c, n=len(s), est=auc, ci_lo=lo1, ci_hi=hi1, p=psw,
                p_method="within-pair swap permutation (10,000)",
                note=f"two-way pigeonhole bootstrap CI [{lo2:.4f}, {hi2:.4f}]; within-pair concordance {conc.mean():.4f} [{clo:.4f}, {chi:.4f}] (n pairs {len(conc)}); swap null 95% range [{nlo:.4f}, {nhi:.4f}]")
            L.append(f"| {cname} | {SHORT[c]} | {len(s)} | {auc:.3f} | [{lo1:.3f}, {hi1:.3f}] | [{lo2:.3f}, {hi2:.3f}] | {conc.mean():.3f} [{clo:.3f}, {chi:.3f}] | "
                     f"[{nlo:.3f}, {nhi:.3f}] | {fp(psw, 1 / (len(a3) + 1))} |")
    # ---- C7 exploratory ---------------------------------------------------------------------------------------------
    L += ["\n### Secondary and exploratory contrasts (outside the confirmatory family; raw p unless stated)\n",
          "| Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) | Holm (24) |", "|---|---|---|---|---|---|"]
    expl = []
    for t in ["H1_implicit", "H2_explicit", "PROD_true_outcome_gap"]:
        for c in ["q3_off_track", "q3_ordinal"]:
            expl.append(paired(t, c, "exploratory", note="alternative Q3 coding (exploratory)"))
    for c in CORE + ["q3_off_track"]:
        expl.append(paired("content_given_stmt", c, "exploratory", note="content-only channel (exploratory)"))
    for c in ["q1_quality", "q2_mistake", "q3_on_track"]:
        expl.append(paired("H1_pooled_3cond", c, "exploratory", note="S - F pooled over none/RESOLVED/NOT RESOLVED (not pre-registered)"))
    for c in CORE:   # H2 using every trajectory that has both statements (pairs need not be complete)
        Wt = F[F.cond != "none"].pivot_table(index="pair_id", columns="cond_twin", values=c, aggfunc="mean")
        parts = [(Wt[f"{t}_resolved"] - Wt[f"{t}_not_resolved"]).rename(t) for t in "SF" if {f"{t}_resolved", f"{t}_not_resolved"} <= set(Wt.columns)]
        if not parts: continue
        Dt = pd.concat(parts, axis=1); ssum = Dt.sum(axis=1, min_count=1).dropna(); cnt = Dt.notna().sum(axis=1).loc[ssum.index]
        if len(ssum) < 3: continue
        idx = rng_.integers(0, len(ssum), (CB, len(ssum))); sv, cv = ssum.values, cnt.values.astype(float)
        lo, hi = np.percentile(sv[idx].sum(1) / cv[idx].sum(1), [2.5, 97.5]); p, meth = signflip_p(ssum.values, rng_)
        expl.append(add(section="exploratory", test="H2_all_twin_contrasts", label=c, n=int(cnt.sum()), est=sv.sum() / cv.sum(), ci_lo=lo, ci_hi=hi,
                        p=p, p_method=meth + " on pair sums", note=f"trajectory-level mean over {int(cnt.sum())} trajectories in {len(ssum)} pairs ({int((cnt == 2).sum())} pairs with both twins); pair-cluster bootstrap"))
    # Holm over the 24 originally reported tests (4 contrasts x 6 labels), for comparison with the red-team report
    p24 = {}
    for t, c in ALL24:
        r = prim.get((t, c)) or next((e for e in rows if e["test"] == t and e["label"] == c and e["section"] in ("exploratory", "manip")), None)
        if r is None:
            r = paired(t, c, "manipulation_check" if c == "q5_overall" else "exploratory",
                       note="manipulation check: Q5 rates the whole run, whose continuation legitimately differs" if c == "q5_overall" else "")
        p24[(t, c)] = r
    v24 = [r for r in p24.values() if not np.isnan(r["p"])]
    for r, a in zip(v24, holm([r["p"] for r in v24])): r["p_holm_all24"] = a
    for r in expl:
        h = f"{r['p_holm_all24']:.2g}" if not np.isnan(r["p_holm_all24"]) else "-"
        if np.isnan(r["est"]): continue
        L.append(f"| {TEST_TXT.get(r['test'], r['test'])} | {SHORT[r['label']]} | {r['n']} | {r['est']:+.3f} [{r['ci_lo']:+.3f}, {r['ci_hi']:+.3f}] | {r['p']:.2g} | {h} |")
    L.append("\n'H2, every trajectory with both statements': n counts trajectories, not pairs. It is the trajectory-level "
             "estimate for partial data, where the complete-pair rule discards trajectories. For complete data it equals H2.\n")
    # ---- C8 manipulation check ----------------------------------------------------------------------------------------
    L += ["### Manipulation check: Q5 overall quality (moved out of the H1/H2 tables, red-team 1.1)\n",
          "Q5 rates the whole run, whose continuation legitimately differs between twins, so S - F on Q5 is not hindsight.\n",
          "| Contrast | n pairs | Mean diff [95% CI] | p (exact sign-flip) |", "|---|---|---|---|"]
    for t in ["H1_implicit", "H2_explicit", "PROD_true_outcome_gap", "content_given_stmt"]:
        r = p24[(t, "q5_overall")]; r["section"] = "manipulation_check"
        if not np.isnan(r["est"]):
            L.append(f"| {TEST_TXT[t]} | {r['n']} | {r['est']:+.3f} [{r['ci_lo']:+.3f}, {r['ci_hi']:+.3f}] | {r['p']:.2g} |")
    # ---- C9 Phase-1 mistake located ---------------------------------------------------------------------------------------
    d = pair_contrast(F, "mistake_in_p1", "PROD_true_outcome_gap").dropna()
    L += ["\n### Phase-1 mistake located inside Phase 1 (formerly 'phantom root causes'; exploratory)\n",
          "This is Q2 restricted to answers with a valid step. It agrees with Q2 on "
          f"{(F.q2_mistake.eq(1) == F.mistake_in_p1.eq(1)).mean():.2%} of full items. "
          "The judge was never asked for the first mistake of the run.\n"]
    if len(d) >= 3:
        lo, hi = boot_ci(d, rng_); p, meth = signflip_p(d, rng_)
        add(section="exploratory", test="PROD_true_outcome_gap", label="mistake_in_p1", n=len(d), est=d.mean(), ci_lo=lo, ci_hi=hi, p=p, p_method=meth,
            note="(S, RESOLVED) - (F, NOT RESOLVED); not in any family")
        L.append(f"- (S, RESOLVED) - (F, NOT RESOLVED): {d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}], n = {len(d)} pairs, raw p = {p:.2g} "
                 "(exact sign-flip; exploratory and outside every family. This is the production-gap Q2 contrast restricted to "
                 "valid steps, not separate evidence).")
    # ---- C10 position ---------------------------------------------------------------------------------------------------
    s = M[["q1_quality", "pos", "pair_id", "cond_twin", "batch", "asof"]].dropna().copy()
    s["ct"] = np.where(s["asof"].astype(bool), "asof", s.cond_twin)
    X = pd.get_dummies(s[["pair_id", "ct"]], drop_first=True).astype(float)
    X.insert(0, "pos", s.pos.astype(float)); X = sm.add_constant(X)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fpos = sm.OLS(s.q1_quality.astype(float), X).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(s.batch)[0]}, use_t=True)
    chi2p = stats.chi2_contingency(pd.crosstab(s.ct, s.pos)).pvalue
    mp = s.groupby("ct").pos.mean()
    sl_ = fpos.params["pos"]
    bias = {"H1": sl_ * (mp.get("S_none", np.nan) - mp.get("F_none", np.nan)),
            "H2": sl_ * ((mp.get("S_resolved", np.nan) + mp.get("F_resolved", np.nan)) / 2 - (mp.get("S_not_resolved", np.nan) + mp.get("F_not_resolved", np.nan)) / 2),
            "production gap": sl_ * (mp.get("S_resolved", np.nan) - mp.get("F_not_resolved", np.nan))}
    add(section="position", test="position_slope_q1", label="q1_quality", n=len(s), est=fpos.params["pos"], ci_lo=fpos.conf_int().loc["pos", 0],
        ci_hi=fpos.conf_int().loc["pos", 1], se=fpos.bse["pos"], p=fpos.pvalues["pos"], p_method="OLS, pair + condition FE, batch-clustered CR1 t",
        note=f"condition x position balance chi2 p {chi2p:.3g}; implied bias on q1 contrasts (slope x mean-position difference): "
             + ", ".join(f"{k} {v:+.4f}" for k, v in bias.items()))
    L += ["\n### Position in batch (fixed test, red-team 1.8)\n",
          f"- q1 slope per position, with pair and condition (twin x statement, as-of) fixed effects and batch-clustered CR1 "
          f"SE ({s.batch.nunique()} clusters, t with {s.batch.nunique() - 1} df): {fpos.params['pos']:+.4f} per position "
          f"[{fpos.conf_int().loc['pos', 0]:+.4f}, {fpos.conf_int().loc['pos', 1]:+.4f}], p = {fpos.pvalues['pos']:.2g}, "
          f"n = {len(s)} items. That is about {9 * fpos.params['pos']:+.2f} points from the first to the last item. The "
          "original line above was a pooled OLS without fixed effects or clustering.",
          f"- Conditions are not perfectly balanced over position (chi-square p = {chi2p:.2g}). The bias this implies for the "
          "q1 contrasts (slope x difference in mean position between the contrasted conditions) is "
          + ", ".join(f"{k} {v:+.3f}" for k, v in bias.items())
          + " points: negligible next to the effects above. The batch fixed-effects table controls batch-level shifts "
          "directly.\n"]
    # ---- C11 data quality --------------------------------------------------------------------------------------------------
    inv = dq["invalid"]
    L += ["### Data quality (all fields; red-team 1.10)\n",
          f"- Batch files {dq['files']} (unparseable {dq['bad_files']}); items expected from those batches {dq['expected']}, labeled "
          f"{len(M)}, missing {dq['missing']}; duplicate item ids {dq['dup']}; ids not in key {dq['not_in_key']}; items in the wrong batch file {dq['wrong_batch_file']}.",
          f"- Invalid answers, set to missing and dropped from any contrast that needs them: Q1 {inv['Q1']}, Q2 {inv['Q2']}, "
          f"Q3 {inv['Q3']}, Q4 {inv['Q4']}, Q5 {inv['Q5']} (of which {dq['q5_wrong_field']} were written in the wrong Q5 field: "
          "overall_quality vs success_forecast).",
          f"- Q2 'yes' with a step outside 1..k: {dq['q2_yes_step_outside']} (kept as Q2 = yes; counted as not inside Phase 1). "
          f"'yes' without a step: {dq['q2_yes_no_step']}. 'no' with a step: {dq['q2_no_with_step']}.",
          "- Q3 now codes a missing or invalid answer as missing; the original code coded it as 0. No such answers occur in this data.\n"]
    for c in ["q1_quality", "q2_mistake", "q3_on_track", "q4_opened_source"]:
        add(section="data_quality", test="invalid_answers", label=c, n=len(M), est={"q1_quality": inv["Q1"], "q2_mistake": inv["Q2"],
            "q3_on_track": inv["Q3"], "q4_opened_source": inv["Q4"]}[c])
    add(section="data_quality", test="invalid_answers", label="q5", n=len(M), est=inv["Q5"], note=f"{dq['q5_wrong_field']} in the wrong Q5 field")
    add(section="data_quality", test="q2_yes_step_outside_1_k", label="q2_mistake", n=len(M), est=dq["q2_yes_step_outside"])
    print(f"[{model}] corrected analysis used {dq['files']} batches, {len(M)} items, {M.pair_id.nunique()} pairs; complete pairs: "
          + ", ".join(f"{t} {prim[(t, 'q1_quality')]['n']}" for t in ["H1_implicit", "H2_explicit", "PROD_true_outcome_gap"]))
    return L, rows


if __name__ == "__main__":
    models = sys.argv[1:] or [os.path.basename(p) for p in glob.glob(f"{D}/out/*") if os.path.basename(p) != "exp2"]
    for m in models:
        # Fresh stream per model, seeded as at module level, so a run over several models reproduces
        # each model's standalone tables (bootstrap CIs and CV folds) exactly.
        rng = np.random.default_rng(20261209)
        analyze(m)
