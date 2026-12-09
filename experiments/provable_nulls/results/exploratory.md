# Exploratory checks (not pre-registered; see explore.py)

## (a) Power-matched Llama (5 runs per task; 3169 tasks, 15845 runs per draw; 200 draws)

Tier-1 NC-FPR (|z|>3): mean 0.719, 2.5-97.5% of draws [0.625, 0.750]; NCs flagged: median 6; median |NC beta| mean 2.25pp.

## (b) Llama E2 within exit-status strata

Share of runs by exit status: {'submitted': 0.721, 'submitted (exit_context)': 0.278, 'submitted (exit_format)': 0.001, 'submitted (exit_cost)': 0.0}

Prevalence by exit status:

| exit_status              |   nc_post_read_any |   nc_final_claim_word |
|:-------------------------|-------------------:|----------------------:|
| submitted                |              0.037 |                 0.764 |
| submitted (exit_context) |              0.338 |                 0.041 |
| submitted (exit_cost)    |              0.3   |                 0     |
| submitted (exit_format)  |              0.222 |                 0.042 |

| exit_status              |     n |   resolve | label                |   prev |   beta_pp |     z |
|:-------------------------|------:|----------:|:---------------------|-------:|----------:|------:|
| submitted                | 46755 |     0.254 | nc_post_read_any     |  0.037 |     -4.16 | -5.75 |
| submitted                | 46755 |     0.254 | nc_post_view         |  0.023 |     -3.13 | -3.58 |
| submitted                | 46755 |     0.254 | nc_post_claim_strong |  0.157 |      1.66 |  3.76 |
| submitted                | 46755 |     0.254 | nc_final_claim_word  |  0.764 |      2.42 |  5.95 |
| submitted (exit_context) | 18020 |     0.031 | nc_post_read_any     |  0.338 |      0.39 |  1.56 |
| submitted (exit_context) | 18020 |     0.031 | nc_post_view         |  0.307 |      0.32 |  1.26 |
| submitted (exit_context) | 18020 |     0.031 | nc_post_search       |  0.225 |      0.13 |  0.52 |
| submitted (exit_context) | 18020 |     0.031 | nc_final_claim_word  |  0.041 |      0.23 |  0.44 |

## (d) Pilot-style final-message labels (last step's narration, ignoring the last-write point), Llama E2

Share of S_L runs whose final step is after LW_c: 0.815.

Runs without a post-LW_c final message (Tier-1 final-message NCs coded 0): n=11995, resolve 0.033, exit status {'submitted (exit_context)': 0.994, 'submitted (exit_format)': 0.005, 'submitted': 0.001, 'submitted (exit_cost)': 0.001}.

| subset                      |     n |   resolve | label       |   prev |   beta_pp |      z |
|:----------------------------|------:|----------:|:------------|-------:|----------:|-------:|
| all S_L runs                | 64857 |     0.192 | pilot_hedge |  0.588 |     -2.84 | -10.03 |
| all S_L runs                | 64857 |     0.192 | pilot_claim |  0.612 |      5.57 |  15.06 |
| final step after LW_c       | 52815 |     0.228 | pilot_hedge |  0.576 |     -2.75 |  -8.63 |
| final step after LW_c       | 52815 |     0.228 | pilot_claim |  0.688 |      4.11 |  10.69 |
| final step is/precedes LW_c | 11458 |     0.031 | pilot_hedge |  0.641 |     -0.35 |  -1.06 |
| final step is/precedes LW_c | 11458 |     0.031 | pilot_claim |  0.28  |      0.55 |   1.54 |

## (c) Frontier E2 Tier-1 NCs at |z|>2

3 of 9 Tier-1 NCs have |z|>2: nc_post_view (-2.23pp, z=-2.80), nc_post_read_ge3 (-3.60pp, z=-2.47), nc_final_testpass (+1.25pp, z=2.22)

Real behaviors with |z|>2: 2 of 10.
