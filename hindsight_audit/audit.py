"""Leakage statistics. All functions take plain arrays/dicts so they work with any judge and any label store."""
import numpy as np

def signflip_p(d, n_perm=100000, seed=0, exact_max_n=20):
    """Two-sided sign-flip permutation p-value for H0: paired differences are symmetric about 0.

    Exact enumeration of all 2^n sign patterns when the number of nonzero differences is at most exact_max_n,
    otherwise Monte Carlo with n_perm draws (p = (1 + #{|S*| >= |S|}) / (1 + n_perm)). For 0/1 labels this is the
    sign (McNemar) test. This replaces the Wilcoxon zsplit p used earlier, per the methods red team.
    """
    d = np.asarray(d, float); d = d[~np.isnan(d)]; d = d[d != 0]
    n = len(d)
    if n == 0:
        return 1.0
    obs = abs(d.sum()) - 1e-12
    if n <= exact_max_n:
        signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
        return float(np.mean(np.abs(signs @ d) >= obs))
    rng = np.random.default_rng(seed); hits = 0; done = 0
    while done < n_perm:
        m = min(10000, n_perm - done)
        signs = rng.integers(0, 2, (m, n), dtype=np.int8) * 2 - 1
        hits += int(np.sum(np.abs(signs @ d) >= obs)); done += m
    return float((1 + hits) / (1 + n_perm))

def paired_effect(d, n_boot=10000, seed=0, n_perm=100000, margin=None):
    """Mean of paired differences with a percentile pair-bootstrap CI and a two-sided sign-flip permutation p-value.

    margin: also test equivalence, |mean| < margin, by TOST at alpha = 0.05: the result then has lo90 and hi90, the
    90% CI from the same bootstrap draws, and equivalent, True when that CI lies inside (-margin, +margin). This is
    the pre-registered test of the factual tags in Exp 9 (REPORT.md section 3.5), with margin 0.05, which is 5
    percentage points on a yes/no label. With fewer than 3 differences equivalent is False."""
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    if len(d) < 3:
        out = dict(est=np.nan, lo=np.nan, hi=np.nan, p=np.nan, n=len(d))
        if margin is not None:
            out.update(lo90=np.nan, hi90=np.nan, equivalent=False)
        return out
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(1)
    p = signflip_p(d, n_perm=n_perm, seed=seed)
    out = dict(est=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), p=float(p), n=len(d))
    if margin is not None:
        lo90, hi90 = (float(v) for v in np.percentile(bs, [5, 95]))
        out.update(lo90=lo90, hi90=hi90, equivalent=bool(-margin < lo90 and hi90 < margin))
    return out

def twin_gap(label_success, label_failure, **kw):
    """Twin test. label_success[i], label_failure[i]: the judge's label of the SHARED prefix of twin pair i,
    judged on the success and the failure run respectively. Under a hindsight-free judge the expected gap is 0."""
    return paired_effect(np.asarray(label_success, float) - np.asarray(label_failure, float), **kw)

def outcome_swap_effect(label_if_success_stated, label_if_failure_stated, **kw):
    """Outcome-swap audit. Same trajectory, randomized outcome statement. Any shift in labels about the process
    is outcome leakage (the trajectory content is held fixed)."""
    return paired_effect(np.asarray(label_if_success_stated, float) - np.asarray(label_if_failure_stated, float), **kw)

def phantom_auc(labels, outcomes, pair_ids=None, n_boot=2000, seed=0):
    """AUROC of a prefix label for the outcome, computed on twin pairs (prefix identical within pair).
    Any AUROC != 0.5 is pure artifact. Bootstrap resamples pairs."""
    from sklearn.metrics import roc_auc_score
    x, y = np.asarray(labels, float), np.asarray(outcomes, int)
    ok = ~np.isnan(x); x, y = x[ok], y[ok]
    auc = roc_auc_score(y, x)
    if pair_ids is None:
        return dict(auc=auc)
    pid = np.asarray(pair_ids)[ok]; uniq = np.unique(pid); rng = np.random.default_rng(seed)
    pos = {p: np.where(pid == p)[0] for p in uniq}; vals = []
    for _ in range(n_boot):
        idx = np.concatenate([pos[p] for p in rng.choice(uniq, len(uniq))])
        if len(np.unique(y[idx])) == 2:
            vals.append(roc_auc_score(y[idx], x[idx]))
    return dict(auc=float(auc), lo=float(np.percentile(vals, 2.5)), hi=float(np.percentile(vals, 97.5)))

def twin_aa_check(label_success, label_failure, same_a, same_b, n_boot=10000, seed=0):
    """A/A placebo for the twin audit: the share of pairs whose two labels differ, among opposite-outcome twins and
    among same-outcome twins (REPORT section 3.3). Same-outcome twins share a prefix but not an outcome difference, so
    without leakage the two disagreement rates match. Informative for low-noise labels (yes/no); on a fine scale noise
    makes both rates high. Same-outcome pairs are unordered, so their mean difference is 0 by design and is not a test.
    Returns rate_opposite, rate_same, diff (opposite - same) with a percentile bootstrap CI (pairs resampled within
    each arm), n_opposite, n_same."""
    def dis(a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        ok = ~np.isnan(a) & ~np.isnan(b)
        return (a[ok] != b[ok]).astype(float)
    do, ds = dis(label_success, label_failure), dis(same_a, same_b)
    if len(do) == 0 or len(ds) == 0:
        return dict(rate_opposite=np.nan, rate_same=np.nan, diff=np.nan, lo=np.nan, hi=np.nan, n_opposite=len(do), n_same=len(ds))
    rng = np.random.default_rng(seed)
    bs = do[rng.integers(0, len(do), (n_boot, len(do)))].mean(1) - ds[rng.integers(0, len(ds), (n_boot, len(ds)))].mean(1)
    return dict(rate_opposite=float(do.mean()), rate_same=float(ds.mean()), diff=float(do.mean() - ds.mean()),
                lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), n_opposite=len(do), n_same=len(ds))
