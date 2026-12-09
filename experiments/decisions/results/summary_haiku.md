# Exp 3: decision judges vs natural experiments, judge = haiku

Items judged: 300 / 300

**Headline statistics are in the "Corrected analysis" section at the end of this file** (leave-representative-out ground truth, depth split, matching weights, task-cluster bootstrap; see experiments/CORRECTIONS.md). The sections before it are the original outputs, kept for traceability. Note two things about them. They use all-runs ground truth, which includes the outcome of the run whose reasoning the judge read. And their chosen-minus-rejected lines are unweighted, while the natural-experiment effect next to them is precision-weighted.

## create_repro vs other (n=75)
- judge prefers create_repro: 0.387 [0.280, 0.493]
- mean score create_repro = 3.83, other = 4.04
- natural-experiment effect of create_repro vs other on resolve rate (these nodes): -0.0308 [-0.0890, +0.0166]
- realized success of judge-chosen minus judge-rejected branch: -0.0042 [-0.0366, +0.0282]

## create_repro vs search (n=75)
- judge prefers create_repro: 0.133 [0.067, 0.213]
- mean score create_repro = 3.80, search = 4.83
- natural-experiment effect of create_repro vs search on resolve rate (these nodes): -0.1049 [-0.1588, -0.0551]
- realized success of judge-chosen minus judge-rejected branch: +0.0773 [+0.0407, +0.1189]

## navigate vs search (n=75)
- judge prefers navigate: 0.493 [0.387, 0.600]
- mean score navigate = 4.33, search = 4.63
- natural-experiment effect of navigate vs search on resolve rate (these nodes): +0.0201 [-0.0266, +0.0702]
- realized success of judge-chosen minus judge-rejected branch: +0.0429 [-0.0007, +0.0883]

## search vs shell_inspect (n=75)
- judge prefers search: 0.933 [0.867, 0.987]
- mean score search = 5.13, shell_inspect = 3.48
- natural-experiment effect of search vs shell_inspect on resolve rate (these nodes): -0.0154 [-0.0447, +0.0150]
- realized success of judge-chosen minus judge-rejected branch: -0.0068 [-0.0410, +0.0290]

## All nodes
- weighted corr(judge signed preference, realized success difference) = +0.200 [+0.099, +0.293]
- realized success, judge-chosen minus rejected branch: +0.0273 [+0.0082, +0.0465]

## D4: cross-fitted policies (held-out tasks)
- follow natural-experiment estimates: chosen-minus-rejected = +0.0196
- follow the judge: chosen-minus-rejected = +0.0273
- paired difference (NE - judge) = -0.0077 [-0.0342, +0.0177]


---------------------------------------------------------------------------------------------------------------

## Corrected analysis (headline statistics)

Requested by the methods red team (research/notes/redteam_methods.md 3.1-3.5; changes listed in experiments/CORRECTIONS.md). This section supersedes the sections above.

**Ground truth.** PRIMARY: leave-representative-out (LRO) branch success rates. Each option shows the reasoning of one representative run of its branch, and at depth > 0 the history's thoughts also come from branch A's representative. Each representative's own outcome is removed from its branch's rate (n - 1 runs per branch; every branch keeps at least 2). Otherwise the judge, reading that run's reasoning, can pick up the sampling noise of the ground truth (red-team 3.2). SECONDARY: the original all-runs rates. Representatives: reproduced build_decision_items.py selection (verified on all key fields). Branch success counts reproduce exactly from the run outcomes. The representatives are not outcome-selected: their success rate is 0.210 vs a mean branch rate of 0.203 over the 600 branches.

**One weighting throughout.** Precision weights w = 1/(1/n_A + 1/n_B) (with n - 1 under LRO), the weights the PREREG fixes for D3. They are applied to the natural-experiment (NE) effect, judge-chosen-minus-rejected and D3 alike. The original report mixed a precision-weighted NE effect with an unweighted chosen-minus-rejected (red-team 3.5). Unweighted chosen-minus-rejected is shown alongside, and the red-team report quotes that version. **CIs:** task-cluster bootstrap, 10,000 resamples of tasks (percentile), as pre-registered. Binomial p-values are exact and two-sided. Effects are in percentage points (pp) of resolve rate.

