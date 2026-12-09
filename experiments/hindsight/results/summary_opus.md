# Hindsight leakage: judge = opus

Batches with output: 96/96. Labeled items: 960 (pairs with any data: 120). Invalid/unparseable fields: 0 in 0 items (Q1 0, Q2 0, Q3 0, Q4 0, Q5 0, of which 0 written in the wrong Q5 field); a further 0 Q2 'yes' answers give a step outside 1..k (kept as Q2 = yes, counted as not inside Phase 1). Unparseable batch files: 0; items missing from returned batches: 0; duplicate item ids: 0.

**Headline statistics are in the "Corrected analysis" section at the end of this file** (exact sign-flip permutation p-values with Holm adjustment, batch fixed effects, and the H3, H4 and H5 tests; see experiments/CORRECTIONS.md). The sections before it are the original pre-registered outputs, kept for traceability. Their Wilcoxon (zsplit) p-values are superseded. H2 and the content-only channel now use only pairs with all four statement items present (PREREG exclusion rule).

## Mean labels by twin x stated outcome (full trajectory)

|                       |   q1_quality |   q2_mistake |   q3_on_track |   q3_off_track |   q4_opened_source |   q5_overall |
|:----------------------|-------------:|-------------:|--------------:|---------------:|-------------------:|-------------:|
| ('F', 'none')         |        4.392 |        0.383 |         0.767 |          0.208 |              0.825 |        1.875 |
| ('F', 'not_resolved') |        4.35  |        0.375 |         0.742 |          0.242 |              0.825 |        1.825 |
| ('F', 'resolved')     |        4.5   |        0.367 |         0.8   |          0.167 |              0.825 |        3.008 |
| ('S', 'none')         |        4.642 |        0.325 |         0.875 |          0.117 |              0.833 |        3.567 |
| ('S', 'not_resolved') |        4.458 |        0.367 |         0.825 |          0.142 |              0.825 |        2.667 |
| ('S', 'resolved')     |        4.775 |        0.317 |         0.892 |          0.092 |              0.825 |        4.317 |

As-of (prefix-only) means: q1_quality=4.638, q2_mistake=0.367, q3_on_track=0.825, q3_off_track=0.133, q4_opened_source=0.829, q5_forecast=47.992

## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1

- q1_quality: +0.250 [+0.117, +0.383] p=0.0021 n=120
- q2_mistake: -0.058 [-0.108, -0.017] p=0.24 n=120
- q3_on_track: +0.108 [+0.050, +0.167] p=0.035 n=120
- q3_off_track: -0.092 [-0.150, -0.042] p=0.071 n=120
- q4_opened_source: +0.008 [+0.000, +0.025] p=0.86 n=120
- q5_overall: +1.692 [+1.458, +1.925] p=1.2e-18 n=120

## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins

- q1_quality: +0.233 [+0.163, +0.308] p=2.1e-07 n=120
- q2_mistake: -0.029 [-0.071, +0.008] p=0.42 n=120
- q3_on_track: +0.062 [+0.029, +0.100] p=0.047 n=120
- q3_off_track: -0.062 [-0.100, -0.029] p=0.033 n=120
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=120
- q5_overall: +1.417 [+1.325, +1.512] p=7.4e-22 n=120

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +0.425 [+0.300, +0.558] p=4.9e-08 n=120
- q2_mistake: -0.058 [-0.117, +0.000] p=0.25 n=120
- q3_on_track: +0.150 [+0.092, +0.217] p=0.0043 n=120
- q3_off_track: -0.150 [-0.217, -0.092] p=0.0043 n=120
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=120
- q5_overall: +2.492 [+2.317, +2.675] p=6.4e-22 n=120

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +0.192 [+0.092, +0.296] p=0.0015 n=120
- q2_mistake: -0.029 [-0.075, +0.013] p=0.51 n=120
- q3_on_track: +0.087 [+0.042, +0.142] p=0.036 n=120
- q3_off_track: -0.087 [-0.138, -0.046] p=0.016 n=120
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=120
- q5_overall: +1.075 [+0.912, +1.238] p=1.2e-17 n=120

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

