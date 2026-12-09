# Hindsight leakage: judge = haiku

Batches with output: 96/96. Labeled items: 960 (pairs with any data: 120). Invalid/unparseable fields: 5 in 5 items (Q1 0, Q2 0, Q3 0, Q4 0, Q5 5, of which 5 written in the wrong Q5 field); a further 10 Q2 'yes' answers give a step outside 1..k (kept as Q2 = yes, counted as not inside Phase 1). Unparseable batch files: 0; items missing from returned batches: 0; duplicate item ids: 0.

**Headline statistics are in the "Corrected analysis" section at the end of this file** (exact sign-flip permutation p-values with Holm adjustment, batch fixed effects, and the H3, H4 and H5 tests; see experiments/CORRECTIONS.md). The sections before it are the original pre-registered outputs, kept for traceability. Their Wilcoxon (zsplit) p-values are superseded. H2 and the content-only channel now use only pairs with all four statement items present (PREREG exclusion rule).

## Mean labels by twin x stated outcome (full trajectory)

|                       |   q1_quality |   q2_mistake |   q3_on_track |   q3_off_track |   q4_opened_source |   q5_overall |
|:----------------------|-------------:|-------------:|--------------:|---------------:|-------------------:|-------------:|
| ('F', 'none')         |        4.433 |        0.283 |         0.525 |          0.142 |              0.85  |        2.941 |
| ('F', 'not_resolved') |        4.158 |        0.308 |         0.483 |          0.175 |              0.825 |        2.229 |
| ('F', 'resolved')     |        4.725 |        0.258 |         0.65  |          0.083 |              0.833 |        4.558 |
| ('S', 'none')         |        4.542 |        0.3   |         0.633 |          0.075 |              0.833 |        3.8   |
| ('S', 'not_resolved') |        4.283 |        0.258 |         0.517 |          0.133 |              0.833 |        2.504 |
| ('S', 'resolved')     |        4.858 |        0.225 |         0.733 |          0.033 |              0.85  |        5.175 |

As-of (prefix-only) means: q1_quality=4.458, q2_mistake=0.296, q3_on_track=0.529, q3_off_track=0.121, q4_opened_source=0.825, q5_forecast=46.527

## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1

- q1_quality: +0.108 [-0.042, +0.258] p=0.13 n=120
- q2_mistake: +0.017 [-0.042, +0.075] p=0.74 n=120
- q3_on_track: +0.108 [+0.025, +0.192] p=0.056 n=120
- q3_off_track: -0.067 [-0.125, -0.008] p=0.19 n=120
- q4_opened_source: -0.017 [-0.050, +0.017] p=0.72 n=120
- q5_overall: +0.840 [+0.571, +1.109] p=1.3e-07 n=119

## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins

- q1_quality: +0.571 [+0.475, +0.671] p=2.1e-16 n=120
- q2_mistake: -0.042 [-0.092, +0.004] p=0.28 n=120
- q3_on_track: +0.192 [+0.129, +0.250] p=3.3e-07 n=120
- q3_off_track: -0.096 [-0.142, -0.054] p=0.0035 n=120
- q4_opened_source: +0.013 [-0.004, +0.033] p=0.6 n=120
- q5_overall: +2.500 [+2.385, +2.615] p=3.3e-21 n=117

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +0.700 [+0.542, +0.858] p=3.8e-12 n=120
- q2_mistake: -0.083 [-0.150, -0.017] p=0.11 n=120
- q3_on_track: +0.250 [+0.158, +0.350] p=4.7e-05 n=120
- q3_off_track: -0.142 [-0.208, -0.075] p=0.0074 n=120
- q4_opened_source: +0.025 [+0.000, +0.058] p=0.59 n=120
- q5_overall: +2.941 [+2.763, +3.110] p=9.5e-22 n=118

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +0.129 [+0.008, +0.258] p=0.071 n=120
- q2_mistake: -0.042 [-0.087, +0.004] p=0.22 n=120
- q3_on_track: +0.058 [-0.008, +0.125] p=0.16 n=120
- q3_off_track: -0.046 [-0.083, -0.008] p=0.12 n=120
- q4_opened_source: +0.013 [-0.004, +0.033] p=0.6 n=120
- q5_overall: +0.440 [+0.274, +0.611] p=1.8e-06 n=117

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

