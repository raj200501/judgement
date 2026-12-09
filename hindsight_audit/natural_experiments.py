"""Natural experiments at branch nodes: node fixed-effects linear probability model, cluster-robust SE by group.
At a node, sibling runs share an identical history; which action they sample next is (as-if) random given the
history, so outcome differences between branches estimate the action's causal value *for this agent*.
Include all nodes: restricting to nodes with mixed outcomes conditions on the outcome and inflates effects."""
import numpy as np, pandas as pd

def _rows(trajs, nodes, classify):
    rows = []
    for n_id, node in enumerate(nodes):
        for key, members in node.children.items():
            c = classify(key)
            for i in members:
                rows.append(dict(node=n_id, group=node.group, depth=node.depth, cls=c, y=float(trajs[i].outcome)))
    return pd.DataFrame(rows)

def node_effects(trajs, nodes, classify, min_rows=20):
    """Per action class: effect of choosing that class (vs siblings at the same node) on the outcome."""
    R = _rows(trajs, nodes, classify)
    out = []
    yd = R.y - R.groupby("node").y.transform("mean")
    for c in sorted(R.cls.unique()):
        b = (R.cls == c).astype(float)
        bd = b - b.groupby(R.node).transform("mean")
        den = float((bd ** 2).sum())
        if b.sum() < min_rows or den < 1e-9:
            continue
        beta = float((bd * yd).sum() / den); res = yd - beta * bd
        se = float(np.sqrt(((bd * res).groupby(R.group).sum() ** 2).sum()) / den)
        out.append(dict(action_class=c, n_rows=int(b.sum()), effect=beta, se=se, z=beta / se if se > 0 else np.nan))
    return pd.DataFrame(out).sort_values("effect").reset_index(drop=True), R

def joint_effects(R):
    """Joint node-FE regression: y = alpha_node + sum_c beta_c * 1[class=c] (+ error), all classes at once,
    with the most frequent class as reference (beta=0). Returns {class: beta}. Unlike the per-class contrasts in
    node_effects, these are mutually consistent, so beta_a - beta_b estimates the a-vs-b difference."""
    classes = list(R.cls.value_counts().index)
    ref, others = classes[0], classes[1:]
    if not others:
        return {ref: 0.0}
    X = np.column_stack([(R.cls == c).astype(float).values for c in others])
    X = X - pd.DataFrame(X).groupby(R.node.values).transform("mean").values
    y = (R.y - R.groupby("node").y.transform("mean")).values
    keep = (np.abs(X).sum(0) > 0)
    beta = np.zeros(len(others))
    if keep.any():
        beta[keep] = np.linalg.lstsq(X[:, keep], y, rcond=None)[0]
    out = {ref: 0.0}; out.update({c: float(b) for c, b in zip(others, beta)})
    return out

def heldout_calibration(R, n_folds=5, seed=0):
    """Fit joint class effects on train groups; on held-out groups, regress the node-demeaned outcome on the
    node-demeaned prediction. Slope 1 = calibrated, 0 = no predictive value. Classes unseen in training get 0."""
    rng = np.random.default_rng(seed)
    groups = np.array(sorted(R.group.unique(), key=str), dtype=object); rng.shuffle(groups)
    fold = {g: i % n_folds for i, g in enumerate(groups)}
    R = R.assign(fold=R.group.map(fold))
    preds = []
    for k in range(n_folds):
        tr, te = R[R.fold != k], R[R.fold == k]
        eff = joint_effects(tr)
        p = te.cls.map(eff).fillna(0.0)
        pd_ = p - p.groupby(te.node).transform("mean")
        yd = te.y - te.groupby("node").y.transform("mean")
        preds.append(pd.DataFrame(dict(pred=pd_, y=yd, group=te.group)))
    P = pd.concat(preds)
    den = (P.pred ** 2).sum()
    slope = float((P.pred * P.y).sum() / den) if den > 0 else np.nan
    # cluster-robust SE of the slope by group
    res = P.y - slope * P.pred
    se = float(np.sqrt(((P.pred * res).groupby(P.group).sum() ** 2).sum()) / den) if den > 0 else np.nan
    return dict(slope=slope, se=se, n=len(P))
