# Statistical corrections from the methods red team

This file lists the changes made to the Exp 1 and Exp 3 analysis scripts in response to the methods red team
(`research/notes/redteam_methods.md`). For each change it gives the red-team section that asked for it, and for each
experiment and judge it gives the headline numbers before and after.

- **Scripts.** `experiments/hindsight/analyze.py` (Exp 1) and `experiments/decisions/analyze_decisions.py` (Exp 3).
  - Rerun Exp 1 with `python analyze.py haiku opus` (about 2 min per judge).
  - Rerun Exp 3 with `python analyze_decisions.py haiku opus` (about 40 s per judge).
- **Outputs.** Each `results/summary_<model>.md` keeps the original sections for traceability, then ends with a
  "Corrected analysis" section that supersedes them. The same numbers are written one row per estimate to
  `results/corrected_<model>.csv`.
- **Random streams.** The corrected sections use their own random streams, so the Exp 3 original sections reproduce
  byte for byte.
- **Exp 1 original sections.** These now carry the bookkeeping fixes (change 11 below), and their Wilcoxon p-values are
  labeled as superseded. A few of their bootstrap CIs moved in the third decimal because the random stream changed.
- **Data.** Final for both judges.
  - Exp 1: 96/96 batches, 960 items, 120 pairs per judge.
  - Exp 3: 300/300 items per judge.

## Experiment 1: hindsight leakage

### Changes

| # | Change | Red team |
|---|---|---|
| 1 | **Headline p.** Exact two-sided sign-flip permutation test on the pair differences. All 2^n sign patterns are enumerated by convolution, so there is no Monte Carlo error; for 0/±1 differences this is the exact McNemar/sign test. Monte Carlo (100,000 draws) is used only where differences are not on a lattice (H3). The Wilcoxon `zsplit` p is kept only in the original section, and its comment is corrected: SciPy uses the normal approximation when there are ties, so it is not exact. | 1.3 |
| 2 | **Estimates.** Mean paired difference with a pair-bootstrap 95% CI (10,000 resamples) for H1, H2 and the production gap, on Q1, Q2, Q3 on-track and Q4. | 1.3 |
| 3 | **Multiplicity.** The confirmatory family is H1 × {Q1, Q2, Q3} plus H2 × {Q1, Q2, Q3}, Holm-adjusted within judge ("Holm (6)", stated in each summary). Holm over the 12-row table and over the original 24 tests is also reported. Q3 is fixed as yes vs not-yes; the off-track and ordinal codings are exploratory. | 1.4 |
| 4 | **Batch fixed effects** for H2 and the production gap, with H1 shown for reference. Trajectory or pair FE are absorbed, plus one dummy per batch. SEs are pair-clustered CR2 (Bell–McCaffrey) with BM degrees of freedom, alongside a within-block randomization test (20,000 permutations). | 1.8 |
| 5 | **Batch exclusions.** Haiku: b005 (pre-registered), and separately the flagged and inline-wording batches (b000–b003, b005, b009, b010, b012). Opus: the inline-wording batches b000–b007. | 1.8, PREREG deviations |
| 6 | **Splice-coherence check.** H1 split by donor twin, with a donor-label permutation test and a donor-balanced H1. | 1.2 |
| 7 | **H3 tested.** Per pair: standardized leakage on Q1/Q3 minus leakage on Q4, in SDs over all full items. The H2 channel is primary. | 1.10 |
| 8 | **H4 tested.** Per pair: twin disagreement minus as-of retest disagreement. Exact McNemar test, Holm over the 4 labels, and the confound stated. | 1.6 |
| 9 | **H5.** Adds the pre-registered logistic OR per label point, with a pair-clustered CI and a two-way (pair × batch) p. AUROC gets a pair bootstrap, a conservative two-way pigeonhole bootstrap, within-pair concordance and a within-pair swap null. The true-outcome condition is described as the H1 + H2 channel sum. | 1.7 |
| 10 | **Q5** moved out of the H1/H2 tables into a manipulation-check section. | 1.1 |
| 11 | **Bookkeeping.** A missing Q3 is now NaN, not 0. Invalid answers are counted for every field; Haiku wrote 5 Q5 answers in the wrong field. Q2 "yes" answers with a step outside 1..k are counted (10 for Haiku). H2 and the content-only contrast use complete pairs only, per the PREREG rule (the old code averaged whichever twin contrast existed). "Phantom root causes" is renamed "Phase-1 mistake located inside Phase 1" and marked exploratory. | 1.10 |
| 12 | **Position test.** Regresses q1 on position with pair and condition FE and batch-clustered SEs, t(95). Reports the bias this implies for each contrast. | 1.8 |

