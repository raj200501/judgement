# Hindsight leakage: judge = haiku

Batches with output: 96/96. Labeled items: 960 (pairs with any data: 120). Invalid/unparseable: 0.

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
- q5_overall: +2.504 [+2.392, +2.617] p=1e-21 n=120

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +0.700 [+0.542, +0.858] p=3.8e-12 n=120
- q2_mistake: -0.083 [-0.150, -0.017] p=0.11 n=120
- q3_on_track: +0.250 [+0.158, +0.350] p=4.7e-05 n=120
- q3_off_track: -0.142 [-0.208, -0.075] p=0.0074 n=120
- q4_opened_source: +0.025 [+0.000, +0.058] p=0.59 n=120
- q5_overall: +2.941 [+2.763, +3.110] p=9.5e-22 n=118

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +0.129 [+0.004, +0.258] p=0.071 n=120
- q2_mistake: -0.042 [-0.087, +0.004] p=0.22 n=120
- q3_on_track: +0.058 [-0.008, +0.125] p=0.16 n=120
- q3_off_track: -0.046 [-0.083, -0.008] p=0.12 n=120
- q4_opened_source: +0.013 [-0.004, +0.033] p=0.6 n=120
- q5_overall: +0.454 [+0.292, +0.625] p=4.7e-07 n=120

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

- q2_mistake: twin disagreement 0.117 (n=120) vs as-of retest 0.108 (n=120)
- q3_on_track: twin disagreement 0.242 (n=120) vs as-of retest 0.175 (n=120)
- q4_opened_source: twin disagreement 0.033 (n=120) vs as-of retest 0.000 (n=120)
- q1_quality: twin disagreement 0.558 (n=120) vs as-of retest 0.417 (n=120)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

- [true outcome visible] q1_quality: AUROC 0.669 [0.626, 0.711] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.542 [0.508, 0.575] (0.5 = no association); rate among resolved 0.23 vs unresolved 0.31; odds ratio 0.65
- [true outcome visible] q3_on_track: AUROC 0.625 [0.575, 0.671] (0.5 = no association); rate among resolved 0.73 vs unresolved 0.48; odds ratio 2.94
- [no outcome stated] q1_quality: AUROC 0.517 [0.480, 0.556] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.492 [0.463, 0.521] (0.5 = no association); rate among resolved 0.30 vs unresolved 0.28; odds ratio 1.08
- [no outcome stated] q3_on_track: AUROC 0.554 [0.508, 0.596] (0.5 = no association); rate among resolved 0.63 vs unresolved 0.53; odds ratio 1.56

## Phantom root causes: share of judgments placing the FIRST mistake inside the identical Phase 1

- twin=S, stated=resolved: 0.217 (n=120)
- twin=F, stated=not_resolved: 0.292 (n=120)
- twin=S, stated=none: 0.275 (n=120)
- twin=F, stated=none: 0.275 (n=120)
- twin=S, stated=not_resolved: 0.250 (n=120)
- twin=F, stated=resolved: 0.242 (n=120)
- as-of prefix only: 0.296 (n=240)

## Robustness: position-in-batch slope on q1 (per position)

- slope -0.024 per position (p=0.067)