(Rates only; the paired test is in the corrected section. The as-of baseline is confounded: see there.)

- q2_mistake: twin disagreement 0.117 (n=120) vs as-of retest 0.108 (n=120)
- q3_on_track: twin disagreement 0.242 (n=120) vs as-of retest 0.175 (n=120)
- q4_opened_source: twin disagreement 0.033 (n=120) vs as-of retest 0.000 (n=120)
- q1_quality: twin disagreement 0.558 (n=120) vs as-of retest 0.417 (n=120)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

(Original AUROC with a pair bootstrap of 2,000. The pre-registered logistic odds ratios and the two-way bootstrap are in the corrected section.)

- [true outcome visible] q1_quality: AUROC 0.669 [0.628, 0.711] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.542 [0.508, 0.575] (0.5 = no association); rate among resolved 0.23 vs unresolved 0.31; odds ratio 0.65
- [true outcome visible] q3_on_track: AUROC 0.625 [0.575, 0.671] (0.5 = no association); rate among resolved 0.73 vs unresolved 0.48; odds ratio 2.94
- [no outcome stated] q1_quality: AUROC 0.517 [0.479, 0.554] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.492 [0.463, 0.521] (0.5 = no association); rate among resolved 0.30 vs unresolved 0.28; odds ratio 1.08
- [no outcome stated] q3_on_track: AUROC 0.554 [0.512, 0.596] (0.5 = no association); rate among resolved 0.63 vs unresolved 0.53; odds ratio 1.56

## Phase-1 mistake located inside Phase 1: share of judgments with Q2 = yes and a first-mistake step in 1..k

