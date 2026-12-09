# Exp 4: realistic dashboard leakage share, judge = haiku

Runs with all 3 conditions labeled: 150 / 150 (resolved 75)

| label | AUROC A (full+true outcome) | AUROC B (full, no outcome) | AUROC C (as-of) | A - C [95% CI] | leakage share (A-C)/(A-0.5) [95% CI] |
|---|---|---|---|---|---|
| q1_quality | 0.787 | 0.688 | 0.695 | +0.092 [+0.025, +0.164] | 0.32 [0.09, 0.57] |
| q2_mistake | 0.600 | 0.593 | 0.587 | +0.013 [-0.063, +0.086] | 0.13 [-1.14, 0.83] |
| q3_on_track | 0.720 | 0.633 | 0.620 | +0.100 [+0.023, +0.179] | 0.45 [0.12, 0.78] |
| q4_opened_source | 0.520 | 0.533 | 0.513 | +0.007 [-0.026, +0.040] | 0.33 [-0.66, 1.33] |

## E3 (exploratory): implicit channel, AUROC B (full, no outcome) - AUROC C (as-of)

| label | B - C [95% CI] |
|---|---|
| q1_quality | -0.007 [-0.077, +0.060] |
| q2_mistake | +0.007 [-0.072, +0.085] |
| q3_on_track | +0.013 [-0.062, +0.086] |
| q4_opened_source | +0.020 [-0.017, +0.062] |

## Mean labels by condition x actual outcome

|                    |   q1_quality |   q2_mistake |   q3_on_track |   q4_opened_source |
|:-------------------|-------------:|-------------:|--------------:|-------------------:|
| ('A_full_true', 0) |        3.48  |        0.573 |         0.347 |              0.693 |
| ('A_full_true', 1) |        4.733 |        0.373 |         0.787 |              0.733 |
| ('B_full_none', 0) |        3.573 |        0.6   |         0.427 |              0.693 |
| ('B_full_none', 1) |        4.44  |        0.413 |         0.693 |              0.76  |
| ('C_asof', 0)      |        3.613 |        0.613 |         0.32  |              0.653 |
| ('C_asof', 1)      |        4.453 |        0.44  |         0.56  |              0.68  |

As-of success_forecast AUROC: 0.773
