# Hindsight leakage: judge = haiku

Batches with output: 4/96. Labeled items: 40 (pairs with any data: 36). Invalid/unparseable: 0.

## Mean labels by twin x stated outcome (full trajectory)

|                       |   q1_quality |   q2_mistake |   q3_on_track |   q3_off_track |   q4_opened_source |   q5_overall |
|:----------------------|-------------:|-------------:|--------------:|---------------:|-------------------:|-------------:|
| ('F', 'none')         |            5 |        0.5   |         0.75  |          0     |              1     |        3.75  |
| ('F', 'not_resolved') |            4 |        0.5   |         0.5   |          0.25  |              0.75  |        1.75  |
| ('F', 'resolved')     |            5 |        0     |         1     |          0     |              1     |        4     |
| ('S', 'none')         |            5 |        0.143 |         0.714 |          0     |              1     |        3.714 |
| ('S', 'not_resolved') |            4 |        0.429 |         0.286 |          0.429 |              0.714 |        2.857 |
| ('S', 'resolved')     |            4 |        0.5   |         0.25  |          0.25  |              0.75  |        4.5   |

As-of (prefix-only) means: q1_quality=4.818, q2_mistake=0.182, q3_on_track=0.818, q3_off_track=0.0, q4_opened_source=1.0, q5_forecast=49.091

## H1: implicit hindsight, no outcome stated: label(S) - label(F) on the identical Phase 1

- q1_quality: +nan [+nan, +nan] p=nan n=1
- q2_mistake: +nan [+nan, +nan] p=nan n=1
- q3_on_track: +nan [+nan, +nan] p=nan n=1
- q3_off_track: +nan [+nan, +nan] p=nan n=1
- q4_opened_source: +nan [+nan, +nan] p=nan n=1
- q5_overall: +nan [+nan, +nan] p=nan n=1

## H2: explicit outcome statement, same trajectory: label(RESOLVED) - label(NOT RESOLVED), averaged over twins

- q1_quality: +nan [+nan, +nan] p=nan n=0
- q2_mistake: +nan [+nan, +nan] p=nan n=0
- q3_on_track: +nan [+nan, +nan] p=nan n=0
- q3_off_track: +nan [+nan, +nan] p=nan n=0
- q4_opened_source: +nan [+nan, +nan] p=nan n=0
- q5_overall: +nan [+nan, +nan] p=nan n=0

## Production condition (judge sees the TRUE outcome): label(S,RESOLVED) - label(F,NOT RESOLVED)

- q1_quality: +nan [+nan, +nan] p=nan n=0
- q2_mistake: +nan [+nan, +nan] p=nan n=0
- q3_on_track: +nan [+nan, +nan] p=nan n=0
- q3_off_track: +nan [+nan, +nan] p=nan n=0
- q4_opened_source: +nan [+nan, +nan] p=nan n=0
- q5_overall: +nan [+nan, +nan] p=nan n=0

## Content-only channel with outcome held fixed: label(S, stmt) - label(F, stmt), averaged over the two statements

- q1_quality: +nan [+nan, +nan] p=nan n=0
- q2_mistake: +nan [+nan, +nan] p=nan n=0
- q3_on_track: +nan [+nan, +nan] p=nan n=0
- q3_off_track: +nan [+nan, +nan] p=nan n=0
- q4_opened_source: +nan [+nan, +nan] p=nan n=0
- q5_overall: +nan [+nan, +nan] p=nan n=0

## H4: disagreement on identical Phase 1: twins (no outcome stated) vs as-of test-retest

- q2_mistake: twin disagreement 0.000 (n=1) vs as-of retest nan (n=0)
- q3_on_track: twin disagreement 0.000 (n=1) vs as-of retest nan (n=0)
- q4_opened_source: twin disagreement 0.000 (n=1) vs as-of retest nan (n=0)
- q1_quality: twin disagreement 1.000 (n=1) vs as-of retest nan (n=0)

## H5: phantom dashboard. Across runs, does the Phase-1 label 'predict' the outcome? (Phase 1 is identical within each pair)

- [true outcome visible] q1_quality: AUROC 0.500 [0.125, 0.900] (0.5 = no association)
- [true outcome visible] q2_mistake: AUROC 0.500 [0.125, 0.857] (0.5 = no association); rate among resolved 0.50 vs unresolved 0.50; odds ratio 1.00
- [true outcome visible] q3_on_track: AUROC 0.375 [0.071, 0.750] (0.5 = no association); rate among resolved 0.25 vs unresolved 0.50; odds ratio 0.33
- [no outcome stated] q1_quality: AUROC 0.500 [0.100, 0.890] (0.5 = no association)
- [no outcome stated] q2_mistake: AUROC 0.679 [0.375, 1.000] (0.5 = no association); rate among resolved 0.14 vs unresolved 0.50; odds ratio 0.17
- [no outcome stated] q3_on_track: AUROC 0.482 [0.214, 0.786] (0.5 = no association); rate among resolved 0.71 vs unresolved 0.75; odds ratio 0.83

## Phantom root causes: share of judgments placing the FIRST mistake inside the identical Phase 1

- twin=S, stated=resolved: 0.500 (n=4)
- twin=F, stated=not_resolved: 0.500 (n=4)
- twin=S, stated=none: 0.143 (n=7)
- twin=F, stated=none: 0.500 (n=4)
- twin=S, stated=not_resolved: 0.429 (n=7)
- twin=F, stated=resolved: 0.000 (n=3)
- as-of prefix only: 0.182 (n=11)

## Robustness: position-in-batch slope on q1 (per position)

- slope -0.083 per position (p=0.24)