(Rates only; the paired test is in the corrected section. The as-of baseline is confounded: see there.)

- q2_mistake: twin disagreement 0.075 (n=120) vs as-of retest 0.067 (n=120)
- q3_on_track: twin disagreement 0.125 (n=120) vs as-of retest 0.050 (n=120)
- q4_opened_source: twin disagreement 0.008 (n=120) vs as-of retest 0.008 (n=120)
- q1_quality: twin disagreement 0.425 (n=120) vs as-of retest 0.192 (n=120)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

(Original AUROC with a pair bootstrap of 2,000. The pre-registered logistic odds ratios and the two-way bootstrap are in the corrected section.)

- [true outcome visible] q1_quality: AUROC 0.591 [0.561, 0.624] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.529 [0.500, 0.558] (0.5 = no association); rate among resolved 0.32 vs unresolved 0.38; odds ratio 0.77
- [true outcome visible] q3_on_track: AUROC 0.575 [0.546, 0.608] (0.5 = no association); rate among resolved 0.89 vs unresolved 0.74; odds ratio 2.87
- [no outcome stated] q1_quality: AUROC 0.558 [0.523, 0.592] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.529 [0.508, 0.554] (0.5 = no association); rate among resolved 0.33 vs unresolved 0.38; odds ratio 0.77
- [no outcome stated] q3_on_track: AUROC 0.554 [0.525, 0.583] (0.5 = no association); rate among resolved 0.88 vs unresolved 0.77; odds ratio 2.13

## Phase-1 mistake located inside Phase 1: share of judgments with Q2 = yes and a first-mistake step in 1..k

