# Hindsight leakage: judge = haiku

Batches with output: 70/96. Labeled items: 700 (pairs with any data: 120). Invalid/unparseable: 0.

## Mean labels by twin x stated outcome (full trajectory)

|                       |   q1_quality |   q2_mistake |   q3_on_track |   q3_off_track |   q4_opened_source |   q5_overall |
|:----------------------|-------------:|-------------:|--------------:|---------------:|-------------------:|-------------:|
| ('F', 'none')         |        4.333 |        0.298 |         0.5   |          0.155 |              0.833 |        2.843 |
| ('F', 'not_resolved') |        4.122 |        0.341 |         0.512 |          0.207 |              0.78  |        2.188 |
| ('F', 'resolved')     |        4.839 |        0.215 |         0.688 |          0.075 |              0.871 |        4.57  |
| ('S', 'none')         |        4.489 |        0.309 |         0.606 |          0.085 |              0.862 |        3.702 |
| ('S', 'not_resolved') |        4.297 |        0.264 |         0.505 |          0.132 |              0.824 |        2.505 |
| ('S', 'resolved')     |        4.84  |        0.198 |         0.728 |          0.037 |              0.827 |        5.086 |

As-of (prefix-only) means: q1_quality=4.457, q2_mistake=0.28, q3_on_track=0.526, q3_off_track=0.109, q4_opened_source=0.834, q5_forecast=46.406

## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1

- q1_quality: +0.087 [-0.116, +0.290] p=0.25 n=69
- q2_mistake: +0.000 [-0.087, +0.072] p=1 n=69
- q3_on_track: +0.130 [+0.014, +0.246] p=0.089 n=69
- q3_off_track: -0.058 [-0.145, +0.014] p=0.39 n=69
- q4_opened_source: +0.000 [-0.043, +0.043] p=1 n=69
- q5_overall: +0.754 [+0.420, +1.101] p=0.00022 n=69

## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins

- q1_quality: +0.533 [+0.380, +0.690] p=1.6e-08 n=92
- q2_mistake: -0.049 [-0.130, +0.033] p=0.38 n=92
- q3_on_track: +0.152 [+0.060, +0.245] p=0.0051 n=92
- q3_off_track: -0.060 [-0.130, +0.011] p=0.21 n=92
- q4_opened_source: +0.011 [+0.000, +0.027] p=0.68 n=92
- q5_overall: +2.451 [+2.275, +2.621] p=5.5e-17 n=91

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +0.607 [+0.393, +0.839] p=1.1e-05 n=56
- q2_mistake: -0.054 [-0.125, +0.018] p=0.46 n=56
- q3_on_track: +0.214 [+0.071, +0.357] p=0.018 n=56
- q3_off_track: -0.161 [-0.268, -0.071] p=0.039 n=56
- q4_opened_source: +0.018 [+0.000, +0.054] p=0.79 n=56
- q5_overall: +3.019 [+2.778, +3.259] p=8.3e-11 n=54

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +0.032 [-0.147, +0.211] p=0.76 n=95
- q2_mistake: -0.005 [-0.079, +0.068] p=0.99 n=95
- q3_on_track: +0.032 [-0.058, +0.121] p=0.53 n=95
- q3_off_track: -0.047 [-0.121, +0.021] p=0.38 n=95
- q4_opened_source: +0.000 [-0.016, +0.016] p=1 n=95
- q5_overall: +0.404 [+0.176, +0.638] p=0.00041 n=94

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

- q2_mistake: twin disagreement 0.116 (n=69) vs as-of retest 0.062 (n=65)
- q3_on_track: twin disagreement 0.275 (n=69) vs as-of retest 0.154 (n=65)
- q4_opened_source: twin disagreement 0.029 (n=69) vs as-of retest 0.000 (n=65)
- q1_quality: twin disagreement 0.551 (n=69) vs as-of retest 0.415 (n=65)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

- [true outcome visible] q1_quality: AUROC 0.659 [0.600, 0.722] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.572 [0.528, 0.620] (0.5 = no association); rate among resolved 0.20 vs unresolved 0.34; odds ratio 0.47
- [true outcome visible] q3_on_track: AUROC 0.608 [0.545, 0.671] (0.5 = no association); rate among resolved 0.73 vs unresolved 0.51; odds ratio 2.55
- [no outcome stated] q1_quality: AUROC 0.528 [0.466, 0.588] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.495 [0.446, 0.540] (0.5 = no association); rate among resolved 0.31 vs unresolved 0.30; odds ratio 1.05
- [no outcome stated] q3_on_track: AUROC 0.553 [0.496, 0.610] (0.5 = no association); rate among resolved 0.61 vs unresolved 0.50; odds ratio 1.54

## Phantom root causes: share of judgments placing the FIRST mistake inside the identical Phase 1

- twin=S, stated=resolved: 0.185 (n=81)
- twin=F, stated=not_resolved: 0.329 (n=82)
- twin=S, stated=none: 0.277 (n=94)
- twin=F, stated=none: 0.286 (n=84)
- twin=S, stated=not_resolved: 0.253 (n=91)
- twin=F, stated=resolved: 0.204 (n=93)
- as-of prefix only: 0.280 (n=175)

## Robustness: position-in-batch slope on q1 (per position)

- slope -0.033 per position (p=0.033)
