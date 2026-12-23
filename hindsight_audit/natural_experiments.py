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
    return pd.DataFrame(rows, columns=["node", "group", "depth", "cls", "y"])

def node_effects(trajs, nodes, classify, min_rows=20):
    """Per action class: effect of choosing that class (vs siblings at the same node) on the outcome."""
    R = _rows(trajs, nodes, classify)
    cols = ["action_class", "n_rows", "effect", "se", "z"]
    if R.empty:
        return pd.DataFrame(columns=cols), R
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
    return pd.DataFrame(out, columns=cols).sort_values("effect").reset_index(drop=True), R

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

def class_branch_nodes(contexts, groups, histories, classes, outcomes, min_runs=3, max_depth=12):
    """Decision nodes straight from logs. Runs of one context whose history keys agree on steps 0..d-1 are siblings at
    depth d; they are split by the class of their step-d action. A node is kept when >= 2 classes have >= min_runs
    runs. For exact identification use history keys that hash everything the agent saw and wrote (reasoning text,
    action, observation); at depth 0 the history is just the prompt, so the first action is randomized by sampling.
    Returns (nodes, R): nodes has one row per node; R has one row per (node, run) with columns node, group, depth,
    cls, y, run -- the input of joint_effects / heldout_calibration / contrast_effect."""
    from collections import defaultdict
    by = defaultdict(list)
    for i, c in enumerate(contexts): by[c].append(i)
    nodes, rows = [], []
    for ctx, idx0 in by.items():
        if len(idx0) < 2 * min_runs: continue
        frontier = {(): idx0}
        for d in range(max_depth):
            new = {}
            for pref, idx in frontier.items():
                at = [i for i in idx if len(histories[i]) > d and len(classes[i]) > d]
                byc = defaultdict(list)
                for i in at: byc[classes[i][d]].append(i)
                big = {c: v for c, v in byc.items() if len(v) >= min_runs}
                if len(big) >= 2:
                    nid = len(nodes)
                    nodes.append(dict(node=nid, context=ctx, group=groups[idx[0]], depth=d, n=len(at),
                                      branches={c: len(v) for c, v in big.items()}))
                    for i in at:
                        rows.append(dict(node=nid, group=groups[i], depth=d, cls=classes[i][d], y=float(outcomes[i]), run=i))
                ch = defaultdict(list)
                for i in at: ch[histories[i][d]].append(i)
                for k, v in ch.items():
                    if len(v) >= 2 * min_runs: new[pref + (k,)] = v
            frontier = new
            if not frontier: break
    return pd.DataFrame(nodes), pd.DataFrame(rows)

def contrast_effect(R, a, b, min_runs=3, n_boot=2000, seed=0):
    """Effect of choosing class a instead of b at nodes where both have >= min_runs sibling runs: per-node success-rate
    difference, weighted by 1/(1/n_a + 1/n_b), with a 95% CI from a bootstrap clustered by group. Also returns the
    share of those siblings that chose a, so effect * share is the gain available by never choosing the worse class."""
    G = R[R.cls.isin([a, b])].groupby(["node", "cls"]).agg(n=("y", "size"), s=("y", "mean"), group=("group", "first")).reset_index()
    W = G.pivot(index="node", columns="cls", values=["n", "s"]).dropna()
    if len(W) == 0 or a not in W["n"].columns or b not in W["n"].columns:
        return dict(n_nodes=0)
    W = W[(W["n"][a] >= min_runs) & (W["n"][b] >= min_runs)]
    if len(W) == 0: return dict(n_nodes=0)
    d = (W["s"][a] - W["s"][b]).values; w = (1 / (1 / W["n"][a] + 1 / W["n"][b])).values
    grp = G.drop_duplicates("node").set_index("node").loc[W.index, "group"].values
    est = float(np.sum(w * d) / np.sum(w))
    rng = np.random.default_rng(seed); ug = np.unique(grp); gi = {u: np.where(grp == u)[0] for u in ug}
    bs = []
    for _ in range(n_boot):
        take = np.concatenate([gi[u] for u in rng.choice(ug, len(ug))]); bs.append(np.sum(w[take] * d[take]) / np.sum(w[take]))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    share_a = float(W["n"][a].sum() / (W["n"][a].sum() + W["n"][b].sum()))
    return dict(n_nodes=int(len(W)), n_groups=int(len(ug)), effect=est, lo=float(lo), hi=float(hi), share_a=share_a)