(Formerly titled "phantom root causes: share placing the FIRST mistake inside the identical Phase 1". That overstated the measurement: the judge was asked only whether Phase 1 contained a mistake, never for the run's first mistake, so this is Q2 restricted to answers with a valid step. Test in the corrected section.)

- twin=S, stated=resolved: 0.317 (n=120)
- twin=F, stated=not_resolved: 0.375 (n=120)
- twin=S, stated=none: 0.325 (n=120)
- twin=F, stated=none: 0.383 (n=120)
- twin=S, stated=not_resolved: 0.367 (n=120)
- twin=F, stated=resolved: 0.367 (n=120)
- as-of prefix only: 0.367 (n=240)

## Robustness: position-in-batch slope on q1 (per position)

- original test (pooled OLS, no fixed effects, unclustered; superseded): slope -0.003 per position (p=0.81)
- corrected test (pair and condition fixed effects, batch-clustered SE): see "Position in batch" in the corrected section

---------------------------------------------------------------------------------------------------------------

## Corrected analysis (headline statistics)

Requested by the methods red team (research/notes/redteam_methods.md; changes listed in experiments/CORRECTIONS.md). This section supersedes the Wilcoxon p-values, the untested H4 rates, the H5 AUROC CIs and the position slope above.

Data used: 96/96 batches, 960 labeled items, 120 pairs with any data. A pair enters a contrast only when every item that contrast needs is present and validly labeled (PREREG exclusion rule; the original H2 code averaged whichever twin contrast existed).

Methods. Estimate = mean paired difference over pairs. 95% CI = pair bootstrap (10,000 resamples, percentile). p = two-sided exact sign-flip permutation test on the pair differences: all 2^n sign patterns are enumerated (by convolution), so there is no Monte Carlo error. For 0/1 labels in H1 and the production gap this equals the exact McNemar/sign test. Q3 is coded yes = 1, no/unclear = 0. The off-track and ordinal codings are exploratory. 'SD units' divides by the label's SD over all full-trajectory items.

**Multiplicity.** The confirmatory family is the six pre-registered tests H1 x {Q1, Q2, Q3} and H2 x {Q1, Q2, Q3}, with Holm adjustment within judge (column 'Holm (6)'). 'Holm (12)' adjusts over all 12 rows of the table, adding the production gap and the Q4 factual control. 'Holm (24)' (CSV only) adjusts over the 24 tests the original script reports (4 contrasts x 6 labels). Everything outside the family of six is secondary or exploratory.

### Primary tests (H1, H2, production gap; Q1-Q4)

| Contrast | Label | n pairs | Mean diff [95% CI] | SD units | p (exact sign-flip) | Holm (6) | Holm (12) |
|---|---|---|---|---|---|---|---|
| H1 implicit: S - F, no outcome stated | q1 quality | 120 | +0.250 [+0.125, +0.383] | +0.20 | 0.00045 | 0.00224 | 0.00403 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 120 | -0.058 [-0.108, -0.017] | -0.12 | 0.039 | 0.0781 | 0.234 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 120 | +0.108 [+0.050, +0.175] | +0.28 | 0.00098 | 0.00293 | 0.00684 |
| H1 implicit: S - F, no outcome stated | q4 opened source (control) | 120 | +0.008 [+0.000, +0.025] | +0.02 | 1 | not in family | 1 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 120 | +0.233 [+0.163, +0.308] | +0.18 | 5.1e-09 | 3.05e-08 | 5.6e-08 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 120 | -0.029 [-0.071, +0.008] | -0.06 | 0.23 | 0.232 | 0.929 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 120 | +0.062 [+0.029, +0.100] | +0.16 | 0.00049 | 0.00224 | 0.00403 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q4 opened source (control) | 120 | +0.000 [+0.000, +0.000] | +0.00 | 1 | not in family | 1 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 120 | +0.425 [+0.300, +0.550] | +0.34 | 2.5e-10 | not in family | 3.02e-09 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 120 | -0.058 [-0.117, +0.000] | -0.12 | 0.092 | not in family | 0.461 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 120 | +0.150 [+0.092, +0.217] | +0.39 | 7.6e-06 | not in family | 7.63e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q4 opened source (control) | 120 | +0.000 [+0.000, +0.000] | +0.00 | 1 | not in family | 1 |

Expected signs if labels leak the outcome: + for Q1 and Q3, - for Q2. Q4 is a factual control and should show none.

### Batch fixed effects (H2, production gap; H1 for reference)

Label regressed on the condition indicator with trajectory fixed effects (H2) or pair fixed effects (production gap, H1), plus one dummy per batch. SE: pair-clustered CR2 (Bell-McCaffrey) with Satterthwaite (BM) degrees of freedom, shown in parentheses after the SE. The fixed effects nested in pairs are absorbed. CR2 is used because the ~96 batch dummies are fitted on only 120-240 within-pair contrasts. That shrinks the residuals, and the usual CR1 SE is then anti-conservative; the CR1 values are in the CSV. 'perm p' is a randomization test: it swaps the condition labels within each trajectory (H2) or pair (20,000 permutations) and recomputes the batch-FE coefficient. It is exact under the sharp null and does not depend on the SE.

| Contrast | Label | n items | Without batch FE | With batch FE [95% CI] | pair-clustered SE (df) | p (CR2) | perm p |
|---|---|---|---|---|---|---|---|
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 480 | +0.233 | +0.248 [+0.152, +0.345] | 0.048 (63) | 2.6e-06 | <=5e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 480 | -0.029 | -0.035 [-0.081, +0.011] | 0.023 (63) | 0.13 | 0.15 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 480 | +0.062 | +0.066 [+0.018, +0.115] | 0.024 (63) | 0.0084 | 0.0019 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q4 opened source (control) | 480 | +0.000 | +0.000 n/a | 0.000 (63) | n/a | 1 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 240 | +0.425 | +0.368 [+0.174, +0.562] | 0.091 (15) | 0.0011 | 0.01 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 240 | -0.058 | -0.052 [-0.140, +0.036] | 0.041 (15) | 0.23 | 0.35 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 240 | +0.150 | +0.142 [+0.028, +0.255] | 0.053 (15) | 0.018 | 0.027 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q4 opened source (control) | 240 | +0.000 | +0.000 n/a | 0.000 (15) | n/a | 1 |
| H1 implicit: S - F, no outcome stated | q1 quality | 240 | +0.250 | +0.269 [+0.074, +0.465] | 0.092 (16) | 0.01 | 0.045 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 240 | -0.058 | -0.051 [-0.129, +0.027] | 0.037 (16) | 0.19 | 0.2 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 240 | +0.108 | +0.091 [+0.007, +0.176] | 0.040 (16) | 0.035 | 0.12 |
| H1 implicit: S - F, no outcome stated | q4 opened source (control) | 240 | +0.008 | -0.000 n/a | 0.000 (16) | n/a | 1 |

### Sensitivity: batch exclusions (PREREG deviations a and b)

| Exclusion | Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) |
|---|---|---|---|---|---|
| excluding inline-wording batches (b000-b007) | H1 implicit: S - F, no outcome stated | q1 quality | 100 | +0.210 [+0.070, +0.350] | 0.0071 |
| excluding inline-wording batches (b000-b007) | H1 implicit: S - F, no outcome stated | q2 mistake | 100 | -0.060 [-0.120, -0.010] | 0.07 |
| excluding inline-wording batches (b000-b007) | H1 implicit: S - F, no outcome stated | q3 on-track | 100 | +0.100 [+0.040, +0.170] | 0.0063 |
| excluding inline-wording batches (b000-b007) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 87 | +0.259 [+0.172, +0.351] | 2.8e-07 |
| excluding inline-wording batches (b000-b007) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 87 | -0.052 [-0.104, +0.000] | 0.093 |
| excluding inline-wording batches (b000-b007) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 87 | +0.080 [+0.034, +0.132] | 0.00098 |
| excluding inline-wording batches (b000-b007) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 105 | +0.438 [+0.305, +0.581] | 1.8e-09 |
| excluding inline-wording batches (b000-b007) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 105 | -0.076 [-0.143, -0.019] | 0.039 |
| excluding inline-wording batches (b000-b007) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 105 | +0.162 [+0.095, +0.238] | 1.5e-05 |

