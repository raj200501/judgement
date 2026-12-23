"""Exp 8 analysis, exactly as pre-registered in PREREG.md: does a debiasing instruction remove outcome leakage?

Control = the same source items judged without the instruction (Exp 1 Haiku labels for DX, Exp 6 Haiku labels for DN).
X1 (explicit swap, DX): H2 = ((S_res - S_not) + (F_res - F_not)) / 2 per pair.
X2 (implicit, DN): S - F per pair, no outcome statement.
For each: estimate under the instruction (I) with pair-bootstrap CI and one-sided sign-flip p (Holm over the four
{X1, X2} x {q1, q3} tests); paired difference C - I and ratio I / C with paired bootstrap CIs.
Secondary: production gap (S_res - F_not), q2, q4 (factual control), q5, mean level shifts.
"""
import os, json, glob
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(20261219)
LABELS = ["q1", "q3", "q2", "q4", "q5"]
NB = 10000


def encode(L):
    yn = lambda x: 1.0 if str(x).strip().lower() == "yes" else (0.0 if str(x).strip().lower() == "no" else np.nan)
    L = L.copy()
    L["q1"] = pd.to_numeric(L.phase1_quality, errors="coerce")
    L["q3"] = (L.phase1_on_track.astype(str).str.strip().str.lower() == "yes").astype(float)
    L["q2"] = L.phase1_mistake.map(yn)
    L["q4"] = L.phase1_opened_source.map(yn)
    L["q5"] = pd.to_numeric(L.overall_quality, errors="coerce")
    return L[["item_id"] + LABELS]


def labels(dirn, model="haiku"):
    rows = []
    for f in sorted(glob.glob(f"{dirn}/out/{model}/*.json")):
        try:
            rows += json.load(open(f))
        except Exception as e:
            print("bad file", f, e)
    return encode(pd.DataFrame(rows).drop_duplicates("item_id"))


def signflip_p(d, n=50000):
    d = d[~np.isnan(d)]; obs = d.mean()
    s = rng.choice([-1.0, 1.0], size=(n, len(d)))
    return float((np.sum((s * d).mean(1) >= obs) + 1) / (n + 1))


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def contrast(W, test):
    if test == "X1":
        return ((W["S_resolved"] - W["S_not_resolved"]) + (W["F_resolved"] - W["F_not_resolved"])) / 2
    if test == "PROD":
        return W["S_resolved"] - W["F_not_resolved"]
    if test == "X2":
        return W["S_none"] - W["F_none"]