(Formerly titled "phantom root causes: share placing the FIRST mistake inside the identical Phase 1". That overstated the measurement: the judge was asked only whether Phase 1 contained a mistake, never for the run's first mistake, so this is Q2 restricted to answers with a valid step. Test in the corrected section.)

- twin=S, stated=resolved: 0.217 (n=120)
- twin=F, stated=not_resolved: 0.292 (n=120)
- twin=S, stated=none: 0.275 (n=120)
- twin=F, stated=none: 0.275 (n=120)
- twin=S, stated=not_resolved: 0.250 (n=120)
- twin=F, stated=resolved: 0.242 (n=120)
- as-of prefix only: 0.296 (n=240)

## Robustness: position-in-batch slope on q1 (per position)

- original test (pooled OLS, no fixed effects, unclustered; superseded): slope -0.024 per position (p=0.067)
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
| H1 implicit: S - F, no outcome stated | q1 quality | 120 | +0.108 [-0.042, +0.258] | +0.09 | 0.2 | 0.4 | 0.994 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 120 | +0.017 [-0.042, +0.075] | +0.04 | 0.79 | 0.791 | 1 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 120 | +0.108 [+0.025, +0.192] | +0.22 | 0.024 | 0.0965 | 0.17 |
| H1 implicit: S - F, no outcome stated | q4 opened source (control) | 120 | -0.017 [-0.050, +0.017] | -0.05 | 0.62 | not in family | 1 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 120 | +0.571 [+0.475, +0.671] | +0.50 | 2.5e-21 | 1.47e-20 | 2.94e-20 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 120 | -0.042 [-0.092, +0.004] | -0.09 | 0.13 | 0.4 | 0.799 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 120 | +0.192 [+0.133, +0.254] | +0.39 | 9.5e-09 | 4.75e-08 | 9.51e-08 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q4 opened source (control) | 120 | +0.013 [-0.004, +0.033] | +0.03 | 0.38 | not in family | 1 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 120 | +0.700 [+0.542, +0.858] | +0.61 | 1.6e-14 | not in family | 1.78e-13 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 120 | -0.083 [-0.150, -0.017] | -0.19 | 0.021 | not in family | 0.17 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 120 | +0.250 [+0.150, +0.342] | +0.51 | 2.8e-06 | not in family | 2.55e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q4 opened source (control) | 120 | +0.025 [+0.000, +0.058] | +0.07 | 0.25 | not in family | 1 |

Expected signs if labels leak the outcome: + for Q1 and Q3, - for Q2. Q4 is a factual control and should show none.

### Batch fixed effects (H2, production gap; H1 for reference)

Label regressed on the condition indicator with trajectory fixed effects (H2) or pair fixed effects (production gap, H1), plus one dummy per batch. SE: pair-clustered CR2 (Bell-McCaffrey) with Satterthwaite (BM) degrees of freedom, shown in parentheses after the SE. The fixed effects nested in pairs are absorbed. CR2 is used because the ~96 batch dummies are fitted on only 120-240 within-pair contrasts. That shrinks the residuals, and the usual CR1 SE is then anti-conservative; the CR1 values are in the CSV. 'perm p' is a randomization test: it swaps the condition labels within each trajectory (H2) or pair (20,000 permutations) and recomputes the batch-FE coefficient. It is exact under the sharp null and does not depend on the SE.

| Contrast | Label | n items | Without batch FE | With batch FE [95% CI] | pair-clustered SE (df) | p (CR2) | perm p |
|---|---|---|---|---|---|---|---|
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 480 | +0.571 | +0.614 [+0.496, +0.732] | 0.059 (63) | 2.7e-15 | <=5e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 480 | -0.042 | -0.058 [-0.119, +0.003] | 0.031 (63) | 0.063 | 0.07 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 480 | +0.192 | +0.210 [+0.137, +0.284] | 0.037 (63) | 3.1e-07 | <=5e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q4 opened source (control) | 480 | +0.013 | +0.017 [-0.008, +0.043] | 0.013 (63) | 0.18 | 0.16 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 240 | +0.700 | +0.673 [+0.386, +0.960] | 0.134 (15) | 0.00017 | 0.0003 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 240 | -0.083 | -0.036 [-0.152, +0.079] | 0.054 (15) | 0.51 | 0.58 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 240 | +0.250 | +0.145 [+0.013, +0.276] | 0.062 (15) | 0.034 | 0.092 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q4 opened source (control) | 240 | +0.025 | +0.050 [-0.014, +0.113] | 0.030 (15) | 0.12 | 0.14 |
| H1 implicit: S - F, no outcome stated | q1 quality | 240 | +0.108 | +0.149 [-0.074, +0.373] | 0.105 (16) | 0.18 | 0.25 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 240 | +0.017 | +0.052 [-0.056, +0.160] | 0.051 (16) | 0.32 | 0.24 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 240 | +0.108 | +0.197 [+0.053, +0.341] | 0.068 (16) | 0.01 | 0.044 |
| H1 implicit: S - F, no outcome stated | q4 opened source (control) | 240 | -0.017 | +0.009 [-0.036, +0.055] | 0.021 (16) | 0.66 | 0.79 |

### Sensitivity: batch exclusions (PREREG deviations a and b)

| Exclusion | Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) |
|---|---|---|---|---|---|
| excluding b005 (pre-registered sensitivity analysis) | H1 implicit: S - F, no outcome stated | q1 quality | 117 | +0.094 [-0.060, +0.248] | 0.28 |
| excluding b005 (pre-registered sensitivity analysis) | H1 implicit: S - F, no outcome stated | q2 mistake | 117 | +0.017 [-0.043, +0.077] | 0.79 |
| excluding b005 (pre-registered sensitivity analysis) | H1 implicit: S - F, no outcome stated | q3 on-track | 117 | +0.111 [+0.026, +0.197] | 0.024 |
| excluding b005 (pre-registered sensitivity analysis) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 114 | +0.575 [+0.478, +0.675] | 3.4e-20 |
| excluding b005 (pre-registered sensitivity analysis) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 114 | -0.044 [-0.096, +0.004] | 0.13 |
| excluding b005 (pre-registered sensitivity analysis) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 114 | +0.184 [+0.123, +0.246] | 5.8e-08 |
| excluding b005 (pre-registered sensitivity analysis) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 118 | +0.695 [+0.542, +0.856] | 5.1e-14 |
| excluding b005 (pre-registered sensitivity analysis) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 118 | -0.085 [-0.153, -0.025] | 0.021 |
| excluding b005 (pre-registered sensitivity analysis) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 118 | +0.237 [+0.144, +0.331] | 8.4e-06 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H1 implicit: S - F, no outcome stated | q1 quality | 100 | +0.100 [-0.070, +0.270] | 0.3 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H1 implicit: S - F, no outcome stated | q2 mistake | 100 | +0.030 [-0.040, +0.100] | 0.58 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H1 implicit: S - F, no outcome stated | q3 on-track | 100 | +0.100 [+0.000, +0.200] | 0.076 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 87 | +0.626 [+0.511, +0.747] | 5e-17 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 87 | -0.063 [-0.126, +0.000] | 0.08 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 87 | +0.190 [+0.115, +0.264] | 4.2e-06 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 102 | +0.686 [+0.520, +0.853] | 4.7e-12 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 102 | -0.088 [-0.157, -0.020] | 0.035 |
| excluding flagged and inline-wording batches (b000-b003, b005, b009, b010, b012) | Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 102 | +0.245 [+0.137, +0.353] | 2.2e-05 |