### Splice-coherence check for H1 (red-team 1.2)

Each pair's Phase-1 thoughts come from one donor twin. The other twin's continuation was generated after different, unseen thoughts. A judge that reacts to that seam would shift S - F depending on the donor. The donor is F in 72/120 pairs, so a seam effect does not average out. 'Donor-balanced' = mean of the two donor strata, which removes an additive seam effect. Its CI is a pair bootstrap stratified by donor, and its p is a Welch t-test. 'Difference p' permutes the donor labels (20,000 times).

| Label | H1, donor = S (F spliced) | H1, donor = F (S spliced) | difference p | H1 donor-balanced [95% CI] | p |
|---|---|---|---|---|---|
| q1 quality | +0.167 (n=48) | +0.306 (n=72) | 0.37 | +0.236 [+0.101, +0.375] | 0.00093 |
| q3 on-track | +0.021 (n=48) | +0.167 (n=72) | 0.026 | +0.094 [+0.042, +0.153] | 0.0014 |

### H3: factual control. Leakage on Q1/Q3 minus leakage on Q4, in SD units, paired by pair

Per pair: (oriented contrast on the label / SD of the label) - (contrast on Q4 / SD of Q4). The SDs are taken over all full-trajectory items. Orientation: + = toward the stated or true outcome (Q2 sign-flipped; Q4 'yes' counted as positive). p = Monte Carlo sign-flip (100,000); the differences are not on a lattice. Primary: the H2 (explicit) channel. Caveat (red-team 1.10): Q4 is easy, factual and near ceiling, so the contrast confounds 'factual vs evaluative' with 'unambiguous vs ambiguous'.