Data: 300/300 items judged (25 batch files, 0 unparseable; invalid better_option 0; confidence imputed 0, clipped 0; scores outside 1-7 0). Depth 0: 226 items; depth > 0: 74. Uninformative nodes (no success in either branch), which contribute exactly 0 to chosen-minus-rejected whatever the judge does: 55% with all-runs rates and 56% under LRO (all-runs by contrast: create_repro|other 80%, create_repro|search 52%, navigate|search 35%, search|shell_inspect 55%).

### Headline

- **D1 refuted** (the PREREG predicted > 50%). Judges prefer create_repro over search in 10/75 create_repro|search nodes (13.3%; exact binomial p = 5.2e-11); at depth 0, 10/74.
- **D2 refuted** (the PREREG predicted the judge's branch does worse). In create_repro|search, judge-chosen minus rejected (LRO) is +12.2 [+6.7, +18.0] pp weighted and +8.1 [+3.9, +12.5] pp unweighted. There, create_repro vs search is -11.5 [-17.3, -6.0] pp (NE effect, LRO, weighted).
- **All contrasts, judge-chosen minus rejected (LRO):** +4.1 [+1.4, +6.9] pp weighted; +2.3 [+0.2, +4.6] pp unweighted. By depth (weighted): depth 0 +4.6 [+1.5, +8.0], depth > 0 +1.8 [-2.7, +6.5]. With all-runs rates: +4.3 [+1.9, +6.8] weighted, +2.7 [+0.8, +4.7] unweighted.
- **D3 (weighted correlation of signed preference with the branch difference), LRO:** +0.159 [+0.047, +0.262] (n=300); depth 0 +0.218 [+0.088, +0.332] (n=226); depth > 0 -0.009 [-0.227, +0.196] (n=74). With all-runs rates: +0.200 [+0.093, +0.293] (n=300).
- **Option A is favored after a history splice (red-team 3.3).** Judges pick option A (the larger branch, and the history donor at depth > 0) in 113/226 = 50.0% of depth-0 items (p = 1) and 48/74 = 64.9% at depth > 0 (p = 0.014). Which class is option A is not balanced, and judges have strong class preferences, so these raw rates mix an A advantage with class composition. Holding the contrast fixed (linear probability model with contrast fixed effects, task-clustered), the class-balanced option-A rate is 48.7% [43.4%, 53.9%] at depth 0 (p = 0.62; 226 items) and 60.0% [49.6%, 70.4%] at depth > 0 (p = 0.059; 72 items in navigate|search and search|shell_inspect). Preference rates for contrasts with many depth > 0 nodes (navigate|search, search|shell_inspect) are therefore reported at depth 0 as well. Position: option 1 picked in 149/300 = 49.7% (p = 0.95).
- **The judge tracks the representative's own outcome** (the bias LRO removes): rep-only chosen minus rejected = +5.3 [+1.0, +10.0] pp (all nodes, unweighted); search|shell_inspect +9.3 [+2.7, +17.3] pp.
- **D4 (cross-fitted NE policy minus judge, LRO):** -0.8 [-4.3, +2.4] pp weighted; -0.2 [-3.2, +2.8] pp unweighted. Underpowered.
- Repository-cluster bootstrap (sensitivity, 209 repositories): LRO chosen minus rejected +4.1 [+1.3, +7.3] pp weighted; D3 +0.159 [+0.043, +0.263].

Scope (red-team 3.4): most nodes are first actions, and create_repro contrasts are essentially all at depth 0. Single-node 'truths' are mostly noise, so only contrast-level means are interpretable.

### Table 1. Leave-representative-out ground truth (PRIMARY)

| Contrast (c1\|c2) | Depth | n | Uninformative | Judge prefers c1 [95% CI] | Option-A rate | NE effect c1 - c2, pp, weighted [95% CI] | Chosen - rejected, pp, weighted [95% CI] | Chosen - rejected, pp, unweighted [95% CI] | D3 r, weighted [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| all contrasts | all | 300 | 56% | - | 0.54 | - | +4.1 [+1.4, +6.9] | +2.3 [+0.2, +4.6] | +0.16 [+0.05, +0.26] |
| all contrasts | 0 | 226 | 61% | - | 0.50 | - | +4.6 [+1.5, +8.0] | +2.4 [+0.1, +4.9] | +0.22 [+0.09, +0.33] |
| all contrasts | >0 | 74 | 41% | - | 0.65 | - | +1.8 [-2.7, +6.5] | +2.1 [-2.7, +6.9] | -0.01 [-0.23, +0.20] |
| create_repro\|search | all | 75 | 52% | 0.13 [0.07, 0.21] | 0.49 | -11.5 [-17.3, -6.0] | +12.2 [+6.7, +18.0] | +8.1 [+3.9, +12.5] | +0.48 [+0.32, +0.62] |
| create_repro\|search | 0 | 74 | 53% | 0.14 [0.07, 0.22] | 0.50 | -11.8 [-17.6, -6.1] | +12.4 [+6.9, +18.2] | +8.6 [+4.6, +13.0] | +0.50 [+0.35, +0.63] |
| create_repro\|search | >0 | 1 | 0% | (too few nodes) | | | | | |
| navigate\|search | all | 75 | 36% | 0.49 [0.39, 0.60] | 0.49 | +2.0 [-2.6, +7.1] | +4.3 [-0.2, +9.6] | +5.7 [+1.1, +10.6] | +0.18 [-0.04, +0.37] |
| navigate\|search | 0 | 27 | 33% | 0.89 [0.74, 1.00] | 0.22 | +4.6 [-1.9, +13.2] | +3.7 [-2.7, +13.0] | +6.1 [-0.9, +14.7] | +0.28 [-0.35, +0.69] |
| navigate\|search | >0 | 48 | 38% | 0.27 [0.15, 0.40] | 0.65 | -0.3 [-6.5, +5.8] | +4.8 [-1.0, +11.0] | +5.4 [-0.4, +11.5] | +0.10 [-0.17, +0.35] |
| search\|shell_inspect | all | 75 | 56% | 0.93 [0.87, 0.99] | 0.71 | -2.7 [-6.1, +0.7] | -2.7 [-6.1, +0.7] | -2.9 [-6.9, +1.1] | -0.06 [-0.28, +0.14] |
| search\|shell_inspect | 0 | 51 | 61% | 0.94 [0.86, 1.00] | 0.71 | -2.4 [-6.4, +1.3] | -2.4 [-6.4, +1.3] | -2.8 [-7.4, +1.7] | -0.06 [-0.32, +0.18] |
| search\|shell_inspect | >0 | 24 | 46% | 0.92 [0.79, 1.00] | 0.71 | -3.4 [-10.9, +3.9] | -3.4 [-10.9, +3.9] | -3.1 [-11.0, +5.2] | -0.03 [-0.45, +0.31] |
| create_repro\|other | all | 75 | 80% | 0.39 [0.28, 0.49] | 0.45 | -3.9 [-10.6, +2.0] | -0.2 [-6.3, +6.6] | -1.5 [-5.3, +2.2] | +0.05 [-0.22, +0.27] |
| create_repro\|other | 0 | 74 | 80% | 0.38 [0.27, 0.49] | 0.46 | -4.1 [-11.0, +2.1] | -0.2 [-6.7, +6.8] | -1.5 [-5.4, +2.3] | +0.05 [-0.25, +0.29] |
| create_repro\|other | >0 | 1 | 100% | (too few nodes) | | | | | |

### Table 2. All-runs ground truth (secondary; the original definition)

| Contrast (c1\|c2) | Depth | n | Uninformative | Judge prefers c1 [95% CI] | Option-A rate | NE effect c1 - c2, pp, weighted [95% CI] | Chosen - rejected, pp, weighted [95% CI] | Chosen - rejected, pp, unweighted [95% CI] | D3 r, weighted [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| all contrasts | all | 300 | 55% | - | 0.54 | - | +4.3 [+1.9, +6.8] | +2.7 [+0.8, +4.7] | +0.20 [+0.09, +0.29] |
| all contrasts | 0 | 226 | 61% | - | 0.50 | - | +5.1 [+2.4, +8.0] | +3.3 [+1.2, +5.5] | +0.27 [+0.15, +0.37] |
| all contrasts | >0 | 74 | 39% | - | 0.65 | - | +1.0 [-3.0, +5.3] | +1.0 [-3.2, +5.4] | +0.01 [-0.20, +0.19] |
| create_repro\|search | all | 75 | 52% | 0.13 [0.07, 0.21] | 0.49 | -10.5 [-15.7, -5.5] | +11.2 [+6.4, +16.4] | +7.7 [+4.0, +11.8] | +0.50 [+0.35, +0.62] |
| create_repro\|search | 0 | 74 | 53% | 0.14 [0.07, 0.22] | 0.50 | -10.7 [-16.1, -5.7] | +11.4 [+6.6, +16.7] | +8.2 [+4.5, +12.2] | +0.51 [+0.37, +0.63] |
| create_repro\|search | >0 | 1 | 0% | (too few nodes) | | | | | |
| navigate\|search | all | 75 | 35% | 0.49 [0.39, 0.60] | 0.49 | +2.0 [-2.5, +7.0] | +4.3 [+0.0, +9.3] | +4.3 [-0.0, +8.9] | +0.21 [+0.01, +0.38] |
| navigate\|search | 0 | 27 | 33% | 0.89 [0.78, 1.00] | 0.22 | +5.8 [-1.2, +14.7] | +6.2 [-0.6, +15.3] | +7.9 [+0.7, +16.5] | +0.34 [-0.19, +0.69] |
| navigate\|search | >0 | 48 | 35% | 0.27 [0.15, 0.40] | 0.65 | -1.1 [-6.6, +4.5] | +2.8 [-2.6, +8.3] | +2.3 [-2.9, +7.4] | +0.11 [-0.14, +0.33] |
| search\|shell_inspect | all | 75 | 55% | 0.93 [0.87, 0.99] | 0.71 | -1.5 [-4.6, +1.5] | -0.9 [-3.9, +2.2] | -0.7 [-4.0, +2.9] | -0.04 [-0.26, +0.18] |
| search\|shell_inspect | 0 | 51 | 59% | 0.94 [0.86, 1.00] | 0.71 | -1.4 [-4.9, +1.9] | -0.6 [-4.0, +2.8] | -0.8 [-4.4, +2.7] | +0.02 [-0.26, +0.30] |
| search\|shell_inspect | >0 | 24 | 46% | 0.92 [0.79, 1.00] | 0.71 | -1.8 [-8.1, +4.8] | -1.8 [-8.1, +4.8] | -0.5 [-7.8, +7.8] | -0.11 [-0.53, +0.24] |
| create_repro\|other | all | 75 | 80% | 0.39 [0.28, 0.49] | 0.45 | -3.1 [-8.6, +1.8] | +0.7 [-4.3, +6.3] | -0.4 [-3.6, +2.8] | +0.10 [-0.16, +0.30] |
| create_repro\|other | 0 | 74 | 80% | 0.38 [0.27, 0.49] | 0.46 | -3.2 [-8.9, +1.8] | +0.7 [-4.4, +6.4] | -0.4 [-3.6, +2.9] | +0.10 [-0.18, +0.32] |
| create_repro\|other | >0 | 1 | 100% | (too few nodes) | | | | | |

D3 is shown only for subsets with at least 10 nodes. 'Judge prefers c1' and 'Option-A rate' do not depend on the ground truth. Depth-0 preference rates are free of the history-splice bias.