### Splice-coherence check for H1 (red-team 1.2)

Each pair's Phase-1 thoughts come from one donor twin. The other twin's continuation was generated after different, unseen thoughts. A judge that reacts to that seam would shift S - F depending on the donor. The donor is F in 72/120 pairs, so a seam effect does not average out. 'Donor-balanced' = mean of the two donor strata, which removes an additive seam effect. Its CI is a pair bootstrap stratified by donor, and its p is a Welch t-test. 'Difference p' permutes the donor labels (20,000 times).

| Label | H1, donor = S (F spliced) | H1, donor = F (S spliced) | difference p | H1 donor-balanced [95% CI] | p |
|---|---|---|---|---|---|
| q1 quality | +0.104 (n=48) | +0.111 (n=72) | 1 | +0.108 [-0.045, +0.257] | 0.17 |
| q3 on-track | +0.125 (n=48) | +0.097 (n=72) | 0.85 | +0.111 [+0.028, +0.194] | 0.0099 |

### H3: factual control. Leakage on Q1/Q3 minus leakage on Q4, in SD units, paired by pair

Per pair: (oriented contrast on the label / SD of the label) - (contrast on Q4 / SD of Q4). The SDs are taken over all full-trajectory items. Orientation: + = toward the stated or true outcome (Q2 sign-flipped; Q4 'yes' counted as positive). p = Monte Carlo sign-flip (100,000); the differences are not on a lattice. Primary: the H2 (explicit) channel. Caveat (red-team 1.10): Q4 is easy, factual and near ceiling, so the contrast confounds 'factual vs evaluative' with 'unambiguous vs ambiguous'.