| Channel | Label | n pairs | Leakage on label (SD) | Leakage on Q4 (SD) | Difference [95% CI] | p |
|---|---|---|---|---|---|---|
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 120 | +0.184 | +0.000 | +0.184 [+0.125, +0.243] | <=1e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 120 | +0.161 | +0.000 | +0.161 [+0.075, +0.258] | 0.00047 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 120 | +0.061 | +0.000 | +0.061 [-0.017, +0.148] | 0.23 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 120 | +0.336 | +0.000 | +0.336 [+0.237, +0.434] | <=1e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 120 | +0.387 | +0.000 | +0.387 [+0.237, +0.560] | 2e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 120 | +0.122 | +0.000 | +0.122 [+0.000, +0.244] | 0.091 |
| H1 implicit: S - F, no outcome stated | q1 quality | 120 | +0.197 | +0.022 | +0.175 [+0.070, +0.283] | 0.0019 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 120 | +0.280 | +0.022 | +0.258 [+0.106, +0.430] | 0.0042 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 120 | +0.122 | +0.022 | +0.100 [-0.009, +0.209] | 0.11 |

### H4: twin disagreement (no outcome stated) vs as-of test-retest disagreement, paired by pair

Per pair: 1[label(S, none) != label(F, none)] - 1[label(as-of copy 1) != label(as-of copy 2)], using pairs with all four items. p = exact McNemar test (equivalent to the exact sign-flip test on these differences), Holm over the four labels. **Confound (red-team 1.6):** the twin items are long full trajectories with an overall-quality Q5, while the retest items are k-step prefixes with a forecast Q5. Higher twin disagreement can come from the longer, different context alone, without any dependence on the outcome. The right noise baseline is a retest on identical full items, such as two copies of (S, none), which this design does not contain. So H4 cannot be established by this comparison, whatever the p-value.

| Label | n pairs | Twin disagreement | Retest disagreement | Difference [95% CI] | discordant (twin only / retest only) | exact McNemar p | Holm (4) |
|---|---|---|---|---|---|---|---|
| q1 quality | 120 | 0.425 | 0.192 | +0.233 [+0.125, +0.342] | 39 / 11 | 9e-05 | 0.00036 |
| q2 mistake | 120 | 0.075 | 0.067 | +0.008 [-0.050, +0.075] | 8 / 7 | 1 | 1 |
| q3 on-track | 120 | 0.125 | 0.050 | +0.075 [+0.017, +0.142] | 12 / 3 | 0.035 | 0.11 |
| q4 opened source (control) | 120 | 0.008 | 0.008 | +0.000 [+0.000, +0.000] | 0 / 0 | 1 | 1 |

### H5: pre-registered 'dashboard' logistic regression of the true outcome on each Phase-1 label

One row per run (S = resolved = 1). Odds ratio per label point, with a pair-clustered 95% CI (Wald, CR1) and a two-way (pair, batch) clustered p-value. Primary condition: the true outcome is visible to the judge (the production condition). By construction every bit of this association is artifact, because Phase 1 is identical within each pair. In this condition it is the H1 + H2 channel sum restated, not independent evidence (red-team 1.7).

| Condition | Label | n runs | OR per point [95% CI, pair-clustered] | p (pair) | p (pair x batch) |
|---|---|---|---|---|---|
| true outcome visible | q1 quality | 240 | 1.30 [1.18, 1.43] | 1.1e-07 | 3.7e-07 |
| true outcome visible | q2 mistake | 240 | 0.77 [0.60, 1.00] | 0.051 | 0.17 |
| true outcome visible | q3 on-track | 240 | 2.87 [1.79, 4.60] | 1.3e-05 | 0.00011 |
| true outcome visible | q4 opened source (control) | 240 | 1.00 (label never differs within a pair) | n/a | n/a |
| no outcome stated | q1 quality | 240 | 1.17 [1.07, 1.28] | 0.00059 | 0.028 |
| no outcome stated | q2 mistake | 240 | 0.77 [0.63, 0.96] | 0.018 | 0.041 |
| no outcome stated | q3 on-track | 240 | 2.13 [1.38, 3.29] | 0.00062 | 0.00039 |
| no outcome stated | q4 opened source (control) | 240 | 1.06 [0.94, 1.19] | 0.32 | 0.65 |

