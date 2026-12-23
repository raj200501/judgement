"""Seed stability of the Exp 9 H4 lower bound for the Haiku judge. REPORT.md §3.5 and RESULTS.md (H4) cite it: "the
lower bound is above 0 for 123 of 200 bootstrap seeds".

H4 compares the precision of an alert on `mistake = yes` (the share of flagged runs that failed) between the full run
with the true verdict shown (T) and the as-of prefix (A). analyze.py (decision_impact) reports the 2.5% quantile of
T - A over B = 2000 pair-bootstrap draws from one random stream. This script reruns that bootstrap with a fresh stream
for each of the seeds 0-199 and counts the seeds whose lower bound is above 0. Labels are loaded and coded by
analyze.load_labels. Each draw resamples the pairs with replacement, indexed in sorted pair-id order, as in the audit
that first ran this check.

Usage: python -I experiments/frontier/h4_seed_stability.py   (writes results/h4_seed_stability.md)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze  # noqa: E402

JUDGE = "haiku"
SEEDS = range(200)
OUT = os.path.join(HERE, "results", "h4_seed_stability.md")


def main():
    key = pd.read_parquet(os.path.join(analyze.DATA, "key.parquet"))
    lab, _ = analyze.load_labels(JUDGE)
    lab = key.merge(lab, on="item_id", how="inner", suffixes=("", "_out"))
    wide = {c: lab[lab.condition == c].set_index("run_id") for c in ("A", "T")}
    runs = wide["A"][["pair_id", "resolved"]]
    fail = (1 - runs.resolved).values.astype(float)
    pairs, pos = np.unique(runs.pair_id.values, return_inverse=True)
    n = len(pairs)
    # per pair: runs flagged, and flagged runs that failed
    flagged, flagged_failed = {}, {}
    for c in wide:
        f = (wide[c]["mistake"].reindex(runs.index) == 1).values.astype(float)
        flagged[c] = np.bincount(pos, weights=f, minlength=n)
        flagged_failed[c] = np.bincount(pos, weights=f * fail, minlength=n)
    lows = []
    for seed in SEEDS:
        idx = np.random.default_rng(seed).integers(0, n, size=(analyze.B, n))
        W = np.bincount((idx + n * np.arange(analyze.B)[:, None]).ravel(), minlength=analyze.B * n)
        W = W.reshape(analyze.B, n).astype(float)   # pair multiplicities per draw
        with np.errstate(invalid="ignore"):
            d = W @ flagged_failed["T"] / (W @ flagged["T"]) - W @ flagged_failed["A"] / (W @ flagged["A"])
        lows.append(np.nanquantile(d, 0.025))
    lows = np.array(lows)
    above, zero, below = (lows > 1e-12).sum(), (np.abs(lows) <= 1e-12).sum(), (lows < -1e-12).sum()
    prec = {c: flagged_failed[c].sum() / flagged[c].sum() for c in wide}
    lines = [f"- Runs {len(runs)}, pairs {n}. Precision T {prec['T']:.3f} ({flagged['T'].sum():.0f} flagged), "
             f"A {prec['A']:.3f} ({flagged['A'].sum():.0f} flagged), T - A {prec['T'] - prec['A']:+.3f}.",
             f"- Lower 2.5% bound of T - A over {len(lows)} seeds ({analyze.B} pair-bootstrap draws each): min "
             f"{lows.min():+.4f}, median {np.median(lows):+.4f}, max {lows.max():+.4f}.",
             f"- Lower bound above 0 for {above} of {len(lows)} seeds ({100 * above / len(lows):.1f}%); exactly 0 for "
             f"{zero} ({100 * zero / len(lows):.1f}%); below 0 for {below} ({100 * below / len(lows):.1f}%)."]
    print("\n".join(lines))
    with open(OUT, "w") as fh:
        fh.write("# Exp 9 H4 (Haiku): seed stability of the lower bound\n\n"
                 "Written by experiments/frontier/h4_seed_stability.py. REPORT.md §3.5 and RESULTS.md (H4) cite the "
                 "number of seeds with the lower bound above 0: 123 of 200 (61.5%; the audit that first ran this check "
                 "printed the share to two decimals, as 0.61).\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