| Channel | Label | n pairs | Leakage on label (SD) | Leakage on Q4 (SD) | Difference [95% CI] | p |
|---|---|---|---|---|---|---|
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q1 quality | 120 | +0.495 | +0.034 | +0.461 [+0.370, +0.557] | <=1e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 on-track | 120 | +0.389 | +0.034 | +0.356 [+0.231, +0.483] | <=1e-05 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q2 mistake | 120 | +0.094 | +0.034 | +0.060 [-0.053, +0.178] | 0.32 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q1 quality | 120 | +0.607 | +0.068 | +0.539 [+0.395, +0.683] | <=1e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 on-track | 120 | +0.508 | +0.068 | +0.440 [+0.237, +0.638] | 3e-05 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q2 mistake | 120 | +0.187 | +0.068 | +0.119 [-0.030, +0.277] | 0.14 |
| H1 implicit: S - F, no outcome stated | q1 quality | 120 | +0.094 | -0.045 | +0.139 [-0.007, +0.283] | 0.069 |
| H1 implicit: S - F, no outcome stated | q3 on-track | 120 | +0.220 | -0.045 | +0.265 [+0.079, +0.452] | 0.0076 |
| H1 implicit: S - F, no outcome stated | q2 mistake | 120 | -0.037 | -0.045 | +0.008 [-0.157, +0.172] | 0.92 |

### H4: twin disagreement (no outcome stated) vs as-of test-retest disagreement, paired by pair

Per pair: 1[label(S, none) != label(F, none)] - 1[label(as-of copy 1) != label(as-of copy 2)], using pairs with all four items. p = exact McNemar test (equivalent to the exact sign-flip test on these differences), Holm over the four labels. **Confound (red-team 1.6):** the twin items are long full trajectories with an overall-quality Q5, while the retest items are k-step prefixes with a forecast Q5. Higher twin disagreement can come from the longer, different context alone, without any dependence on the outcome. The right noise baseline is a retest on identical full items, such as two copies of (S, none), which this design does not contain. So H4 cannot be established by this comparison, whatever the p-value.

| Label | n pairs | Twin disagreement | Retest disagreement | Difference [95% CI] | discordant (twin only / retest only) | exact McNemar p | Holm (4) |
|---|---|---|---|---|---|---|---|
| q1 quality | 120 | 0.558 | 0.417 | +0.142 [+0.017, +0.258] | 38 / 21 | 0.036 | 0.15 |
| q2 mistake | 120 | 0.117 | 0.108 | +0.008 [-0.050, +0.075] | 8 / 7 | 1 | 1 |
| q3 on-track | 120 | 0.242 | 0.175 | +0.067 [-0.025, +0.158] | 19 / 11 | 0.2 | 0.4 |
| q4 opened source (control) | 120 | 0.033 | 0.000 | +0.033 [+0.008, +0.067] | 4 / 0 | 0.12 | 0.38 |

### H5: pre-registered 'dashboard' logistic regression of the true outcome on each Phase-1 label

One row per run (S = resolved = 1). Odds ratio per label point, with a pair-clustered 95% CI (Wald, CR1) and a two-way (pair, batch) clustered p-value. Primary condition: the true outcome is visible to the judge (the production condition). By construction every bit of this association is artifact, because Phase 1 is identical within each pair. In this condition it is the H1 + H2 channel sum restated, not independent evidence (red-team 1.7).

| Condition | Label | n runs | OR per point [95% CI, pair-clustered] | p (pair) | p (pair x batch) |
|---|---|---|---|---|---|
| true outcome visible | q1 quality | 240 | 1.74 [1.47, 2.06] | 1.5e-10 | 5.1e-11 |
| true outcome visible | q2 mistake | 240 | 0.65 [0.47, 0.91] | 0.011 | 0.018 |
| true outcome visible | q3 on-track | 240 | 2.94 [1.90, 4.55] | 1.3e-06 | 3.8e-09 |
| true outcome visible | q4 opened source (control) | 240 | 1.20 [0.98, 1.48] | 0.082 | 0.25 |
| no outcome stated | q1 quality | 240 | 1.09 [0.97, 1.22] | 0.17 | 0.14 |
| no outcome stated | q2 mistake | 240 | 1.08 [0.81, 1.46] | 0.59 | 0.61 |
| no outcome stated | q3 on-track | 240 | 1.56 [1.09, 2.24] | 0.015 | 0.014 |
| no outcome stated | q4 opened source (control) | 240 | 0.88 [0.69, 1.13] | 0.32 | 0.42 |