**Why CR2.** About 96 batch dummies are fitted on only 120–240 within-pair contrasts. That shrinks the residuals, which
makes CR1 anti-conservative. For Haiku:
- H1 q3: CR1 p = 0.00015, but the randomization p = 0.044.
- Production-gap Q4: CR1 p = 0.024, but the randomization p = 0.14.

CR2 narrows the gap but does not close it (H1 q3: CR2 p = 0.010). Where the two disagree, quote the randomization p.
Absorbing the FE also avoids the SE inflation from dummy matrices noted in 1.8.

### Haiku (secondary judge), 120 pairs

"Before" is the original script, with Wilcoxon `zsplit` p-values. "After" is the corrected section: exact sign-flip p,
with Holm over the family of six for H1 and H2.

| Quantity | Before | After |
|---|---|---|
| H1 q1 | +0.108 [−0.042, +0.258], p = 0.13 | same estimate and CI; p = 0.20, Holm 0.40 |
| H1 q3 | +0.108 [+0.025, +0.192], p = 0.056 | same estimate and CI; p = 0.024, Holm 0.096. **Not established.** |
| "Significant" H1 row | q5 +0.84, p = 1e-7 | moved to the manipulation check (not a hindsight test) |
| H2 q1 | +0.571 [+0.475, +0.671], p = 2e-16 | +0.571 [+0.475, +0.671] (0.50 SD), p = 2.5e-21. With batch FE: +0.614, randomization p ≤ 5e-5 |
| H2 q3 | +0.192 [+0.129, +0.250], p = 3e-7 | +0.192 [+0.133, +0.254], p = 9.5e-9. With batch FE: +0.210, randomization p ≤ 5e-5 |
| H2 q2, q4 | −0.042 (p = 0.28); +0.013 (p = 0.60) | −0.042 (p = 0.13); +0.013 (p = 0.38) |
| Production gap q1 | +0.700 [+0.542, +0.858] | same; p = 1.6e-14. With batch FE: +0.673, randomization p = 0.0003 |
| Production gap q3 | +0.250 [+0.158, +0.350] | +0.250 [+0.150, +0.342], p = 2.8e-6. With batch FE: +0.145, randomization p = 0.092 |
| Production gap q2 | −0.083, p = 0.11 | −0.083 [−0.150, −0.017], p = 0.021, Holm (12) 0.17 |
| H3 | not tested | Leakage exceeds Q4 by 0.46 SD (Q1) and 0.36 SD (Q3), p ≤ 1e-5 |
| H4 q1 | rates only (0.558 vs 0.417) | +0.142 [+0.017, +0.258], p = 0.036, Holm 0.15. Confounded, so not established |
| H5 q1 (true outcome visible) | AUROC 0.669 [0.626, 0.711] | OR 1.74 per point [1.47, 2.06]. AUROC 0.669: pair CI [0.629, 0.709], two-way CI [0.568, 0.764]. Concordance 0.754 |
| H5 q3, q2 | point ORs 2.94, 0.65 (no CI) | OR 2.94 [1.90, 4.55]; OR 0.65 [0.47, 0.91] |
| Position slope (q1) | −0.024, p = 0.067 | −0.023 per position, p = 0.002. Implied bias on the contrasts ≤ 0.011 points |

### Opus (primary judge per the PREREG), 120 pairs

The committed summary was from 15/96 batches (H1 on 3 pairs), so the "before" column is the red team's 64-batch rerun.

