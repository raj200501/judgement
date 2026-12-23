"""Post hoc (not pre-registered): intervals for the early-quality AUROCs of Exp 9 and 9e, and the within-pair concordance.

The README and REPORT quote AUROCs of a judge's 1-7 quality score for steps 1-10 against the run outcome. analyze.py
computes each one over all 228 runs of the 114 matched pairs (pooled across pairs) and reports a pair-bootstrap
interval only for the told-minus-as-of difference. This script adds, for each judge and view:

- the pooled AUROC, with a 95% interval from 2,000 bootstrap draws of the 114 pairs (the resampling of analyze.py);
- the within-pair concordance: the share of pairs whose passed run got the higher score, ties counted as half, with a
  95% interval from the same draws, and the share of tied pairs.

Views: T, told the true verdict (single call, Exp 9e; and batched, Exp 9); A, as-of, steps 1-10 only (batched, Exp 9;
as-of items state no verdict); N, the whole run without a verdict (batched, Exp 9). The pooled point estimates equal the
ones in auroc_<judge>.csv and auroc_single_<judge>.csv.

Reads frontier/{key.parquet, single_key.parquet, out/<judge>/*.json, out/<judge>_single/*.json} under $JUDGEMENT_DATA
(default ~/judgement-data) and writes experiments/frontier/results/auroc_intervals.{md,csv}.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as A  # noqa: E402
import analyze_single as S  # noqa: E402

VIEWS = [("T", "single call (Exp 9e)", "told the true verdict"), ("T", "batched (Exp 9)", "told the true verdict"),
         ("A", "batched (Exp 9)", "as-of, steps 1-10 only"), ("N", "batched (Exp 9)", "whole run, no verdict")]


def concordance(score_pass, score_fail):
    """Share of pairs whose passed run scored higher, ties counted as half; and the share of ties."""
    gt, tie = (score_pass > score_fail), (score_pass == score_fail)
    return float(np.mean(gt + 0.5 * tie)), float(np.mean(tie))


def intervals(judge, sk):
    lb, _ = S.load(judge)
    ls, _, _ = S.load_single(f"{judge}_single", sk)
    runs = lb[lb.condition == "A"].set_index("run_id")[["pair_id", "resolved"]]
    pairs = np.array(sorted(runs.pair_id.unique()))
    pass_id = runs[runs.resolved == 1].reset_index().set_index("pair_id").run_id.reindex(pairs).values
    fail_id = runs[runs.resolved == 0].reset_index().set_index("pair_id").run_id.reindex(pairs).values
    rows = []
    for cond, source, what in VIEWS:
        lab = ls if source.startswith("single") else lb
        q = lab[lab.condition == cond].set_index("run_id").quality.reindex(runs.index)
        point = A.auc(runs.resolved, q)
        qp, qf = q.reindex(pass_id).values, q.reindex(fail_id).values
        ok = ~(np.isnan(qp) | np.isnan(qf))
        conc, ties = concordance(qp[ok], qf[ok])
        rng = np.random.default_rng(A.SEED)
        b_auc, b_conc = [], []
        for _ in range(A.B):
            idx = rng.integers(0, len(pairs), len(pairs))
            ids = np.concatenate([pass_id[idx], fail_id[idx]])
            b_auc.append(A.auc(runs.resolved.loc[ids].values, q.loc[ids].values))
            m = ok[idx]
            b_conc.append(concordance(qp[idx][m], qf[idx][m])[0])
        rows.append(dict(judge=judge, view=cond, source=source, what=what, n_runs=int(q.notna().sum()),
                         n_pairs=int(ok.sum()), auroc=point, auroc_lo=np.nanquantile(b_auc, 0.025),
                         auroc_hi=np.nanquantile(b_auc, 0.975), concordance=conc,
                         conc_lo=np.nanquantile(b_conc, 0.025), conc_hi=np.nanquantile(b_conc, 0.975), tied_pairs=ties))
    return rows


def main():
    sk = pd.read_parquet(os.path.join(A.DATA, "single_key.parquet"))
    df = pd.DataFrame([r for judge in ("haiku", "opus") for r in intervals(judge, sk)])
    os.makedirs(S.RES, exist_ok=True)
    df.to_csv(os.path.join(S.RES, "auroc_intervals.csv"), index=False, float_format="%.6g")
    L = ["# Early-quality AUROCs with intervals, and within-pair concordance (post hoc)", "",
         "Quality score for steps 1-10 (1-7) against the run outcome, on the 114 matched pairs of Exp 9. AUROC: pooled "
         "over all 228 runs, as in analyze.py. Concordance: share of pairs whose passed run scored higher, ties counted "
         f"as half. Intervals: 95%, from {A.B:,} bootstrap draws of the pairs. Post hoc; not pre-registered.", "",
         "| judge | view | labels from | AUROC (pooled) [95% CI] | within-pair concordance [95% CI] | tied pairs |",
         "|---|---|---|---|---|---|"]
    for r in df.itertuples():
        L.append(f"| {r.judge} | {r.view}: {r.what} | {r.source} | {r.auroc:.3f} [{r.auroc_lo:.3f}, {r.auroc_hi:.3f}] | "
                 f"{r.concordance:.3f} [{r.conc_lo:.3f}, {r.conc_hi:.3f}] | {r.tied_pairs:.0%} |")
    open(os.path.join(S.RES, "auroc_intervals.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
