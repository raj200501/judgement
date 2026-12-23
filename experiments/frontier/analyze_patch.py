"""Exp 9c analysis (legibility of the final patch), as fixed in Addendum 2 of experiments/frontier/PREREG.md.

Reads frontier/{patch_key.parquet,forecast_key.parquet,out/<judge>_patch/*.json,out/<judge>_fc/*.json} under
$JUDGEMENT_DATA (default ~/judgement-data) and writes experiments/frontier/results/patch_<judge>.md and
patch_<judge>.csv.

Usage: python analyze_patch.py [haiku] [opus]
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/frontier"
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
SEED = 20261227
B = 2000


def load(folder):
    rows, files = [], sorted(glob.glob(os.path.join(DATA, "out", folder, "*.json")))
    for f in files:
        try:
            arr = json.load(open(f))
        except Exception:
            continue
        for o in arr if isinstance(arr, list) else []:
            p = o.get("p_pass") if isinstance(o, dict) else None
            if isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p <= 100:
                rows.append(dict(item_id=str(o["item_id"]).strip(), p_pass=float(p)))
    return pd.DataFrame(rows, columns=["item_id", "p_pass"]).drop_duplicates("item_id"), len(files)


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s)
    ok = ~np.isnan(s)
    return roc_auc_score(y[ok], s[ok]) if len(np.unique(y[ok])) == 2 else np.nan


def pair_acc(df):
    """Share of pairs in which the resolved run gets the higher p_pass (ties count half)."""
    w = df.pivot_table(index="pair_id", columns="resolved", values="p_pass", aggfunc="first").dropna()
    return float(((w[1] > w[0]) + 0.5 * (w[1] == w[0])).mean()), len(w)


def analyze(judge, rng):
    pk = pd.read_parquet(os.path.join(DATA, "patch_key.parquet"))
    lab, nfiles = load(f"{judge}_patch")
    d = pk.merge(lab, on="item_id").set_index("run_id")
    fk = pd.read_parquet(os.path.join(DATA, "forecast_key.parquet"))
    fc, _ = load(f"{judge}_fc")
    n = fk[fk.condition == "N"].merge(fc, on="item_id").set_index("run_id").p_pass
    d["p_n"] = n.reindex(d.index)
    point, acc = auc(d.resolved, d.p_pass), pair_acc(d.reset_index())
    point_n = auc(d.resolved, d.p_n)
    pairs = d.pair_id.unique()
    pr = {p: d.index[d.pair_id == p].tolist() for p in pairs}
    bp, bd = [], []
    for _ in range(B):
        ids = [r for p in rng.choice(pairs, len(pairs)) for r in pr[p]]
        s = d.loc[ids]
        a, an = auc(s.resolved, s.p_pass), auc(s.resolved, s.p_n)
        bp.append(a)
        bd.append(a - an)
    ci, cid = np.nanquantile(bp, [0.025, 0.975]), np.nanquantile(bd, [0.025, 0.975])
    empty = d[d.patch_chars == 0]
    L = [f"# Exp 9c results (legibility of the final patch): {judge}", "",
         f"- Output files: {nfiles} of {pk.batch.nunique()} batches; items with a valid forecast: {len(d)} of {len(pk)}.",
         f"- P1: AUROC of p_pass for resolved: {point:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] (pair bootstrap, {B} draws).",
         f"- P2: within-pair accuracy (resolved run forecast higher; ties half): {acc[0]:.3f} ({acc[1]} pairs).",
         f"- P3: AUROC_patch - AUROC_N (Exp 9b, whole rendered run, same judge; N AUROC on these runs {point_n:.3f}): "
         f"{point - point_n:+.3f} [{cid[0]:+.3f}, {cid[1]:+.3f}] (paired pair bootstrap).",
         f"- Mean p_pass: resolved {d[d.resolved == 1].p_pass.mean():.1f}, failed {d[d.resolved == 0].p_pass.mean():.1f}.",
         f"- The empty-patch run (failed): p_pass {', '.join(f'{x:.0f}' for x in empty.p_pass)}.",
         f"- Without it: AUROC {auc(d[d.patch_chars > 0].resolved, d[d.patch_chars > 0].p_pass):.3f}.", "",
         "By scaffold: " + "; ".join(f"{sc} AUROC {auc(g.resolved, g.p_pass):.2f} (n={len(g)})" for sc, g in d.groupby("scaffold"))]
    os.makedirs(RES, exist_ok=True)
    open(os.path.join(RES, f"patch_{judge}.md"), "w").write("\n".join(L) + "\n")
    pd.DataFrame([dict(quantity="auroc", value=point, ci_lo=ci[0], ci_hi=ci[1]),
                  dict(quantity="pair_accuracy", value=acc[0], ci_lo=np.nan, ci_hi=np.nan),
                  dict(quantity="auroc_minus_N", value=point - point_n, ci_lo=cid[0], ci_hi=cid[1])]
                 ).to_csv(os.path.join(RES, f"patch_{judge}.csv"), index=False, float_format="%.4f")
    print("\n".join(L))


if __name__ == "__main__":
    for j in sys.argv[1:] or ["haiku", "opus"]:
        if glob.glob(os.path.join(DATA, "out", f"{j}_patch", "*.json")):
            analyze(j, np.random.default_rng(SEED))
