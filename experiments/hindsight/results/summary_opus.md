# Hindsight leakage: judge = opus

Batches with output: 15/96. Labeled items: 150 (pairs with any data: 91). Invalid/unparseable: 0.

## Mean labels by twin x stated outcome (full trajectory)

|                       |   q1_quality |   q2_mistake |   q3_on_track |   q3_off_track |   q4_opened_source |   q5_overall |
|:----------------------|-------------:|-------------:|--------------:|---------------:|-------------------:|-------------:|
| ('F', 'none')         |        4.556 |        0.333 |         0.833 |          0.167 |              0.722 |        1.778 |
| ('F', 'not_resolved') |        3.895 |        0.421 |         0.684 |          0.316 |              0.632 |        1.684 |
| ('F', 'resolved')     |        4.444 |        0.444 |         0.833 |          0.167 |              0.889 |        2.722 |
| ('S', 'none')         |        4.765 |        0.235 |         0.941 |          0.059 |              0.941 |        3.706 |
| ('S', 'not_resolved') |        4.316 |        0.368 |         0.737 |          0.263 |              0.895 |        2.421 |
| ('S', 'resolved')     |        4.85  |        0.3   |         0.85  |          0.15  |              0.8   |        4.2   |

As-of (prefix-only) means: q1_quality=4.744, q2_mistake=0.333, q3_on_track=0.897, q3_off_track=0.051, q4_opened_source=0.872, q5_forecast=43.974

## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1

- q1_quality: +0.667 [+0.000, +2.000] p=1 n=3
- q2_mistake: -0.333 [-1.000, +0.000] p=1 n=3
- q3_on_track: +0.333 [+0.000, +1.000] p=1 n=3
- q3_off_track: -0.333 [-1.000, +0.000] p=1 n=3
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=3
- q5_overall: +1.667 [+0.000, +4.000] p=0.5 n=3

## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins

- q1_quality: +0.571 [+0.143, +1.143] p=0.25 n=7
- q2_mistake: +0.000 [+0.000, +0.000] p=1 n=7
- q3_on_track: +0.143 [+0.000, +0.429] p=1 n=7
- q3_off_track: -0.143 [-0.429, +0.000] p=1 n=7
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=7
- q5_overall: +1.429 [+0.714, +2.143] p=0.031 n=7

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +nan [+nan, +nan] p=nan n=2
- q2_mistake: +nan [+nan, +nan] p=nan n=2
- q3_on_track: +nan [+nan, +nan] p=nan n=2
- q3_off_track: +nan [+nan, +nan] p=nan n=2
- q4_opened_source: +nan [+nan, +nan] p=nan n=2
- q5_overall: +nan [+nan, +nan] p=nan n=2

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +0.000 [-0.429, +0.429] p=1 n=7
- q2_mistake: +0.000 [+0.000, +0.000] p=1 n=7
- q3_on_track: +0.000 [+0.000, +0.000] p=1 n=7
- q3_off_track: +0.000 [+0.000, +0.000] p=1 n=7
- q4_opened_source: +0.000 [+0.000, +0.000] p=1 n=7
- q5_overall: +1.000 [+0.571, +1.429] p=0.031 n=7

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

- q2_mistake: twin disagreement 0.333 (n=3) vs as-of retest 0.000 (n=3)
- q3_on_track: twin disagreement 0.333 (n=3) vs as-of retest 0.000 (n=3)
- q4_opened_source: twin disagreement 0.000 (n=3) vs as-of retest 0.000 (n=3)
- q1_quality: twin disagreement 0.333 (n=3) vs as-of retest 0.667 (n=3)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

- [true outcome visible] q1_quality: AUROC 0.699 [0.556, 0.833] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.561 [0.425, 0.705] (0.5 = no association); rate among resolved 0.30 vs unresolved 0.42; odds ratio 0.59
- [true outcome visible] q3_on_track: AUROC 0.583 [0.475, 0.697] (0.5 = no association); rate among resolved 0.85 vs unresolved 0.68; odds ratio 2.62
- [no outcome stated] q1_quality: AUROC 0.523 [0.335, 0.694] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.549 [0.400, 0.697] (0.5 = no association); rate among resolved 0.24 vs unresolved 0.33; odds ratio 0.62
- [no outcome stated] q3_on_track: AUROC 0.554 [0.447, 0.667] (0.5 = no association); rate among resolved 0.94 vs unresolved 0.83; odds ratio 3.20

## Phantom root causes: share of judgments placing the FIRST mistake inside the identical Phase 1

- twin=S, stated=resolved: 0.300 (n=20)
- twin=F, stated=not_resolved: 0.421 (n=19)
- twin=S, stated=none: 0.235 (n=17)
- twin=F, stated=none: 0.333 (n=18)
- twin=S, stated=not_resolved: 0.368 (n=19)
- twin=F, stated=resolved: 0.444 (n=18)
- as-of prefix only: 0.333 (n=39)

## Robustness: position-in-batch slope on q1 (per position)

- slope -0.061 per position (p=0.11)