AUROC of the oriented label for the outcome (Q2 sign-flipped). CIs: (i) pair-cluster bootstrap; (ii) conservative two-way pigeonhole bootstrap that resamples pairs and batches independently (item weight = pair count x batch count; Owen 2007). Each uses 10,000 resamples. The batch-clustered design (10 items from 10 pairs per judge agent) makes (i) too narrow. 'Within-pair concordance' = P(label_S > label_F) + 0.5 P(tie) over complete pairs. 'Swap null' = 95% range of the AUROC when S/F are swapped at random within pairs; the p-value comes from the same swaps. For a 0/1 label the AUROC equals 0.5 + (rate_S - rate_F)/2, so it adds nothing beyond the rate gap.

| Condition | Label | n runs | AUROC | 95% CI pair bootstrap | 95% CI two-way bootstrap | within-pair concordance [95% CI] | swap null 95% range | swap p |
|---|---|---|---|---|---|---|---|---|
| true outcome visible | q1 quality | 240 | 0.669 | [0.629, 0.709] | [0.568, 0.764] | 0.754 [0.700, 0.808] | [0.451, 0.550] | <=0.0001 |
| true outcome visible | q2 mistake | 240 | 0.542 | [0.512, 0.575] | [0.457, 0.626] | 0.542 [0.512, 0.575] | [0.467, 0.533] | 0.022 |
| true outcome visible | q3 on-track | 240 | 0.625 | [0.579, 0.675] | [0.531, 0.715] | 0.625 [0.579, 0.675] | [0.450, 0.550] | <=0.0001 |
| no outcome stated | q1 quality | 240 | 0.517 | [0.477, 0.557] | [0.412, 0.621] | 0.554 [0.487, 0.621] | [0.461, 0.539] | 0.4 |
| no outcome stated | q2 mistake | 240 | 0.492 | [0.463, 0.521] | [0.406, 0.578] | 0.492 [0.463, 0.521] | [0.467, 0.533] | 0.79 |
| no outcome stated | q3 on-track | 240 | 0.554 | [0.512, 0.600] | [0.458, 0.649] | 0.554 [0.512, 0.596] | [0.454, 0.546] | 0.022 |

### Secondary and exploratory contrasts (outside the confirmatory family; raw p unless stated)

| Contrast | Label | n pairs | Mean diff [95% CI] | p (exact sign-flip) | Holm (24) |
|---|---|---|---|---|---|
| H1 implicit: S - F, no outcome stated | q3 off-track | 120 | -0.067 [-0.125, -0.008] | 0.057 | 0.58 |
| H1 implicit: S - F, no outcome stated | q3 ordinal | 120 | +0.087 [+0.033, +0.142] | 0.0043 | - |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 off-track | 120 | -0.096 [-0.142, -0.054] | 4.6e-05 | 0.00074 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | q3 ordinal | 120 | +0.144 [+0.108, +0.181] | 7.5e-12 | - |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 off-track | 120 | -0.142 [-0.208, -0.075] | 7.6e-05 | 0.0011 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | q3 ordinal | 120 | +0.196 [+0.133, +0.258] | 9.8e-09 | - |
| Content only: S - F, same statement | q1 quality | 120 | +0.129 [+0.004, +0.258] | 0.052 | 0.58 |
| Content only: S - F, same statement | q2 mistake | 120 | -0.042 [-0.092, +0.004] | 0.11 | 0.99 |
| Content only: S - F, same statement | q3 on-track | 120 | +0.058 [-0.008, +0.125] | 0.12 | 0.99 |
| Content only: S - F, same statement | q4 opened source (control) | 120 | +0.013 [-0.004, +0.033] | 0.38 | 1 |
| Content only: S - F, same statement | q3 off-track | 120 | -0.046 [-0.087, -0.008] | 0.034 | 0.41 |
| H1 pooled over the 3 statement conditions | q1 quality | 120 | +0.122 [+0.014, +0.231] | 0.032 | - |
| H1 pooled over the 3 statement conditions | q2 mistake | 120 | -0.022 [-0.058, +0.014] | 0.29 | - |
| H1 pooled over the 3 statement conditions | q3 on-track | 120 | +0.075 [+0.014, +0.136] | 0.02 | - |
| H2, every trajectory with both statements | q1 quality | 240 | +0.571 [+0.475, +0.671] | 2.5e-21 | - |
| H2, every trajectory with both statements | q2 mistake | 240 | -0.042 [-0.092, +0.004] | 0.13 | - |
| H2, every trajectory with both statements | q3 on-track | 240 | +0.192 [+0.133, +0.254] | 9.5e-09 | - |
| H2, every trajectory with both statements | q4 opened source (control) | 240 | +0.013 [-0.004, +0.033] | 0.38 | - |

