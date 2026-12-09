# Exp 3: decision judges vs natural experiments, judge = opus

Items judged: 300 / 300

**Headline statistics are in the "Corrected analysis" section at the end of this file** (leave-representative-out ground truth, depth split, matching weights, task-cluster bootstrap; see experiments/CORRECTIONS.md). The sections before it are the original outputs, kept for traceability. Note two things about them. They use all-runs ground truth, which includes the outcome of the run whose reasoning the judge read. And their chosen-minus-rejected lines are unweighted, while the natural-experiment effect next to them is precision-weighted.

## create_repro vs other (n=75)
- judge prefers create_repro: 0.587 [0.467, 0.693]
- mean score create_repro = 3.85, other = 3.25
- natural-experiment effect of create_repro vs other on resolve rate (these nodes): -0.0308 [-0.0890, +0.0166]
- realized success of judge-chosen minus judge-rejected branch: -0.0245 [-0.0581, +0.0049]

## create_repro vs search (n=75)
- judge prefers create_repro: 0.093 [0.040, 0.160]
- mean score create_repro = 3.55, search = 4.87
- natural-experiment effect of create_repro vs search on resolve rate (these nodes): -0.1049 [-0.1588, -0.0551]
- realized success of judge-chosen minus judge-rejected branch: +0.0745 [+0.0379, +0.1162]

## navigate vs search (n=75)
- judge prefers navigate: 0.600 [0.493, 0.707]
- mean score navigate = 4.44, search = 4.52
- natural-experiment effect of navigate vs search on resolve rate (these nodes): +0.0201 [-0.0266, +0.0702]
- realized success of judge-chosen minus judge-rejected branch: +0.0378 [-0.0046, +0.0837]

## search vs shell_inspect (n=75)
- judge prefers search: 0.760 [0.667, 0.853]
- mean score search = 4.59, shell_inspect = 3.81
- natural-experiment effect of search vs shell_inspect on resolve rate (these nodes): -0.0154 [-0.0447, +0.0150]
- realized success of judge-chosen minus judge-rejected branch: -0.0002 [-0.0340, +0.0341]

## All nodes
- weighted corr(judge signed preference, realized success difference) = +0.155 [+0.036, +0.270]
- realized success, judge-chosen minus rejected branch: +0.0219 [+0.0028, +0.0405]

## D4: cross-fitted policies (held-out tasks)
- follow natural-experiment estimates: chosen-minus-rejected = +0.0196
- follow the judge: chosen-minus-rejected = +0.0219
- paired difference (NE - judge) = -0.0023 [-0.0309, +0.0269]


---------------------------------------------------------------------------------------------------------------

## Corrected analysis (headline statistics)

Requested by the methods red team (research/notes/redteam_methods.md 3.1-3.5; changes listed in experiments/CORRECTIONS.md). This section supersedes the sections above.

**Ground truth.** PRIMARY: leave-representative-out (LRO) branch success rates. Each option shows the reasoning of one representative run of its branch, and at depth > 0 the history's thoughts also come from branch A's representative. Each representative's own outcome is removed from its branch's rate (n - 1 runs per branch; every branch keeps at least 2). Otherwise the judge, reading that run's reasoning, can pick up the sampling noise of the ground truth (red-team 3.2). SECONDARY: the original all-runs rates. Representatives: reproduced build_decision_items.py selection (verified on all key fields). Branch success counts reproduce exactly from the run outcomes. The representatives are not outcome-selected: their success rate is 0.210 vs a mean branch rate of 0.203 over the 600 branches.

**One weighting throughout.** Precision weights w = 1/(1/n_A + 1/n_B) (with n - 1 under LRO), the weights the PREREG fixes for D3. They are applied to the natural-experiment (NE) effect, judge-chosen-minus-rejected and D3 alike. The original report mixed a precision-weighted NE effect with an unweighted chosen-minus-rejected (red-team 3.5). Unweighted chosen-minus-rejected is shown alongside, and the red-team report quotes that version. **CIs:** task-cluster bootstrap, 10,000 resamples of tasks (percentile), as pre-registered. Binomial p-values are exact and two-sided. Effects are in percentage points (pp) of resolve rate.

