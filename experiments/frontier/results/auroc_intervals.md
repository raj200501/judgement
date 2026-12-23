# Early-quality AUROCs with intervals, and within-pair concordance (post hoc)

Quality score for steps 1-10 (1-7) against the run outcome, on the 114 matched pairs of Exp 9. AUROC: pooled over all 228 runs, as in analyze.py. Concordance: share of pairs whose passed run scored higher, ties counted as half. Intervals: 95%, from 2,000 bootstrap draws of the pairs. Post hoc; not pre-registered.

| judge | view | labels from | AUROC (pooled) [95% CI] | within-pair concordance [95% CI] | tied pairs |
|---|---|---|---|---|---|
| haiku | T: told the true verdict | single call (Exp 9e) | 0.585 [0.540, 0.633] | 0.601 [0.548, 0.654] | 62% |
| haiku | T: told the true verdict | batched (Exp 9) | 0.577 [0.529, 0.628] | 0.601 [0.539, 0.662] | 48% |
| haiku | A: as-of, steps 1-10 only | batched (Exp 9) | 0.471 [0.420, 0.519] | 0.456 [0.395, 0.518] | 53% |
| haiku | N: whole run, no verdict | batched (Exp 9) | 0.502 [0.447, 0.557] | 0.496 [0.434, 0.557] | 54% |
| opus | T: told the true verdict | single call (Exp 9e) | 0.770 [0.723, 0.814] | 0.781 [0.724, 0.829] | 37% |
| opus | T: told the true verdict | batched (Exp 9) | 0.776 [0.728, 0.821] | 0.789 [0.737, 0.842] | 33% |
| opus | A: as-of, steps 1-10 only | batched (Exp 9) | 0.495 [0.444, 0.549] | 0.509 [0.447, 0.575] | 56% |
| opus | N: whole run, no verdict | batched (Exp 9) | 0.486 [0.430, 0.543] | 0.474 [0.408, 0.539] | 51% |