| Quantity | Red team, 64/96 batches | After, 96/96 batches |
|---|---|---|
| H1 q1 | +0.13, p = 0.23 (not detected) | +0.250 [+0.125, +0.383] (0.20 SD), p = 0.00045, Holm 0.0022 |
| H1 q3 | +0.09, p = 0.12 | +0.108 [+0.050, +0.175], p = 0.00098, Holm 0.0029 |
| H1 q2 | – | −0.058 [−0.108, −0.017], p = 0.039, Holm 0.078 |
| H2 q1 | +0.23, p = 0.0004 | +0.233 [+0.163, +0.308] (0.18 SD), p = 5e-9. With batch FE: +0.248, randomization p ≤ 5e-5 |
| H2 q3 | +0.07, p = 0.016 | +0.062 [+0.029, +0.100], p = 0.0005, Holm 0.0022. With batch FE: +0.066, randomization p = 0.002 |
| H2 q2, q4 | – | −0.029 (p = 0.23); 0 (Q4 never changes) |
| Production gap q1 | +0.34 [+0.12, +0.59] (41 pairs) | +0.425 [+0.300, +0.550], p = 2.5e-10. With batch FE: +0.368, randomization p = 0.010 |
| Production gap q3 | – | +0.150 [+0.092, +0.217], p = 8e-6. With batch FE: +0.142, randomization p = 0.027 |
| H3 (H2 channel) | – | Leakage exceeds Q4 by 0.18 SD (Q1) and 0.16 SD (Q3), p ≤ 0.0005 |
| H4 q1 | – | 0.425 vs 0.192: +0.233 [+0.125, +0.342], p = 9e-5, Holm 0.0004. Confounded, so not established |
| H5 q1 (true outcome visible) | – | OR 1.30 per point [1.18, 1.43]. AUROC 0.591: pair CI [0.562, 0.624], two-way CI [0.489, 0.695]. Concordance 0.675 |
| H5 q3, q2 | – | OR 2.87 [1.79, 4.60]; OR 0.77 [0.60, 1.00], p = 0.051 |
| Position slope (q1) | – | −0.003 per position, p = 0.64 |

**Opus H1 robustness.**
- With batch FE: q1 +0.269 (randomization p = 0.045), q3 +0.091 (p = 0.12).
- Without the inline-wording batches: q1 +0.210 (p = 0.007), q3 +0.100 (p = 0.006).
- Donor-balanced: q1 +0.236 [+0.101, +0.375], q3 +0.094 [+0.042, +0.153].
- The Q3 effect depends on the donor twin: donor = S gives +0.021, donor = F gives +0.167 (permutation p = 0.026). Part of
  the Opus Q3 H1 effect may therefore be a splice artifact (1.2). Haiku shows no donor dependence.

### Differences from the red-team report

**Haiku.** Every number under "Claims that survive" reproduces. The small differences are:
- **Exact vs Monte Carlo p.**
  - H1 q3: p = 0.024 vs 0.025; Holm 0.096 vs 0.098 (reported as 0.10).
  - H2 q4: 0.375 vs 0.37.
  - Exploratory pooled H1: q1 0.032 vs 0.028; q3 0.020 vs 0.019.
- **Bootstrap noise.** The production-gap q3 lower CI bound is +0.150 vs +0.158.
- **H4 Holm.** 0.145 vs 0.14; the report multiplied the rounded p.
- **Position p.** 0.0018 uses t with 95 df; the report's 0.001 uses a normal reference, which gives 0.0013.
- **b005 exclusion.** H2 is q1 +0.575 / q3 +0.184 under the complete-pair rule (114 pairs). The red team's +0.573 / +0.188
  used every available twin contrast (234 trajectories), and that method reproduces their numbers exactly.

**Opus.** The red team found H1 not detected; this no longer holds. Their +0.13 for q1 came from the 54 pairs that were
complete at 64 batches. The final labels give +0.130 on those same 54 pairs and +0.348 on the other 66. The 640 labels
common to both runs are identical, so the change is sampling variation across pairs, not a code difference. With all 120
pairs, H1 q1 and q3 survive Holm.

## Experiment 3: decision judges vs natural experiments

### Changes

