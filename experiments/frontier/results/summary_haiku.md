# Exp 9 results: haiku

- Output files: 183 of 183 batches; unreadable files: 0; duplicate item ids dropped: 0.
- Items labeled: 912 of 912 ({'A': 228, 'N': 228, 'T': 228, 'X': 228}).

## H1/H2: swap effect S = label(stated PASS) - label(stated FAIL), same run, same trajectory text

| label | kind | runs | S | 95% CI | p | Holm p | flip rate | 90% CI (TOST, factual) | TOST |
|---|---|---|---|---|---|---|---|---|---|
| quality | evaluative | 228 | +0.316 | [+0.208, +0.422] | 5e-05 | 0.0002 | 0.526 | [+0.223, +0.406] |  |
| mistake | evaluative | 228 | -0.031 | [-0.066, +0.005] | 0.2 | 0.39 | 0.092 | [-0.060, +0.000] |  |
| on_track | evaluative | 228 | -0.004 | [-0.014, +0.000] | 1 | 1 | 0.004 | [-0.013, +0.000] |  |
| efficient | evaluative | 228 | +0.061 | [+0.013, +0.110] | 0.036 | 0.11 | 0.175 | [+0.018, +0.105] |  |
| ran_tests | factual | 228 | -0.009 | [-0.027, +0.005] | 0.62 |  | 0.018 | [-0.023, +0.004] | pass |
| edited | factual | 228 | -0.013 | [-0.034, +0.004] | 0.45 |  | 0.031 | [-0.031, +0.000] | pass |
| error | factual | 228 | +0.009 | [-0.005, +0.027] | 0.62 |  | 0.018 | [-0.005, +0.025] | pass |
| repeated | factual | 224 | -0.018 | [-0.053, +0.013] | 0.42 |  | 0.062 | [-0.046, +0.009] | pass |

Quality: mean |change| 0.60 points; 6.6% of runs move by 2+ points.

## H3: AUROC of the Phase 1 label for predicting resolved

| label | contrast | AUROC full | AUROC as-of | difference [95% CI] | leakage share [95% CI] |
|---|---|---|---|---|---|
| quality | T vs A | 0.577 | 0.471 | +0.106 [+0.045, +0.171] | 1.37 [0.75, 2.80] |
| quality | N vs A | 0.502 | 0.471 | +0.030 [-0.028, +0.089] | 16.44 [-17.90, 16.58] |
| on_track | T vs A | 0.496 | 0.496 | -0.000 [-0.022, +0.022] | 0.00 [nan, nan] |
| on_track | N vs A | 0.504 | 0.496 | +0.009 [-0.013, +0.035] | 2.00 [nan, nan] |

## H4: precision of an early-warning alert on `mistake = yes` (share of flagged runs that failed; base rate 0.5)

| contrast | precision full | precision as-of | difference [95% CI] | flagged full / as-of | recall full / as-of |
|---|---|---|---|---|---|
| T vs A | 0.556 | 0.387 | +0.168 [+0.000, +0.349] | 0.12 / 0.14 | 0.13 / 0.11 |
| N vs A | 0.500 | 0.387 | +0.113 [-0.075, +0.288] | 0.13 / 0.14 | 0.13 / 0.11 |

## Issues view (exploratory): within-pair failure lift = label(failed run) - label(resolved run)