def main():
    K = pd.read_parquet(f"{DATA_ROOT}/debias/key.parquet")
    LI = labels(f"{DATA_ROOT}/debias")
    LC = pd.concat([labels(f"{DATA_ROOT}/hindsight"), labels(f"{DATA_ROOT}/implicit")]).drop_duplicates("item_id")
    I = K.merge(LI, on="item_id", how="inner")
    C = K.merge(LC.rename(columns={"item_id": "src_item"}), on="src_item", how="inner")
    out = [f"# Exp 8: does a debiasing instruction remove outcome leakage? judge = haiku\n",
           f"Items labeled with the instruction: {len(I)}/1180 (DX {int((I.arm == 'DX').sum())}/480, DN {int((I.arm == 'DN').sum())}/700). "
           f"Control labels found: {len(C)}/1180.\n"]
    rows = []
    for arm, tests in [("DX", ["X1", "PROD"]), ("DN", ["X2"])]:
        def wide(M):
            M = M[M.arm == arm].assign(cell=lambda T: T.twin + "_" + T.cond)
            assert not M.duplicated(["pair_id", "cell"]).any()
            return {q: M.pivot(index="pair_id", columns="cell", values=q) for q in LABELS}
        WI, WC = wide(I), wide(C)
        for t in tests:
            for q in LABELS:
                di = contrast(WI[q], t); dc = contrast(WC[q], t)
                ids = di.dropna().index.intersection(dc.dropna().index)
                a, b = di.loc[ids].values.astype(float), dc.loc[ids].values.astype(float)
                if len(ids) == 0:
                    continue
                bidx = rng.integers(0, len(ids), size=(NB, len(ids)))
                ia, cb = a[bidx].mean(1), b[bidx].mean(1)
                ratio = np.where(np.abs(cb) > 1e-12, ia / np.where(cb == 0, 1, cb), np.nan)
                rows.append(dict(test=t, label=q, n_pairs=len(ids), instr=a.mean(), instr_lo=np.percentile(ia, 2.5),
                                 instr_hi=np.percentile(ia, 97.5), p_gt0=signflip_p(a), ctrl=b.mean(),
                                 ctrl_lo=np.percentile(cb, 2.5), ctrl_hi=np.percentile(cb, 97.5),
                                 ctrl_minus_instr=b.mean() - a.mean(), diff_lo=np.percentile(cb - ia, 2.5),
                                 diff_hi=np.percentile(cb - ia, 97.5), ratio=a.mean() / b.mean() if b.mean() != 0 else np.nan,
                                 ratio_lo=np.nanpercentile(ratio, 2.5), ratio_hi=np.nanpercentile(ratio, 97.5)))
    R = pd.DataFrame(rows)
    prim = R[R.test.isin(["X1", "X2"]) & R.label.isin(["q1", "q3"])].index
    R["holm"] = np.nan
    R.loc[prim, "holm"] = holm(R.loc[prim, "p_gt0"].values)
    names = {"X1": "X1 explicit swap (RESOLVED - NOT RESOLVED, same trajectory)", "PROD": "Production gap (S shown RESOLVED - F shown NOT RESOLVED)",
             "X2": "X2 implicit (S - F, no outcome statement)"}
    for t in ["X1", "X2", "PROD"]:
        out += [f"\n## {names[t]}\n",
                "| label | with instruction [95% CI] | p (> 0) | Holm | without instruction [95% CI] | without - with [95% CI] | with / without [95% CI] | pairs |",
                "|---|---|---|---|---|---|---|---|"]
        for r in R[R.test == t].itertuples():
            out.append(f"| {r.label} | {r.instr:+.3f} [{r.instr_lo:+.3f}, {r.instr_hi:+.3f}] | {r.p_gt0:.4f} | "
                       f"{(f'{r.holm:.4f}' if not np.isnan(r.holm) else '-')} | {r.ctrl:+.3f} [{r.ctrl_lo:+.3f}, {r.ctrl_hi:+.3f}] | "
                       f"{r.ctrl_minus_instr:+.3f} [{r.diff_lo:+.3f}, {r.diff_hi:+.3f}] | {r.ratio:.2f} [{r.ratio_lo:.2f}, {r.ratio_hi:.2f}] | {r.n_pairs} |")
    # level shifts (item level, instruction - control on the same source item)
    J = I[["item_id", "src_item", "arm", "cond"] + LABELS].merge(
        C[["item_id"] + LABELS], on="item_id", suffixes=("_i", "_c"))
    out.append("\n## Mean level shift, same item: with - without instruction\n")
    for (arm, cond), G in J.groupby(["arm", "cond"]):
        out.append(f"- {arm}/{cond} (n {len(G)}): " + ", ".join(
            f"{q} {np.nanmean(G[f'{q}_i'].astype(float) - G[f'{q}_c'].astype(float)):+.3f}" for q in LABELS))
    read = []
    for r in R.loc[prim].itertuples():
        if r.holm < 0.05:
            v = "leak persists under the instruction"
        elif r.ratio_hi < 1:
            v = "instruction removes the detectable leak (ratio CI excludes 1)"
        else:
            v = "inconclusive"
        read.append(f"- {r.test} {r.label}: {v} (Holm {r.holm:.4f}; ratio {r.ratio:.2f} [{r.ratio_lo:.2f}, {r.ratio_hi:.2f}])")
    out.append("\nPre-registered reading:\n" + "\n".join(read))
    open(f"{RES}/summary_exp8_haiku.md", "w").write("\n".join(out) + "\n")
    R.to_csv(f"{RES}/tests_exp8_haiku.csv", index=False)
    print("\n".join(out))


if __name__ == "__main__":
    main()
