"""Held-out calibration of action-class effects at the Llama SWE-agent branch nodes (8B, 70B and 405B pooled), with
joint estimators. This is the red team's re-analysis of pilot §8 (research/notes/redteam_methods.md, P.1) and the
pooled column of the REPORT.md §5.1 calibration table.

Nodes and folds are the pilot's (experiments/pilot/heldout_branch_validation.py, KEEP_ALL=1): 29,622 nodes; 5 folds
by context (task x model), seed 1. Each estimator is fitted on 4 folds, and on the held-out fold the node-demeaned
outcome is regressed on the node-demeaned prediction. Reported: the slope's mean ± SD over the 5 folds, the pooled
slope over all held-out rows with a context-cluster SE, and the mean held-out correlation.

Joint estimators (all classes fitted together):
- node FE: one regression on all class dummies with node fixed effects (hindsight_audit joint_effects);
- naive rows: class means over node rows;
- naive "ever did X": multiple regression of the run outcome on all has_<class> flags;
- within-task "ever did X": the same with task fixed effects.
The per-class rows are the pilot's published estimators, kept as a check that the nodes and folds match.

Usage: python -I experiments/redteam/heldout_calibration_joint.py   (writes results/heldout_calibration_joint.md)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from nodes import HAS, load_runs, node_rows, run_rows  # noqa: E402
from hindsight_audit.natural_experiments import heldout_calibration, joint_effects  # noqa: E402

SEED, K = 1, 5
OUT = os.path.join(HERE, "results", "heldout_calibration_joint.md")


def demean(x, g):
    return x - x.groupby(g).transform("mean")


def fe(y, b, g):
    """Per-class fixed-effects slope of y on the 0/1 indicator b, strata g."""
    yd, bd = demean(y, g), demean(b, g)
    den = (bd ** 2).sum()
    return (bd * yd).sum() / den if den > 0 else 0.0


def ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def has_matrix(T):
    return np.column_stack([T[f"has_{c}"].astype(float).values for c in HAS])


def estimators(tr, Ttr):
    """{(estimator, version): {class: effect}} fitted on node rows tr and run rows Ttr."""
    per = {k: {} for k in ("node FE", "naive rows", 'naive "ever"', 'within-task "ever"')}
    for c in HAS:
        b, hb = (tr.cls == c).astype(float), Ttr[f"has_{c}"].astype(float)
        per["node FE"][c] = fe(tr.y, b, tr.node)
        per["naive rows"][c] = tr.y[b == 1].mean() - tr.y[b == 0].mean() if b.sum() > 0 else 0.0
        per['naive "ever"'][c] = Ttr.y[hb == 1].mean() - Ttr.y[hb == 0].mean() if 0 < hb.mean() < 1 else 0.0
        per['within-task "ever"'][c] = fe(Ttr.y, hb, Ttr.group)
    est = {(k, "per-class"): v for k, v in per.items()}
    est[("node FE", "joint")] = joint_effects(tr)
    est[("naive rows", "joint")] = tr.groupby("cls").y.mean().to_dict()
    X = has_matrix(Ttr)
    est[('naive "ever"', "joint")] = dict(zip(HAS, ols(np.column_stack([np.ones(len(Ttr)), X]), Ttr.y.values)[1:]))
    Xd = X - pd.DataFrame(X).groupby(Ttr.group.values).transform("mean").values
    est[('within-task "ever"', "joint")] = dict(zip(HAS, ols(Xd, demean(Ttr.y, Ttr.group).values)))
    return est


def main():
    runs = load_runs()
    _, R = node_rows(runs)
    T = run_rows(runs)
    groups = np.array(sorted(R.group.unique()), dtype=object)
    np.random.default_rng(SEED).shuffle(groups)
    fold = {g: i % K for i, g in enumerate(groups)}
    R["fold"] = R.group.map(fold)
    T["fold"] = T.group.map(fold).fillna(-1)   # contexts without nodes are always in training
    slopes, held = {}, {}
    for f in range(K):
        tr, te = R[R.fold != f], R[R.fold == f]
        yd = demean(te.y, te.node)
        for name, e in estimators(tr, T[T.fold != f]).items():
            p = demean(te.cls.map(e).fillna(0.0), te.node)
            slopes.setdefault(name, []).append(((p * yd).sum() / (p ** 2).sum(), np.corrcoef(p, yd)[0, 1]))
            held.setdefault(name, []).append(pd.DataFrame(dict(p=p.values, y=yd.values, g=te.group.values)))
    rows = []
    for name, v in slopes.items():
        v, P = np.array(v), pd.concat(held[name])
        den = (P.p ** 2).sum()
        s = (P.p * P.y).sum() / den
        se = np.sqrt(((P.p * (P.y - s * P.p)).groupby(P.g).sum() ** 2).sum()) / den
        rows.append(dict(estimator=name[0], version=name[1], fold_mean=v[:, 0].mean(), fold_sd=v[:, 0].std(),
                         pooled=s, pooled_se=se, corr=v[:, 1].mean()))
    t = pd.DataFrame(rows)
    order = ["node FE", 'within-task "ever"', 'naive "ever"', "naive rows"]
    t = t.sort_values(["version", "estimator"], key=lambda s: s.map(order.index) if s.name == "estimator" else s)
    check = heldout_calibration(R[["node", "group", "cls", "y"]], n_folds=K, seed=SEED)
    lines = [f"Node rows {len(R):,}, nodes {R.node.nunique():,}, contexts {R.group.nunique():,}; runs {len(T):,}. "
             f"Folds: {K} by context, seed {SEED}.", "",
             "| Estimator | Version | Held-out slope, mean ± SD over folds | Pooled slope (context-cluster SE) | "
             "Held-out corr, mean |", "|---|---|---|---|---|"]
    for r in t.itertuples():
        lines.append(f"| {r.estimator} | {r.version} | {r.fold_mean:.3f} ± {r.fold_sd:.3f} | {r.pooled:.3f} ({r.pooled_se:.3f}) "
                     f"| {r.corr:.4f} |")
    lines += ["", f"hindsight_audit.heldout_calibration on the same nodes and folds (node FE, joint): "
              f"{check['slope']:.3f} (SE {check['se']:.3f})."]
    print("\n".join(lines))
    with open(OUT, "w") as fh:
        fh.write("# Held-out calibration, joint estimators (Llama 8B, 70B and 405B pooled)\n\n"
                 "Written by experiments/redteam/heldout_calibration_joint.py. REPORT.md §5.1, pooled column, cites "
                 "the joint rows: node FE 0.96 ± 0.23 (pooled fit 0.93 ± 0.11), within-task 0.14 ± 0.08, naive "
                 "0.04 ± 0.03. research/notes/redteam_methods.md P.1 has the full table.\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