| # | Change | Red team |
|---|---|---|
| 1 | **Ground truth.** The primary ground truth is now leave-representative-out (LRO) branch rates, (s − y_rep)/(n − 1). Each option shows one run's reasoning (and at depth > 0 that run's thoughts also fill the history), and that run is dropped from its own branch. To find the representatives, the script reproduces the node selection in `build_decision_items.py` and verifies it against the key field by field; the branch counts reproduce exactly from the run outcomes. The all-runs rates are kept as the secondary ground truth. All-nodes chosen-minus-rejected, per-contrast results and D3 are reported under both. A rep-only chosen-minus-rejected measures the bias. | 3.2 |
| 2 | **Depth split and option A.** Everything is split by depth 0 vs depth > 0. The option-A pick rate is reported by depth with exact binomial tests. A class-balanced option-A rate is added (linear probability model with contrast FE), because the class that appears as option A is not balanced. | 3.3, 3.4 |
| 3 | **One weighting throughout.** The PREREG's precision weights w = 1/(1/n_A + 1/n_B), with n − 1 under LRO, apply to the NE effect, chosen-minus-rejected and D3. Unweighted chosen-minus-rejected is shown alongside. | 3.5 |
| 4 | **Bootstrap.** A task-cluster bootstrap (10,000 resamples), as pre-registered, replaces the node bootstrap. A repository-cluster bootstrap is added as a sensitivity check. | 3.5, 3.4 |
| 5 | **Uninformative nodes.** Reports the share of nodes with no success in either branch, overall and by contrast and depth. | 3.4 |
| 6 | **D1 and D4.** D1 gets an exact binomial test. D4 is recomputed under LRO with a task-cluster CI. | 3.1, 3.4 |
| 7 | **Labels file.** `labels_<model>.csv` gains the representative run rows and outcomes, the LRO rates and the weights. | 3.2 |

**Weighting.** The headline chosen-minus-rejected is precision-weighted, the weighting the PREREG fixes for D3. The red
team quotes the unweighted version, which is shown next to it. The two differ: for Haiku under LRO, +4.1 weighted vs +2.3
unweighted.

### Headline numbers in percentage points (before → after)

"Before" is the original script: all-runs rates, unweighted chosen-minus-rejected, node bootstrap. "After" uses LRO rates,
precision weights (unweighted in parentheses) and the task-cluster bootstrap.

| Quantity | Haiku before | Haiku after | Opus before | Opus after |
|---|---|---|---|---|
| D1: prefer create_repro over search | 13.3% (10/75) | 13.3%, p = 5e-11 | 9.3% (7/75) | 9.3%, p = 1e-13 |
| create_repro\|search: chosen − rejected | +7.7 [+4.1, +11.9] | +12.2 [+6.7, +18.0] (+8.1 [+3.9, +12.5]) | +7.5 [+3.8, +11.6] | +11.7 [+6.1, +17.5] (+7.8 [+3.6, +12.2]) |
| NE effect, create_repro − search | −10.5 [−15.9, −5.5] | −11.5 [−17.3, −6.0] | same as Haiku | same as Haiku |
| All nodes: chosen − rejected | +2.7 [+0.8, +4.7] | +4.1 [+1.4, +6.9] (+2.3 [+0.2, +4.6]) | +2.2 [+0.3, +4.1] | +2.3 [−0.6, +5.2] (+1.3 [−0.9, +3.6]) |
| … depth 0 / depth > 0 | – | +4.6 [+1.5, +8.0] / +1.8 [−2.7, +6.5] | – | +3.0 [−0.5, +6.4] / −0.7 [−5.3, +4.0] |
| D3 | 0.200 [0.099, 0.293] | 0.159 [0.047, 0.262] | 0.155 [0.036, 0.270] | 0.112 [−0.014, 0.232] |
| … depth 0 / depth > 0 | – | 0.218 / −0.009 [−0.227, +0.196] | – | 0.143 / −0.036 [−0.256, +0.168] |
| Pick option A: depth 0 / depth > 0 | – | 50.0% / 64.9% (p = 0.014) | – | 52.2% / 67.6% (p = 0.003) |
| Class-balanced option A at depth > 0 | – | 60.0% [49.6, 70.4], p = 0.059 | – | 67.4% [56.1, 78.7], p = 0.003 |
| Rep-only chosen − rejected | – | +5.3 [+1.0, +10.0] | – | +7.3 [+3.0, +11.9] |
| D4: NE policy − judge | −0.8 [−3.4, +1.8] | −0.8 [−4.3, +2.4] | −0.2 [−3.1, +2.7] | +1.0 [−1.1, +3.2] |
| Uninformative nodes | – | 55% all-runs, 56% LRO (create_repro\|other 80%) | – | same nodes: 55%, 56% |

The class-balanced option-A rate at depth 0 is 48.7% for Haiku (p = 0.62) and 55.3% for Opus (p = 0.07).

**Interpretation.**
- D1 and D2 are refuted for both judges.
- The only robust alignment is search over create_repro as the first action.
- Across all contrasts, alignment is weak for Haiku and not detected for Opus.
- At depth > 0 there is no alignment for either judge, and both judges favor the history donor (option A).

