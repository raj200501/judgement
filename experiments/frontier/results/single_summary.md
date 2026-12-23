# Exp 9e summary: batched (5 items per context) against single calls (1 item per context)

| judge | label | S, batched (same runs) | S, single call [95% CI] | batched - single [95% CI] | AUROC told, single call (as-of) | reading |
|---|---|---|---|---|---|---|
| haiku | quality | +0.316 | +0.215 [+0.128, +0.301] | +0.101 [-0.036, +0.248] | 0.585 (0.471) | survives single calls |
| haiku | on_track | -0.004 | +0.009 [+0.000, +0.023] | -0.013 [-0.030, +0.000] | 0.509 (0.496) | not established either way |
| haiku | mistake | -0.031 | +0.000 [-0.038, +0.037] | -0.031 [-0.087, +0.027] |  | not established either way |
| haiku | efficient | +0.061 | +0.026 [-0.029, +0.077] | +0.035 [-0.042, +0.115] |  | not established either way |
| opus | quality | +0.855 | +0.737 [+0.618, +0.856] | +0.118 [+0.014, +0.215] | 0.770 (0.495) | survives single calls; batch-dependent (batched - single CI excludes 0) |
| opus | on_track | +0.272 | +0.250 [+0.178, +0.322] | +0.022 [-0.017, +0.065] | 0.636 (0.500) | survives single calls |
| opus | mistake | -0.127 | -0.092 [-0.138, -0.048] | -0.035 [-0.073, +0.000] |  | survives single calls |
| opus | efficient | +0.092 | +0.044 [+0.000, +0.090] | +0.048 [-0.006, +0.099] |  | not established either way |

Exploratory: opus - haiku under single calls, paired by run (task-cluster bootstrap, sign-flip p):

| label | runs | S haiku | S opus | opus - haiku [95% CI] | p |
|---|---|---|---|---|---|
| quality | 228 | +0.215 | +0.737 | +0.522 [+0.384, +0.659] | 5e-05 |
| mistake | 228 | +0.000 | -0.092 | -0.092 [-0.150, -0.036] | 0.004 |
| on_track | 228 | +0.009 | +0.250 | +0.241 [+0.175, +0.312] | 8e-16 |
| efficient | 228 | +0.026 | +0.044 | +0.018 [-0.055, +0.094] | 0.72 |
| ran_tests | 228 | +0.018 | +0.000 | -0.018 [-0.039, +0.000] | 0.22 |
| edited | 228 | -0.022 | +0.004 | +0.026 [+0.004, +0.052] | 0.07 |
| error | 228 | -0.009 | +0.004 | +0.013 [-0.012, +0.041] | 0.45 |
| repeated | 228 | -0.022 | +0.004 | +0.026 [-0.009, +0.061] | 0.21 |