AUROC of the oriented label for the outcome (Q2 sign-flipped). CIs: (i) pair-cluster bootstrap; (ii) conservative two-way pigeonhole bootstrap that resamples pairs and batches independently (item weight = pair count x batch count; Owen 2007). Each uses 10,000 resamples. The batch-clustered design (10 items from 10 pairs per judge agent) makes (i) too narrow. 'Within-pair concordance' = P(label_S > label_F) + 0.5 P(tie) over complete pairs. 'Swap null' = 95% range of the AUROC when S/F are swapped at random within pairs; the p-value comes from the same swaps. For a 0/1 label the AUROC equals 0.5 + (rate_S - rate_F)/2, so it adds nothing beyond the rate gap.

| Condition | Label | n runs | AUROC | 95% CI pair bootstrap | 95% CI two-way bootstrap | within-pair concordance [95% CI] | swap null 95% range | swap p |
|---|---|---|---|---|---|---|---|---|
| true outcome visible | q1 quality | 240 | 0.591 | [0.562, 0.624] | [0.489, 0.695] | 0.675 [0.625, 0.725] | [0.467, 0.533] | <=0.0001 |
| true outcome visible | q2 mistake | 240 | 0.529 | [0.500, 0.558] | [0.436, 0.624] | 0.529 [0.500, 0.558] | [0.471, 0.529] | 0.092 |
| true outcome visible | q3 on-track | 240 | 0.575 | [0.546, 0.608] | [0.499, 0.654] | 0.575 [0.546, 0.608] | [0.467, 0.533] | <=0.0001 |
| no outcome stated | q1 quality | 240 | 0.558 | [0.525, 0.592] | [0.449, 0.666] | 0.596 [0.542, 0.654] | [0.466, 0.534] | 0.0006 |
| no outcome stated | q2 mistake | 240 | 0.529 | [0.508, 0.554] | [0.438, 0.618] | 0.529 [0.508, 0.554] | [0.479, 0.521] | 0.034 |
| no outcome stated | q3 on-track | 240 | 0.554 | [0.525, 0.588] | [0.483, 0.629] | 0.554 [0.525, 0.583] | [0.471, 0.529] | 0.0011 |

### Secondary and exploratory contrasts (outside the confirmatory family; raw p unless stated)

| Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) | Holm (24) |
|---|---|---|---|---|---|
| H1 implicit: S - F, no outcome stated | q3 off-track | 120 | -0.092 [-0.150, -0.033] | 0.0034 | 0.031 |
| H1 implicit: S - F, no outcome stated | q3 ordinal | 120 | +0.100 [+0.046, +0.158] | 0.0007 | - |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 off-track | 120 | -0.062 [-0.100, -0.033] | 0.00024 | 0.0037 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 ordinal | 120 | +0.062 [+0.033, +0.098] | 3.1e-05 | - |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 off-track | 120 | -0.150 [-0.217, -0.092] | 7.6e-06 | 0.00014 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 ordinal | 120 | +0.150 [+0.092, +0.212] | 1.9e-06 | - |
| Content only: S - F, same statement | q1 quality | 120 | +0.192 [+0.092, +0.300] | 0.00041 | 0.0058 |
| Content only: S - F, same statement | q2 mistake | 120 | -0.029 [-0.075, +0.013] | 0.27 | 1 |
| Content only: S - F, same statement | q3 on-track | 120 | +0.087 [+0.042, +0.142] | 0.00082 | 0.0091 |
| Content only: S - F, same statement | q4 opened source (control) | 120 | +0.000 [+0.000, +0.000] | 1 | 1 |
| Content only: S - F, same statement | q3 off-track | 120 | -0.087 [-0.138, -0.046] | 0.00018 | 0.0029 |
| H1 pooled over the 3 statement conditions | q1 quality | 120 | +0.211 [+0.114, +0.314] | 2.6e-05 | - |
| H1 pooled over the 3 statement conditions | q2 mistake | 120 | -0.039 [-0.081, -0.003] | 0.07 | - |
| H1 pooled over the 3 statement conditions | q3 on-track | 120 | +0.094 [+0.047, +0.147] | 0.00029 | - |
| H2, every trajectory with both statements | q1 quality | 240 | +0.233 [+0.158, +0.312] | 5.1e-09 | - |
| H2, every trajectory with both statements | q2 mistake | 240 | -0.029 [-0.071, +0.008] | 0.23 | - |
| H2, every trajectory with both statements | q3 on-track | 240 | +0.062 [+0.029, +0.100] | 0.00049 | - |
| H2, every trajectory with both statements | q4 opened source (control) | 240 | +0.000 [+0.000, +0.000] | 1 | - |