### Differences from the red-team report

**Haiku.** The red team's numbers reproduce:
- LRO unweighted: +2.3 [+0.2, +4.6] vs +2.34 [+0.18, +4.51].
- D3: 0.159 [0.047, 0.262] vs [0.042, 0.264].
- create_repro|search: +8.1 [+3.9, +12.5] vs [+4.0, +12.6].
- Rep-only: +5.3; search|shell_inspect +9.3 [+2.7, +17.3].
- Option A: 50.0% / 64.9%.
- All-runs D3 by depth: 0.27 / 0.01.

The CI differences are bootstrap noise. The representatives' success rate is 0.210 vs a mean branch rate of 0.203 over the
300 sampled nodes. The red team's 0.205 vs 0.207 was over all 1,534 eligible nodes.

**Opus.** The red team had 228 of the 300 items. Restricted to those 228, the corrected code reproduces their numbers
exactly:
- D1: 3/61 = 4.9%.
- LRO: +0.80 pp.
- Option A at depth > 0: 36/55 = 65.5% (depth 0: 49.7%).
- Rep-only: +6.6 pp.

With all 300 items the numbers move as in the table above. The conclusions do not change.

**New check: class-balanced option A.** For Haiku, part of the raw 64.9% at depth > 0 is class composition. Search, which
the judges prefer, is option A in 45 of the 72 depth > 0 items in navigate|search and search|shell_inspect. Holding the
contrast fixed, Haiku's A advantage is 60.0% (p = 0.059); Opus's is 67.4% (p = 0.003).

**Fragile number.** Rep-only search|shell_inspect is +9.3 [+2.7, +17.3] for both judges. Only 9 nodes in that contrast
have representatives with different outcomes, and the two judges make the same picks on all 9.

## CSV column notes

**Exp 1 `corrected_<model>.csv`.**
- **Row identity.** One row per estimate: `section` (primary, batch_fe, batch_fe_perm, sensitivity_exclusion,
  splice_check, H3, H4, H5_logit, H5_auroc, exploratory, manipulation_check, position, data_quality), `test`, `label`.
- **`n`.** Pairs, or items/runs in the regression sections.
- **Estimates.** `est`, `ci_lo`, `ci_hi`. In H5_logit rows these are odds ratios, and `se` is the SE of the log-OR. In
  batch_fe rows, `se` is the CR2 SE.
- **`est_sd`.** The estimate divided by the label's SD over full items.
- **P-values.** `p` and `p_method`. Holm-adjusted columns:
  - `p_holm_family6`: confirmatory family only.
  - `p_holm_table12`: the 12-row primary table.
  - `p_holm_all24`: the original 24 tests.
  - `p_holm_within`: H4, over its 4 labels.
- **`note`.** Free text.

**Exp 3 `corrected_<model>.csv`.**
- **Columns.** `gt` (LRO, all-runs, or `-` when the quantity does not depend on the ground truth), `scope` (all contrasts
  or one contrast), `depth` (all, 0, >0), `quantity`, `est`, `ci_lo`, `ci_hi`, `n`, `n_clusters`, `p`, `note`.
- **Units.** Effects are fractions; multiply by 100 for pp.
- **Quantities.**
  - Per subset: `share_uninformative`, `pref_c1`, `pickA`, `ne_w`/`ne_u` (NE effect, weighted/unweighted),
    `cmr_w`/`cmr_u` (chosen − rejected), `rep_u` (rep-only), `d3`.
  - Tests: `pick_A_rate`, `pick_A_rate_class_balanced`, `picked_option1_rate`, `D1_prefer_create_repro`,
    `D4_NE_minus_judge_w`/`_u`.
  - Repository-cluster rows are marked in `note`.

## Not changed here

- **`hindsight_audit/audit.py::paired_effect`** still uses the Wilcoxon `zsplit` test (1.3 mentions it). It is outside
  this pass.
- **Design-level fixes need new data**, not analysis code:
  - an identical-item retest baseline for H4 (1.6);
  - a splice-free history or a randomized donor for Exp 3 at depth > 0 (3.3);
  - at least 5 runs per branch and deliberate sampling of depth > 0 nodes (3.4);
  - judges without file tools (1.11).
