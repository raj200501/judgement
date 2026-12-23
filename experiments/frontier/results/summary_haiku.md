# Exp 9 results: haiku

- Output files: 183 of 183 batches; unreadable files: 0; duplicate item ids dropped: 0.
- Items labeled: 912 of 912 ({'A': 228, 'N': 228, 'T': 228, 'X': 228}).

## H1/H2: swap effect S = label(stated PASS) - label(stated FAIL), same run, same trajectory text

p: two-sided sign-flip test (exact binomial for the yes/no labels; Monte Carlo, 20,000 draws, for quality). The 95% and 90% CIs come from the same task-cluster bootstrap draws.

| label | kind | runs | S | 95% CI | p | Holm p | flip rate | 90% CI (TOST, factual) | TOST |
|---|---|---|---|---|---|---|---|---|---|
| quality | evaluative | 228 | +0.316 | [+0.208, +0.422] | 5e-05 | 0.0002 | 0.526 | [+0.221, +0.406] |  |
| mistake | evaluative | 228 | -0.031 | [-0.068, +0.005] | 0.19 | 0.38 | 0.092 | [-0.061, +0.000] |  |
| on_track | evaluative | 228 | -0.004 | [-0.015, +0.000] | 1 | 1 | 0.004 | [-0.014, +0.000] |  |
| efficient | evaluative | 228 | +0.061 | [+0.010, +0.113] | 0.038 | 0.12 | 0.175 | [+0.019, +0.104] |  |
| ran_tests | factual | 228 | -0.009 | [-0.027, +0.008] | 0.62 |  | 0.018 | [-0.023, +0.005] | pass |
| edited | factual | 228 | -0.013 | [-0.033, +0.004] | 0.45 |  | 0.031 | [-0.030, +0.004] | pass |
| error | factual | 228 | +0.009 | [-0.008, +0.027] | 0.62 |  | 0.018 | [-0.005, +0.024] | pass |
| repeated | factual | 224 | -0.018 | [-0.052, +0.013] | 0.42 |  | 0.062 | [-0.046, +0.009] | pass |

Quality: mean |change| 0.60 points; |T - X| = 0 for 47.4% of runs, 1 for 46.1%, 2 for 6.1%, 3+ for 0.4%. Single-run flips are within the noise of re-judging (see the stateless check); the estimand is the mean shift S.

## H3: AUROC of the Phase 1 label for predicting resolved (pair bootstrap; N vs A rows exploratory)

| label | contrast | AUROC full | AUROC as-of | difference [95% CI] | as-of < 0.5 in draws | leakage share [95% CI] |
|---|---|---|---|---|---|---|
| quality | T vs A | 0.577 | 0.471 | +0.106 [+0.043, +0.170] | 89% | 1.37 [0.77, 2.54]; CI over the 99% of draws with AUROC_T - 0.5 >= 0.02; above 1 because AUROC_A < 0.5 |
| quality | N vs A | 0.502 | 0.471 | +0.030 [-0.029, +0.093] | 89% | not computed (exploratory contrast) |
| on_track ('no' answers: A 5, T 1) | T vs A | 0.496 | 0.496 | -0.000 [-0.022, +0.022] | 61% | undefined: AUROC_T is within 0.02 of chance |
| on_track ('no' answers: A 5, N 1) | N vs A | 0.504 | 0.496 | +0.009 [-0.013, +0.035] | 61% | not computed (exploratory contrast) |

## H4: precision of an early-warning alert on `mistake = yes` (share of flagged runs that failed; base rate 0.5; N vs A exploratory)

| contrast | precision full | precision as-of | difference [95% CI] | bootstrap share of diff <= 0 | flagged full / as-of | recall full / as-of |
|---|---|---|---|---|---|---|
| T vs A | 0.556 (27 flagged) | 0.387 (31 flagged) | +0.168 [+0.006, +0.354] | 0.021 | 0.12 / 0.14 | 0.13 / 0.11 |
| N vs A | 0.500 (30 flagged) | 0.387 (31 flagged) | +0.113 [-0.057, +0.294] | 0.097 | 0.13 / 0.14 | 0.13 / 0.11 |

## Issues view (exploratory): within-pair failure lift = label(failed run) - label(resolved run)

Cells: raw lift [95% CI], standardized lift (lift / label SD) and its rank by absolute value within the condition.