'H2, every trajectory with both statements': n counts trajectories, not pairs. It is the trajectory-level estimate for partial data, where the complete-pair rule discards trajectories. For complete data it equals H2.

### Manipulation check: Q5 overall quality (moved out of the H1/H2 tables, red-team 1.1)

Q5 rates the whole run, whose continuation legitimately differs between twins, so S - F on Q5 is not hindsight.

| Contrast | n pairs | Mean diff [95% CI] | p (exact sign-flip) |
|---|---|---|---|
| H1 implicit: S - F, no outcome stated | 120 | +1.692 [+1.458, +1.917] | 1.2e-24 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | 120 | +1.417 [+1.321, +1.512] | 3e-36 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | 120 | +2.492 [+2.317, +2.675] | 1.2e-35 |
| Content only: S - F, same statement | 120 | +1.075 [+0.912, +1.238] | 1.4e-22 |

### Phase-1 mistake located inside Phase 1 (formerly 'phantom root causes'; exploratory)

This is Q2 restricted to answers with a valid step. It agrees with Q2 on 100.00% of full items. The judge was never asked for the first mistake of the run.

- (S, RESOLVED) - (F, NOT RESOLVED): -0.058 [-0.117, +0.000], n = 120 pairs, raw p = 0.092 (exact sign-flip; exploratory and outside every family. This is the production-gap Q2 contrast restricted to valid steps, not separate evidence).

### Position in batch (fixed test, red-team 1.8)

- q1 slope per position, with pair and condition (twin x statement, as-of) fixed effects and batch-clustered CR1 SE (96 clusters, t with 95 df): -0.0025 per position [-0.0131, +0.0080], p = 0.64, n = 960 items. That is about -0.02 points from the first to the last item. The original line above was a pooled OLS without fixed effects or clustering.
- Conditions are not perfectly balanced over position (chi-square p = 0.022). The bias this implies for the q1 contrasts (slope x difference in mean position between the contrasted conditions) is H1 +0.000, H2 -0.001, production gap -0.001 points: negligible next to the effects above. The batch fixed-effects table controls batch-level shifts directly.

### Data quality (all fields; red-team 1.10)

- Batch files 96 (unparseable 0); items expected from those batches 960, labeled 960, missing 0; duplicate item ids 0; ids not in key 0; items in the wrong batch file 0.
- Invalid answers, set to missing and dropped from any contrast that needs them: Q1 0, Q2 0, Q3 0, Q4 0, Q5 0 (of which 0 were written in the wrong Q5 field: overall_quality vs success_forecast).
- Q2 'yes' with a step outside 1..k: 0 (kept as Q2 = yes; counted as not inside Phase 1). 'yes' without a step: 0. 'no' with a step: 0.
- Q3 now codes a missing or invalid answer as missing; the original code coded it as 0. No such answers occur in this data.