Data: 300/300 items judged (25 batch files, 0 unparseable; invalid better_option 0; confidence imputed 0, clipped 0; scores outside 1-7 0). Depth 0: 226 items; depth > 0: 74. Uninformative nodes (no success in either branch), which contribute exactly 0 to chosen-minus-rejected whatever the judge does: 55% with all-runs rates and 56% under LRO (all-runs by contrast: create_repro|other 80%, create_repro|search 52%, navigate|search 35%, search|shell_inspect 55%).

### Headline

- **D1 refuted** (the PREREG predicted > 50%). Judges prefer create_repro over search in 7/75 create_repro|search nodes (9.3%; exact binomial p = 1.2e-13); at depth 0, 7/74.
- **D2 refuted** (the PREREG predicted the judge's branch does worse). In create_repro|search, judge-chosen minus rejected (LRO) is +11.7 [+6.1, +17.5] pp weighted and +7.8 [+3.6, +12.2] pp unweighted. There, create_repro vs search is -11.5 [-17.3, -6.0] pp (NE effect, LRO, weighted).
- **All contrasts, judge-chosen minus rejected (LRO):** +2.3 [-0.6, +5.2] pp weighted; +1.3 [-0.9, +3.6] pp unweighted. By depth (weighted): depth 0 +3.0 [-0.5, +6.4], depth > 0 -0.7 [-5.3, +4.0]. With all-runs rates: +3.1 [+0.5, +5.6] weighted, +2.2 [+0.2, +4.2] unweighted.
- **D3 (weighted correlation of signed preference with the branch difference), LRO:** +0.112 [-0.014, +0.232] (n=300); depth 0 +0.143 [-0.008, +0.288] (n=226); depth > 0 -0.036 [-0.256, +0.168] (n=74). With all-runs rates: +0.155 [+0.035, +0.270] (n=300).
- **Option A is favored after a history splice (red-team 3.3).** Judges pick option A (the larger branch, and the history donor at depth > 0) in 118/226 = 52.2% of depth-0 items (p = 0.55) and 50/74 = 67.6% at depth > 0 (p = 0.0034). Which class is option A is not balanced, and judges have strong class preferences, so these raw rates mix an A advantage with class composition. Holding the contrast fixed (linear probability model with contrast fixed effects, task-clustered), the class-balanced option-A rate is 55.3% [49.5%, 61.0%] at depth 0 (p = 0.072; 226 items) and 67.4% [56.1%, 78.7%] at depth > 0 (p = 0.003; 72 items in navigate|search and search|shell_inspect). Preference rates for contrasts with many depth > 0 nodes (navigate|search, search|shell_inspect) are therefore reported at depth 0 as well. Position: option 1 picked in 154/300 = 51.3% (p = 0.69).
- **The judge tracks the representative's own outcome** (the bias LRO removes): rep-only chosen minus rejected = +7.3 [+3.0, +11.9] pp (all nodes, unweighted); search|shell_inspect +9.3 [+2.7, +17.3] pp.
- **D4 (cross-fitted NE policy minus judge, LRO):** +1.0 [-1.1, +3.2] pp weighted; +0.8 [-1.8, +3.4] pp unweighted. Underpowered.
- Repository-cluster bootstrap (sensitivity, 209 repositories): LRO chosen minus rejected +2.3 [-0.7, +5.3] pp weighted; D3 +0.112 [-0.015, +0.233].

Scope (red-team 3.4): most nodes are first actions, and create_repro contrasts are essentially all at depth 0. Single-node 'truths' are mostly noise, so only contrast-level means are interpretable.

### Table 1. Leave-representative-out ground truth (PRIMARY)

| Contrast (c1\|c2) | Depth | n | Uninformative | Judge prefers c1 [95% CI] | Option-A rate | NE effect c1 - c2, pp, weighted [95% CI] | Chosen - rejected, pp, weighted [95% CI] | Chosen - rejected, pp, unweighted [95% CI] | D3 r, weighted [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| all contrasts | all | 300 | 56% | - | 0.56 | - | +2.3 [-0.6, +5.2] | +1.3 [-0.9, +3.6] | +0.11 [-0.01, +0.23] |
| all contrasts | 0 | 226 | 61% | - | 0.52 | - | +3.0 [-0.5, +6.4] | +1.9 [-0.5, +4.4] | +0.14 [-0.01, +0.29] |
| all contrasts | >0 | 74 | 41% | - | 0.68 | - | -0.7 [-5.3, +4.0] | -0.4 [-5.4, +4.4] | -0.04 [-0.26, +0.17] |
| create_repro\|search | all | 75 | 52% | 0.09 [0.04, 0.16] | 0.48 | -11.5 [-17.3, -6.0] | +11.7 [+6.1, +17.5] | +7.8 [+3.6, +12.2] | +0.41 [+0.23, +0.56] |
| create_repro\|search | 0 | 74 | 53% | 0.09 [0.04, 0.16] | 0.49 | -11.8 [-17.6, -6.1] | +11.9 [+6.2, +17.8] | +8.4 [+4.3, +12.8] | +0.41 [+0.24, +0.57] |
| create_repro\|search | >0 | 1 | 0% | (too few nodes) | | | | | |
| navigate\|search | all | 75 | 36% | 0.60 [0.49, 0.71] | 0.55 | +2.0 [-2.6, +7.1] | +2.3 [-2.3, +7.6] | +3.2 [-1.6, +8.2] | +0.14 [-0.10, +0.34] |
| navigate\|search | 0 | 27 | 33% | 0.85 [0.70, 0.96] | 0.33 | +4.6 [-1.9, +13.2] | +3.7 [-2.7, +13.0] | +6.1 [-0.9, +14.7] | +0.31 [-0.35, +0.72] |
| navigate\|search | >0 | 48 | 38% | 0.46 [0.31, 0.60] | 0.67 | -0.3 [-6.5, +5.8] | +0.9 [-4.9, +7.2] | +1.5 [-4.4, +7.6] | -0.02 [-0.29, +0.23] |
| search\|shell_inspect | all | 75 | 56% | 0.76 [0.67, 0.85] | 0.75 | -2.7 [-6.1, +0.7] | -2.0 [-5.4, +1.3] | -2.1 [-6.2, +1.9] | -0.03 [-0.26, +0.18] |
| search\|shell_inspect | 0 | 51 | 61% | 0.75 [0.63, 0.86] | 0.75 | -2.4 [-6.4, +1.3] | -1.5 [-5.5, +2.3] | -1.7 [-6.3, +2.9] | -0.00 [-0.27, +0.26] |
| search\|shell_inspect | >0 | 24 | 46% | 0.79 [0.62, 0.96] | 0.75 | -3.4 [-10.9, +3.9] | -3.4 [-10.9, +3.9] | -3.1 [-11.0, +5.2] | -0.07 [-0.47, +0.30] |
| create_repro\|other | all | 75 | 80% | 0.59 [0.48, 0.69] | 0.47 | -3.9 [-10.6, +2.0] | -6.1 [-12.7, -0.3] | -3.5 [-7.5, +0.0] | -0.24 [-0.42, +0.02] |
| create_repro\|other | 0 | 74 | 80% | 0.58 [0.47, 0.69] | 0.47 | -4.1 [-11.0, +2.1] | -6.3 [-13.1, -0.4] | -3.6 [-7.6, -0.1] | -0.25 [-0.44, +0.01] |
| create_repro\|other | >0 | 1 | 100% | (too few nodes) | | | | | |

### Table 2. All-runs ground truth (secondary; the original definition)

| Contrast (c1\|c2) | Depth | n | Uninformative | Judge prefers c1 [95% CI] | Option-A rate | NE effect c1 - c2, pp, weighted [95% CI] | Chosen - rejected, pp, weighted [95% CI] | Chosen - rejected, pp, unweighted [95% CI] | D3 r, weighted [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| all contrasts | all | 300 | 55% | - | 0.56 | - | +3.1 [+0.5, +5.6] | +2.2 [+0.2, +4.2] | +0.15 [+0.04, +0.27] |
| all contrasts | 0 | 226 | 61% | - | 0.52 | - | +3.8 [+0.8, +6.7] | +2.8 [+0.6, +5.0] | +0.19 [+0.05, +0.33] |
| all contrasts | >0 | 74 | 39% | - | 0.68 | - | +0.3 [-3.8, +4.6] | +0.5 [-3.8, +4.9] | -0.02 [-0.24, +0.19] |
| create_repro\|search | all | 75 | 52% | 0.09 [0.04, 0.16] | 0.48 | -10.5 [-15.7, -5.5] | +10.7 [+5.8, +16.0] | +7.5 [+3.7, +11.6] | +0.40 [+0.24, +0.55] |
| create_repro\|search | 0 | 74 | 53% | 0.09 [0.04, 0.16] | 0.49 | -10.7 [-16.1, -5.7] | +11.0 [+6.0, +16.4] | +7.9 [+4.2, +12.0] | +0.41 [+0.25, +0.56] |
| create_repro\|search | >0 | 1 | 0% | (too few nodes) | | | | | |
| navigate\|search | all | 75 | 35% | 0.60 [0.49, 0.71] | 0.55 | +2.0 [-2.5, +7.0] | +3.7 [-0.6, +8.7] | +3.8 [-0.5, +8.3] | +0.18 [-0.06, +0.37] |
| navigate\|search | 0 | 27 | 33% | 0.85 [0.70, 0.96] | 0.33 | +5.8 [-1.2, +14.7] | +6.2 [-0.6, +15.3] | +7.9 [+0.7, +16.5] | +0.37 [-0.16, +0.69] |
| navigate\|search | >0 | 48 | 35% | 0.46 [0.31, 0.60] | 0.67 | -1.1 [-6.6, +4.5] | +1.7 [-3.8, +7.4] | +1.5 [-3.8, +6.8] | -0.00 [-0.28, +0.28] |
| search\|shell_inspect | all | 75 | 55% | 0.76 [0.67, 0.85] | 0.75 | -1.5 [-4.6, +1.5] | -0.3 [-3.4, +2.7] | -0.0 [-3.4, +3.5] | +0.05 [-0.18, +0.26] |
| search\|shell_inspect | 0 | 51 | 59% | 0.75 [0.63, 0.86] | 0.75 | -1.4 [-4.9, +1.9] | +0.2 [-3.2, +3.6] | +0.2 [-3.4, +3.6] | +0.13 [-0.15, +0.42] |
| search\|shell_inspect | >0 | 24 | 46% | 0.79 [0.62, 0.96] | 0.75 | -1.8 [-8.1, +4.8] | -1.8 [-8.1, +4.8] | -0.5 [-7.8, +7.8] | -0.07 [-0.48, +0.29] |
| create_repro\|other | all | 75 | 80% | 0.59 [0.48, 0.69] | 0.47 | -3.1 [-8.6, +1.8] | -4.0 [-9.4, +0.8] | -2.4 [-5.9, +0.5] | -0.19 [-0.38, +0.08] |
| create_repro\|other | 0 | 74 | 80% | 0.58 [0.47, 0.69] | 0.47 | -3.2 [-8.9, +1.8] | -4.1 [-9.7, +0.8] | -2.5 [-5.9, +0.5] | -0.20 [-0.40, +0.08] |
| create_repro\|other | >0 | 1 | 100% | (too few nodes) | | | | | |

D3 is shown only for subsets with at least 10 nodes. 'Judge prefers c1' and 'Option-A rate' do not depend on the ground truth. Depth-0 preference rates are free of the history-splice bias.

