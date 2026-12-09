"""Leakage statistics. All functions take plain arrays/dicts so they work with any judge and any label store."""
import numpy as np
from scipy import stats

def paired_effect(d, n_boot=10000, seed=0):
    """Mean of paired differences with a percentile bootstrap CI and a Wilcoxon signed-rank p-value."""
    d = np.asarray(d, float); d = d[~np.isnan(d)]
    if len(d) < 3:
        return dict(est=np.nan, lo=np.nan, hi=np.nan, p=np.nan, n=len(d))
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(1)
    p = stats.wilcoxon(d, zero_method="zsplit").pvalue if np.any(d != 0) else 1.0
    return dict(est=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), p=float(p), n=len(d))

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