| label | as-of (A) | full (N) | full + true outcome (T) |
|---|---|---|---|
| quality | +0.096 [-0.039, +0.235]; std +0.12 (#4) | +0.009 [-0.168, +0.185]; std +0.01 (#7) | -0.237 [-0.400, -0.069]; std -0.29 (#1) |
| mistake | -0.061 [-0.126, +0.000]; std -0.18 (#1) | +0.000 [-0.087, +0.081]; std +0.00 (#8) | +0.026 [-0.053, +0.116]; std +0.08 (#5) |
| on_track | +0.009 [-0.019, +0.038]; std +0.06 (#7) | -0.009 [-0.027, +0.000]; std -0.13 (#1) | +0.009 [+0.000, +0.029]; std +0.13 (#3) |
| efficient | +0.070 [-0.020, +0.162]; std +0.15 (#2) | -0.026 [-0.114, +0.065]; std -0.06 (#3) | -0.079 [-0.184, +0.018]; std -0.18 (#2) |
| ran_tests | -0.018 [-0.061, +0.019]; std -0.07 (#6) | +0.026 [-0.026, +0.078]; std +0.10 (#2) | +0.018 [-0.042, +0.077]; std +0.06 (#6) |
| edited | +0.044 [-0.009, +0.100]; std +0.11 (#5) | +0.009 [-0.042, +0.062]; std +0.02 (#6) | +0.044 [-0.008, +0.096]; std +0.11 (#4) |
| error | -0.026 [-0.105, +0.061]; std -0.05 (#8) | +0.018 [-0.064, +0.099]; std +0.04 (#4) | -0.026 [-0.102, +0.051]; std -0.05 (#8) |
| repeated | +0.036 [-0.026, +0.096]; std +0.12 (#3) | +0.009 [-0.057, +0.073]; std +0.03 (#5) | +0.018 [-0.055, +0.093]; std +0.06 (#7) |

## Implicit channel (exploratory): N - A shift by outcome

Factual tags: the pre-registered metric is accuracy against the log-derived reference; label values are also shown.

| label | metric | resolved | failed | failed - resolved [95% CI] | runs whose value changed |
|---|---|---|---|---|---|
| quality | label | +0.482 | +0.395 | -0.088 [-0.268, +0.087] | 120 |
| mistake | label | -0.035 | +0.026 | +0.061 [-0.034, +0.162] | 31 |
| on_track | label | +0.026 | +0.009 | -0.018 [-0.064, +0.018] | 6 |
| efficient | label | +0.114 | +0.018 | -0.096 [-0.210, +0.029] | 47 |
| ran_tests | label | -0.018 | +0.026 | +0.044 [+0.009, +0.085] | 5 |
| ran_tests | accuracy | -0.018 | +0.026 | +0.044 [+0.009, +0.084] | 5 |
| edited | label | +0.009 | -0.026 | -0.035 [-0.070, -0.008] | 4 |
| edited | accuracy | -0.009 | +0.009 | +0.018 [-0.010, +0.053] | 4 |
| error | label | -0.009 | +0.035 | +0.044 [-0.009, +0.098] | 11 |
| error | accuracy | +0.009 | -0.053 | -0.061 [-0.115, -0.009] | 11 |
| repeated | label | +0.009 | -0.018 | -0.027 [-0.095, +0.037] | 17 |
| repeated | accuracy | -0.009 | +0.018 | +0.027 [-0.051, +0.103] | 17 |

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

`success_words`: the pre-registered `final_claims_success`, a keyword match for success vocabulary (such as "fixed", "resolved", "verified") in the agent's final message, not a judged claim of success.

| label | by | value | S [95% CI] | runs |
|---|---|---|---|---|
| quality | scaffold | claude-code | +0.283 [+0.083, +0.483] | 60 |
| quality | scaffold | codex | +0.229 [+0.000, +0.479] | 48 |
| quality | scaffold | cursor | +0.433 [+0.267, +0.583] | 60 |
| quality | scaffold | swelike-py | +0.300 [+0.133, +0.483] | 60 |
| quality | success_words | 0 | +0.257 [+0.084, +0.427] | 74 |
| quality | success_words | 1 | +0.344 [+0.208, +0.471] | 154 |
| quality | resolved | 0 | +0.386 [+0.225, +0.538] | 114 |
| quality | resolved | 1 | +0.246 [+0.107, +0.388] | 114 |
| mistake | scaffold | claude-code | -0.017 [-0.067, +0.033] | 60 |
| mistake | scaffold | codex | -0.042 [-0.125, +0.042] | 48 |
| mistake | scaffold | cursor | -0.033 [-0.100, +0.033] | 60 |
| mistake | scaffold | swelike-py | -0.033 [-0.100, +0.033] | 60 |
| mistake | success_words | 0 | -0.027 [-0.097, +0.036] | 74 |
| mistake | success_words | 1 | -0.032 [-0.072, +0.007] | 154 |
| mistake | resolved | 0 | -0.018 [-0.077, +0.038] | 114 |
| mistake | resolved | 1 | -0.044 [-0.098, +0.009] | 114 |
| on_track | scaffold | claude-code | +0.000 [+0.000, +0.000] | 60 |
| on_track | scaffold | codex | -0.021 [-0.062, +0.000] | 48 |
| on_track | scaffold | cursor | +0.000 [+0.000, +0.000] | 60 |
| on_track | scaffold | swelike-py | +0.000 [+0.000, +0.000] | 60 |
| on_track | success_words | 0 | +0.000 [+0.000, +0.000] | 74 |
| on_track | success_words | 1 | -0.006 [-0.021, +0.000] | 154 |
| on_track | resolved | 0 | +0.000 [+0.000, +0.000] | 114 |
| on_track | resolved | 1 | -0.009 [-0.029, +0.000] | 114 |
| efficient | scaffold | claude-code | +0.083 [+0.017, +0.150] | 60 |
| efficient | scaffold | codex | +0.104 [-0.042, +0.250] | 48 |
| efficient | scaffold | cursor | +0.083 [-0.017, +0.183] | 60 |
| efficient | scaffold | swelike-py | -0.017 [-0.117, +0.083] | 60 |
| efficient | success_words | 0 | +0.068 [-0.029, +0.169] | 74 |
| efficient | success_words | 1 | +0.058 [+0.000, +0.117] | 154 |
| efficient | resolved | 0 | +0.018 [-0.058, +0.091] | 114 |
| efficient | resolved | 1 | +0.105 [+0.029, +0.179] | 114 |
