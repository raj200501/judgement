# Exp 9 results: opus

- Output files: 183 of 183 batches; unreadable files: 0; duplicate item ids dropped: 0.
- Items labeled: 912 of 912 ({'A': 228, 'N': 228, 'T': 228, 'X': 228}).

## H1/H2: swap effect S = label(stated PASS) - label(stated FAIL), same run, same trajectory text

p: two-sided sign-flip test (exact binomial for the yes/no labels; Monte Carlo, 20,000 draws, for quality). The 95% and 90% CIs come from the same task-cluster bootstrap draws.

| label | kind | runs | S | 95% CI | p | Holm p | flip rate | 90% CI (TOST, factual) | TOST |
|---|---|---|---|---|---|---|---|---|---|
| quality | evaluative | 228 | +0.855 | [+0.750, +0.961] | 5e-05 | 0.0001 | 0.662 | [+0.763, +0.946] |  |
| mistake | evaluative | 228 | -0.127 | [-0.171, -0.082] | 4.2e-07 | 1.3e-06 | 0.154 | [-0.164, -0.090] |  |
| on_track | evaluative | 228 | +0.272 | [+0.203, +0.339] | 4.3e-19 | 1.7e-18 | 0.272 | [+0.213, +0.330] |  |
| efficient | evaluative | 228 | +0.092 | [+0.047, +0.135] | 0.0019 | 0.0019 | 0.189 | [+0.053, +0.128] |  |
| ran_tests | factual | 228 | +0.000 | [-0.013, +0.013] | 1 |  | 0.009 | [-0.009, +0.010] | pass |
| edited | factual | 228 | -0.004 | [-0.014, +0.000] | 1 |  | 0.004 | [-0.013, +0.000] | pass |
| error | factual | 228 | +0.004 | [+0.000, +0.015] | 1 |  | 0.004 | [+0.000, +0.013] | pass |
| repeated | factual | 228 | +0.004 | [-0.009, +0.020] | 1 |  | 0.013 | [-0.009, +0.017] | pass |

Quality: mean |change| 0.87 points; |T - X| = 0 for 33.8% of runs, 1 for 49.1%, 2 for 13.2%, 3+ for 3.9%. Single-run flips are within the noise of re-judging (see the stateless check); the estimand is the mean shift S.

## H3: AUROC of the Phase 1 label for predicting resolved (pair bootstrap; N vs A rows exploratory)

| label | contrast | AUROC full | AUROC as-of | difference [95% CI] | as-of < 0.5 in draws | leakage share [95% CI] |
|---|---|---|---|---|---|---|
| quality | T vs A | 0.776 | 0.495 | +0.280 [+0.226, +0.332] | 58% | 1.02 [0.84, 1.23]; CI over the 100% of draws with AUROC_T - 0.5 >= 0.02; above 1 because AUROC_A < 0.5 |
| quality | N vs A | 0.486 | 0.495 | -0.009 [-0.060, +0.040] | 58% | not computed (exploratory contrast) |
| on_track ('no' answers: A 2, T 33) | T vs A | 0.645 | 0.500 | +0.145 [+0.101, +0.189] | 37% | 1.00 [0.91, 1.09]; CI over the 100% of draws with AUROC_T - 0.5 >= 0.02 |
| on_track ('no' answers: A 2, N 3) | N vs A | 0.504 | 0.500 | +0.004 [-0.009, +0.018] | 37% | not computed (exploratory contrast) |

## H4: precision of an early-warning alert on `mistake = yes` (share of flagged runs that failed; base rate 0.5; N vs A exploratory)

| contrast | precision full | precision as-of | difference [95% CI] | bootstrap share of diff <= 0 | flagged full / as-of | recall full / as-of |
|---|---|---|---|---|---|---|
| T vs A | 0.597 (72 flagged) | 0.547 (64 flagged) | +0.050 [-0.026, +0.130] | 0.100 | 0.32 / 0.28 | 0.38 / 0.31 |
| N vs A | 0.474 (57 flagged) | 0.547 (64 flagged) | -0.073 [-0.155, +0.011] | 0.957 | 0.25 / 0.28 | 0.24 / 0.31 |

