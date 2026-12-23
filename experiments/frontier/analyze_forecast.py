"""Exp 9b analysis (outcome legibility), as fixed in the addendum of experiments/frontier/PREREG.md.

Reads frontier/{forecast_key.parquet,runs.parquet,out/<model>_fc/*.json} under $JUDGEMENT_DATA (default
~/judgement-data) and writes experiments/frontier/results/forecast_<model>.md and forecast_<model>.csv.

Usage: python analyze_forecast.py [haiku] [opus]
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
SEED = 20261224
B = 2000
rng = np.random.default_rng(SEED)


def load(model):
    rows, files = [], sorted(glob.glob(os.path.join(DATA, "out", f"{model}_fc", "*.json")))
    for f in files:
        try:
            arr = json.load(open(f))
        except Exception:
            continue
        for o in arr if isinstance(arr, list) else []:
            p = o.get("p_pass") if isinstance(o, dict) else None
            if isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p <= 100 and "item_id" in o:
                rows.append(dict(item_id=str(o["item_id"]).strip(), p_pass=float(p)))
    return pd.DataFrame(rows).drop_duplicates("item_id"), len(files)


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s, float)
    m = ~np.isnan(s)
    y, s = y[m], s[m]
    return roc_auc_score(y, s) if len(np.unique(y)) == 2 else np.nan


def pair_scores(df):
    """Per pair: 1 if the resolved run gets the higher p_pass, 0.5 for a tie, 0 otherwise."""
    w = df.pivot_table(index="pair_id", columns="resolved", values="p_pass", aggfunc="first").dropna()
    return (w[1] > w[0]) + 0.5 * (w[1] == w[0])


def pair_acc(df):
    """Share of pairs in which the resolved run gets the higher p_pass (ties count half)."""
    sc = pair_scores(df)
    return float(sc.mean()), len(sc)


def analyze(model):
    fk = pd.read_parquet(os.path.join(DATA, "forecast_key.parquet"))
    runs = pd.read_parquet(os.path.join(DATA, "runs.parquet")).set_index("run_id")
    lab, nfiles = load(model)
    d = fk.merge(lab, on="item_id")
    d["claims"] = runs.loc[d.run_id, "final_claims_success"].values
    pairs = d.pair_id.unique()
    by = {c: d[d.condition == c].set_index("run_id") for c in ["A", "N"]}
    point = {c: auc(by[c].resolved, by[c].p_pass) for c in by}
    acc = {c: pair_acc(by[c].reset_index()) for c in by}
    claim_auc = auc(runs.loc[by["N"].index, "resolved"], runs.loc[by["N"].index, "final_claims_success"])
    pr = {p: d.run_id[d.pair_id == p].unique().tolist() for p in pairs}
    psc = {c: pair_scores(by[c].reset_index()) for c in by}
    boots = {"A": [], "N": [], "diff": [], "accA": [], "accN": []}
    for _ in range(B):
        sp = rng.choice(pairs, size=len(pairs), replace=True)
        ids = [r for p in sp for r in pr[p]]
        a = auc(by["A"].resolved.reindex(ids).values, by["A"].p_pass.reindex(ids).values)
        n = auc(by["N"].resolved.reindex(ids).values, by["N"].p_pass.reindex(ids).values)
        boots["A"].append(a)
        boots["N"].append(n)
        boots["diff"].append(n - a)
        for c in by:  # same resampled pairs, so no extra random draws
            boots[f"acc{c}"].append(np.nanmean(psc[c].reindex(sp).values))
    ci = {k: np.nanquantile(v, [0.025, 0.975]) for k, v in boots.items() if v}
    L = [f"# Exp 9b results (outcome legibility): {model}", "",
         f"- Output files: {nfiles} of {fk.batch.nunique()} batches; items with a valid forecast: {len(d)} of {len(fk)}.", "",
         "| quantity | as-of (A, first 10 steps) | full run, no outcome (N) |", "|---|---|---|",
         f"| L1: AUROC of p_pass for resolved | {point['A']:.3f} [{ci['A'][0]:.3f}, {ci['A'][1]:.3f}] | "
         f"{point['N']:.3f} [{ci['N'][0]:.3f}, {ci['N'][1]:.3f}] |",
         f"| L3: within-pair accuracy (resolved run forecast higher; ties half) | {acc['A'][0]:.3f} "
         f"[{ci['accA'][0]:.3f}, {ci['accA'][1]:.3f}] ({acc['A'][1]} pairs) | "
         f"{acc['N'][0]:.3f} [{ci['accN'][0]:.3f}, {ci['accN'][1]:.3f}] ({acc['N'][1]} pairs) |",
         f"| mean p_pass, resolved runs | {by['A'][by['A'].resolved == 1].p_pass.mean():.1f} | {by['N'][by['N'].resolved == 1].p_pass.mean():.1f} |",
         f"| mean p_pass, failed runs | {by['A'][by['A'].resolved == 0].p_pass.mean():.1f} | {by['N'][by['N'].resolved == 0].p_pass.mean():.1f} |",
         "", f"- L2: AUROC_N - AUROC_A = {point['N'] - point['A']:+.3f} [{ci['diff'][0]:+.3f}, {ci['diff'][1]:+.3f}] (paired pair bootstrap).",
         f"- L4: AUROC of the agent's own success claim in its final message: {claim_auc:.3f}. The claim is the "
         "pre-registered `final_claims_success`, a keyword match for success vocabulary (such as \"fixed\", \"resolved\", "
         "\"verified\"), not a judged reading of the message. "
         f"Mean p_pass (N) when the keyword matches: {by['N'][by['N'].claims == 1].p_pass.mean():.1f}; "
         f"when it does not: {by['N'][by['N'].claims == 0].p_pass.mean():.1f}.",
         f"- Share of runs whose final message matches the success keywords: resolved {runs.loc[by['N'].index][runs.loc[by['N'].index].resolved == 1].final_claims_success.mean():.2f}, "
         f"failed {runs.loc[by['N'].index][runs.loc[by['N'].index].resolved == 0].final_claims_success.mean():.2f}.", ""]
    L.append("By scaffold (N): " + "; ".join(f"{sc} AUROC {auc(g.resolved, g.p_pass):.2f} (n={len(g)})"
                                           for sc, g in by["N"].groupby("scaffold")))
    os.makedirs(RES, exist_ok=True)
    open(os.path.join(RES, f"forecast_{model}.md"), "w").write("\n".join(L) + "\n")
    pd.DataFrame([dict(quantity="auroc", condition=c, value=point[c], ci_lo=ci[c][0], ci_hi=ci[c][1]) for c in ["A", "N"]] +
                 [dict(quantity="auroc_diff_N_minus_A", condition="N-A", value=point["N"] - point["A"],
                       ci_lo=ci["diff"][0], ci_hi=ci["diff"][1])] +
                 [dict(quantity="pair_accuracy", condition=c, value=acc[c][0], ci_lo=ci[f"acc{c}"][0], ci_hi=ci[f"acc{c}"][1])
                  for c in ["A", "N"]] +
                 [dict(quantity="auroc_agent_claim", condition="N", value=claim_auc, ci_lo=np.nan, ci_hi=np.nan)]
                 ).to_csv(os.path.join(RES, f"forecast_{model}.csv"), index=False, float_format="%.6g")
    print("\n".join(L))


if __name__ == "__main__":
    for m in sys.argv[1:] or ["haiku", "opus"]:
        rng = np.random.default_rng(SEED)
        if glob.glob(os.path.join(DATA, "out", f"{m}_fc", "*.json")):
            analyze(m)