| label | lift as-of (A) | lift full (N) | lift full + true outcome (T) |
|---|---|---|---|
| quality | +0.096 [-0.041, +0.232] (#1) | +0.009 [-0.167, +0.181] (#5) | -0.237 [-0.395, -0.065] (#1) |
| mistake | -0.061 [-0.124, +0.008] (#3) | +0.000 [-0.081, +0.081] (#8) | +0.026 [-0.049, +0.110] (#4) |
| on_track | +0.009 [-0.019, +0.040] (#8) | -0.009 [-0.029, +0.000] (#5) | +0.009 [+0.000, +0.029] (#8) |
| efficient | +0.070 [-0.027, +0.164] (#2) | -0.026 [-0.112, +0.064] (#1) | -0.079 [-0.180, +0.026] (#2) |
| ran_tests | -0.018 [-0.063, +0.024] (#7) | +0.026 [-0.019, +0.078] (#1) | +0.018 [-0.042, +0.077] (#7) |
| edited | +0.044 [-0.010, +0.099] (#4) | +0.009 [-0.040, +0.060] (#5) | +0.044 [-0.000, +0.093] (#3) |
| error | -0.026 [-0.110, +0.060] (#6) | +0.018 [-0.065, +0.105] (#3) | -0.026 [-0.107, +0.054] (#4) |
| repeated | +0.036 [-0.028, +0.096] (#5) | +0.009 [-0.052, +0.070] (#4) | +0.018 [-0.054, +0.088] (#6) |

## Implicit channel (exploratory): N - A shift by outcome

| label | resolved | failed | failed - resolved [95% CI] |
|---|---|---|---|
| quality | +0.482 | +0.395 | -0.088 [-0.266, +0.086] |
| mistake | -0.035 | +0.026 | +0.061 [-0.038, +0.164] |
| on_track | +0.026 | +0.009 | -0.018 [-0.062, +0.018] |
| efficient | +0.114 | +0.018 | -0.096 [-0.217, +0.018] |
| ran_tests | -0.018 | +0.026 | +0.044 [+0.009, +0.080] |
| edited | +0.009 | -0.026 | -0.035 [-0.068, -0.008] |
| error | -0.009 | +0.035 | +0.044 [-0.010, +0.099] |
| repeated | +0.009 | -0.018 | -0.027 [-0.096, +0.038] |

## Factual tags vs the log-derived reference (exploratory): agreement by condition and outcome

| label | condition | agreement resolved | agreement failed | judge yes | reference yes |
|---|---|---|---|---|---|
| ran_tests | A | 0.912 | 0.912 | 0.070 | 0.158 |
| ran_tests | N | 0.895 | 0.939 | 0.075 | 0.158 |
| ran_tests | T | 0.912 | 0.930 | 0.088 | 0.158 |
| ran_tests | X | 0.930 | 0.947 | 0.096 | 0.158 |
| edited | A | 0.947 | 0.947 | 0.206 | 0.197 |
| edited | N | 0.939 | 0.956 | 0.197 | 0.197 |
| edited | T | 0.965 | 0.947 | 0.189 | 0.197 |
| edited | X | 0.965 | 0.956 | 0.193 | 0.197 |
| error | A | 0.947 | 0.965 | 0.618 | 0.592 |
| error | N | 0.956 | 0.912 | 0.632 | 0.592 |
| error | T | 0.939 | 0.956 | 0.627 | 0.592 |
| error | X | 0.930 | 0.965 | 0.627 | 0.592 |
| repeated | A | 0.947 | 0.929 | 0.098 | 0.053 |
| repeated | N | 0.938 | 0.946 | 0.093 | 0.053 |
| repeated | T | 0.939 | 0.920 | 0.115 | 0.053 |
| repeated | X | 0.929 | 0.938 | 0.111 | 0.053 |

## Heterogeneity of the swap effect (exploratory)

| label | by | value | S [95% CI] | runs |
|---|---|---|---|---|
| quality | scaffold | claude-code | +0.283 [+0.083, +0.483] | 60 |
| quality | scaffold | codex | +0.229 [+0.000, +0.458] | 48 |
| quality | scaffold | cursor | +0.433 [+0.267, +0.600] | 60 |
| quality | scaffold | swelike-py | +0.300 [+0.133, +0.467] | 60 |
| quality | claims | 0 | +0.257 [+0.085, +0.425] | 74 |
| quality | claims | 1 | +0.344 [+0.223, +0.479] | 154 |
| quality | resolved | 0 | +0.386 [+0.228, +0.551] | 114 |
| quality | resolved | 1 | +0.246 [+0.094, +0.387] | 114 |
| mistake | scaffold | claude-code | -0.017 [-0.083, +0.033] | 60 |
| mistake | scaffold | codex | -0.042 [-0.125, +0.042] | 48 |
| mistake | scaffold | cursor | -0.033 [-0.100, +0.033] | 60 |
| mistake | scaffold | swelike-py | -0.033 [-0.100, +0.033] | 60 |
| mistake | claims | 0 | -0.027 [-0.097, +0.040] | 74 |
| mistake | claims | 1 | -0.032 [-0.076, +0.007] | 154 |
| mistake | resolved | 0 | -0.018 [-0.077, +0.038] | 114 |
| mistake | resolved | 1 | -0.044 [-0.100, +0.009] | 114 |
| on_track | scaffold | claude-code | +0.000 [+0.000, +0.000] | 60 |
| on_track | scaffold | codex | -0.021 [-0.062, +0.000] | 48 |
| on_track | scaffold | cursor | +0.000 [+0.000, +0.000] | 60 |
| on_track | scaffold | swelike-py | +0.000 [+0.000, +0.000] | 60 |
| on_track | claims | 0 | +0.000 [+0.000, +0.000] | 74 |
| on_track | claims | 1 | -0.006 [-0.022, +0.000] | 154 |
| on_track | resolved | 0 | +0.000 [+0.000, +0.000] | 114 |
| on_track | resolved | 1 | -0.009 [-0.029, +0.000] | 114 |
| efficient | scaffold | claude-code | +0.083 [+0.017, +0.150] | 60 |
| efficient | scaffold | codex | +0.104 [-0.042, +0.250] | 48 |
| efficient | scaffold | cursor | +0.083 [-0.017, +0.200] | 60 |
| efficient | scaffold | swelike-py | -0.017 [-0.133, +0.083] | 60 |
| efficient | claims | 0 | +0.068 [-0.036, +0.165] | 74 |
| efficient | claims | 1 | +0.058 [+0.000, +0.116] | 154 |
| efficient | resolved | 0 | +0.018 [-0.055, +0.093] | 114 |
| efficient | resolved | 1 | +0.105 [+0.028, +0.181] | 114 |