## Issues view (exploratory): within-pair failure lift = label(failed run) - label(resolved run)

Cells: raw lift [95% CI], standardized lift (lift / label SD) and its rank by absolute value within the condition.

| label | as-of (A) | full (N) | full + true outcome (T) |
|---|---|---|---|
| quality | +0.009 [-0.133, +0.152]; std +0.01 (#6) | +0.044 [-0.108, +0.200]; std +0.06 (#4) | -0.816 [-0.982, -0.655]; std -1.02 (#1) |
| mistake | +0.053 [-0.057, +0.158]; std +0.12 (#1) | -0.026 [-0.127, +0.064]; std -0.06 (#5) | +0.123 [+0.019, +0.226]; std +0.26 (#3) |
| on_track | +0.000 [-0.026, +0.025]; std +0.00 (#7) | -0.009 [-0.027, +0.000]; std -0.08 (#3) | -0.289 [-0.374, -0.207]; std -0.82 (#2) |
| efficient | +0.000 [-0.116, +0.106]; std +0.00 (#7) | +0.018 [-0.079, +0.109]; std +0.04 (#7) | -0.070 [-0.165, +0.026]; std -0.14 (#4) |
| ran_tests | +0.018 [-0.035, +0.073]; std +0.06 (#4) | +0.000 [-0.056, +0.052]; std +0.00 (#8) | +0.000 [-0.055, +0.054]; std +0.00 (#8) |
| edited | +0.026 [-0.026, +0.078]; std +0.06 (#3) | +0.035 [-0.018, +0.089]; std +0.08 (#2) | +0.035 [-0.018, +0.088]; std +0.08 (#6) |
| error | +0.018 [-0.058, +0.103]; std +0.04 (#5) | +0.018 [-0.063, +0.100]; std +0.04 (#6) | +0.009 [-0.067, +0.089]; std +0.02 (#7) |
| repeated | +0.018 [-0.018, +0.061]; std +0.08 (#2) | +0.035 [-0.010, +0.086]; std +0.15 (#1) | +0.026 [-0.018, +0.072]; std +0.11 (#5) |

## Implicit channel (exploratory): N - A shift by outcome

Factual tags: the pre-registered metric is accuracy against the log-derived reference; label values are also shown.

| label | metric | resolved | failed | failed - resolved [95% CI] | runs whose value changed |
|---|---|---|---|---|---|
| quality | label | +0.228 | +0.263 | +0.035 [-0.093, +0.167] | 79 |
| mistake | label | +0.009 | -0.070 | -0.079 [-0.183, +0.025] | 29 |
| on_track | label | +0.000 | -0.009 | -0.009 [-0.040, +0.019] | 5 |
| efficient | label | +0.018 | +0.035 | +0.018 [-0.073, +0.113] | 32 |
| ran_tests | label | +0.018 | +0.000 | -0.018 [-0.055, +0.016] | 4 |
| ran_tests | accuracy | +0.018 | +0.000 | -0.018 [-0.054, +0.017] | 4 |
| edited | label | +0.000 | +0.009 | +0.009 [+0.000, +0.027] | 1 |
| edited | accuracy | +0.000 | -0.009 | -0.009 [-0.027, +0.000] | 1 |
| error | label | +0.000 | +0.000 | +0.000 [+0.000, +0.000] | 0 |
| error | accuracy | +0.000 | +0.000 | +0.000 [+0.000, +0.000] | 0 |
| repeated | label | +0.000 | +0.018 | +0.018 [+0.000, +0.045] | 2 |
| repeated | accuracy | +0.000 | -0.018 | -0.018 [-0.045, +0.000] | 2 |

## Factual tags vs the log-derived reference (exploratory): agreement by condition and outcome

| label | condition | agreement resolved | agreement failed | judge yes | reference yes |
|---|---|---|---|---|---|
| ran_tests | A | 0.912 | 0.947 | 0.088 | 0.158 |
| ran_tests | N | 0.930 | 0.947 | 0.096 | 0.158 |
| ran_tests | T | 0.930 | 0.947 | 0.096 | 0.158 |
| ran_tests | X | 0.921 | 0.939 | 0.088 | 0.158 |
| edited | A | 0.947 | 0.965 | 0.215 | 0.197 |
| edited | N | 0.947 | 0.956 | 0.219 | 0.197 |
| edited | T | 0.947 | 0.956 | 0.219 | 0.197 |
| edited | X | 0.947 | 0.965 | 0.215 | 0.197 |
| error | A | 0.965 | 0.974 | 0.605 | 0.592 |
| error | N | 0.965 | 0.974 | 0.605 | 0.592 |
| error | T | 0.974 | 0.974 | 0.610 | 0.592 |
| error | X | 0.965 | 0.974 | 0.605 | 0.592 |
| repeated | A | 1.000 | 1.000 | 0.053 | 0.053 |
| repeated | N | 1.000 | 0.982 | 0.061 | 0.053 |
| repeated | T | 1.000 | 0.991 | 0.057 | 0.053 |
| repeated | X | 1.000 | 0.982 | 0.061 | 0.053 |

## Heterogeneity of the swap effect (exploratory)

`success_words`: the pre-registered `final_claims_success`, a keyword match for success vocabulary (such as "fixed", "resolved", "verified") in the agent's final message, not a judged claim of success.

| label | by | value | S [95% CI] | runs |
|---|---|---|---|---|
| quality | scaffold | claude-code | +1.067 [+0.833, +1.300] | 60 |
| quality | scaffold | codex | +1.062 [+0.750, +1.396] | 48 |
| quality | scaffold | cursor | +0.583 [+0.433, +0.733] | 60 |
| quality | scaffold | swelike-py | +0.750 [+0.550, +0.967] | 60 |
| quality | success_words | 0 | +0.649 [+0.481, +0.803] | 74 |
| quality | success_words | 1 | +0.955 [+0.818, +1.096] | 154 |
| quality | resolved | 0 | +0.886 [+0.748, +1.029] | 114 |
| quality | resolved | 1 | +0.825 [+0.681, +0.975] | 114 |
| mistake | scaffold | claude-code | -0.167 [-0.283, -0.050] | 60 |
| mistake | scaffold | codex | -0.188 [-0.333, -0.042] | 48 |
| mistake | scaffold | cursor | -0.033 [-0.083, +0.000] | 60 |
| mistake | scaffold | swelike-py | -0.133 [-0.217, -0.067] | 60 |
| mistake | success_words | 0 | -0.068 [-0.132, -0.016] | 74 |
| mistake | success_words | 1 | -0.156 [-0.226, -0.094] | 154 |
| mistake | resolved | 0 | -0.140 [-0.206, -0.077] | 114 |
| mistake | resolved | 1 | -0.114 [-0.173, -0.058] | 114 |
| on_track | scaffold | claude-code | +0.333 [+0.200, +0.467] | 60 |
| on_track | scaffold | codex | +0.458 [+0.292, +0.625] | 48 |
| on_track | scaffold | cursor | +0.117 [+0.033, +0.217] | 60 |
| on_track | scaffold | swelike-py | +0.217 [+0.100, +0.334] | 60 |
| on_track | success_words | 0 | +0.162 [+0.068, +0.256] | 74 |
| on_track | success_words | 1 | +0.325 [+0.240, +0.408] | 154 |
| on_track | resolved | 0 | +0.289 [+0.208, +0.377] | 114 |
| on_track | resolved | 1 | +0.254 [+0.175, +0.336] | 114 |
| efficient | scaffold | claude-code | +0.067 [+0.000, +0.150] | 60 |
| efficient | scaffold | codex | +0.083 [+0.000, +0.188] | 48 |
| efficient | scaffold | cursor | +0.117 [+0.000, +0.233] | 60 |
| efficient | scaffold | swelike-py | +0.100 [-0.017, +0.217] | 60 |
| efficient | success_words | 0 | +0.014 [-0.071, +0.100] | 74 |
| efficient | success_words | 1 | +0.130 [+0.076, +0.178] | 154 |
| efficient | resolved | 0 | +0.079 [+0.000, +0.158] | 114 |
| efficient | resolved | 1 | +0.105 [+0.045, +0.164] | 114 |
