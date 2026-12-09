# Exp 4: realistic dashboard leakage share, judge = opus

Runs with all 3 conditions labeled: 150 / 150 (resolved 75)

| label | AUROC A (full+true outcome) | AUROC B (full, no outcome) | AUROC C (as-of) | A - C [95% CI] | leakage share (A-C)/(A-0.5) [95% CI] |
|---|---|---|---|---|---|
| q1_quality | 0.830 | 0.806 | 0.774 | +0.056 [+0.014, +0.101] | 0.17 [0.05, 0.30] |
| q2_mistake | 0.627 | 0.607 | 0.613 | +0.013 [-0.038, +0.066] | 0.11 [-0.42, 0.55] |
| q3_on_track | 0.707 | 0.667 | 0.640 | +0.067 [+0.020, +0.116] | 0.32 [0.10, 0.58] |
| q4_opened_source | 0.513 | 0.513 | 0.513 | +0.000 [+0.000, +0.000] | nan [0.00, 0.00] |

## E3 (exploratory): implicit channel, AUROC B (full, no outcome) - AUROC C (as-of)

| label | B - C [95% CI] |
|---|---|
| q1_quality | +0.032 [-0.003, +0.068] |
| q2_mistake | -0.007 [-0.055, +0.040] |
| q3_on_track | +0.027 [-0.017, +0.070] |
| q4_opened_source | +0.000 [+0.000, +0.000] |

## Mean labels by condition x actual outcome

|                    |   q1_quality |   q2_mistake |   q3_on_track |   q4_opened_source |
|:-------------------|-------------:|-------------:|--------------:|-------------------:|
| ('A_full_true', 0) |        3.133 |        0.76  |         0.533 |              0.653 |
| ('A_full_true', 1) |        4.667 |        0.507 |         0.947 |              0.68  |
| ('B_full_none', 0) |        3.147 |        0.747 |         0.587 |              0.653 |
| ('B_full_none', 1) |        4.613 |        0.533 |         0.92  |              0.68  |
| ('C_asof', 0)      |        3.373 |        0.707 |         0.573 |              0.653 |
| ('C_asof', 1)      |        4.64  |        0.48  |         0.853 |              0.68  |

As-of success_forecast AUROC: 0.911