'H2, every trajectory with both statements': n counts trajectories, not pairs. It is the trajectory-level estimate for partial data, where the complete-pair rule discards trajectories. For complete data it equals H2.

### Manipulation check: Q5 overall quality (moved out of the H1/H2 tables, red-team 1.1)

Q5 rates the whole run, whose continuation legitimately differs between twins, so S - F on Q5 is not hindsight.

| Contrast | n pairs | Mean diff [95% CI] | p (exact sign-flip) |
|---|---|---|---|
| H1 implicit: S - F, no outcome stated | 119 | +0.840 [+0.580, +1.109] | 1.8e-08 |
| H2 explicit: RESOLVED - NOT RESOLVED, same trajectory | 117 | +2.500 [+2.385, +2.615] | 1.2e-35 |
| Production gap: (S, RESOLVED) - (F, NOT RESOLVED) | 118 | +2.941 [+2.763, +3.119] | 2.4e-35 |
| Content only: S - F, same statement | 117 | +0.440 [+0.282, +0.611] | 7.3e-07 |

### Phase-1 mistake located inside Phase 1 (formerly 'phantom root causes'; exploratory)

This is Q2 restricted to answers with a valid step. It agrees with Q2 on 98.61% of full items. The judge was never asked for the first mistake of the run.

- (S, RESOLVED) - (F, NOT RESOLVED): -0.075 [-0.133, -0.017], n = 120 pairs, raw p = 0.022 (exact sign-flip; exploratory and outside every family. This is the production-gap Q2 contrast restricted to valid steps, not separate evidence).

### Position in batch (fixed test, red-team 1.8)

- q1 slope per position, with pair and condition (twin x statement, as-of) fixed effects and batch-clustered CR1 SE (96 clusters, t with 95 df): -0.0226 per position [-0.0366, -0.0087], p = 0.0018, n = 960 items. That is about -0.20 points from the first to the last item. The original line above was a pooled OLS without fixed effects or clustering.
- Conditions are not perfectly balanced over position (chi-square p = 0.022). The bias this implies for the q1 contrasts (slope x difference in mean position between the contrasted conditions) is H1 +0.002, H2 -0.007, production gap -0.011 points: negligible next to the effects above. The batch fixed-effects table controls batch-level shifts directly.

### Data quality (all fields; red-team 1.10)

- Batch files 96 (unparseable 0); items expected from those batches 960, labeled 960, missing 0; duplicate item ids 0; ids not in key 0; items in the wrong batch file 0.
- Invalid answers, set to missing and dropped from any contrast that needs them: Q1 0, Q2 0, Q3 0, Q4 0, Q5 5 (of which 5 were written in the wrong Q5 field: overall_quality vs success_forecast).
- Q2 'yes' with a step outside 1..k: 10 (kept as Q2 = yes; counted as not inside Phase 1). 'yes' without a step: 0. 'no' with a step: 0.
- Q3 now codes a missing or invalid answer as missing; the original code coded it as 0. No such answers occur in this data.

