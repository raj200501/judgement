# Red-team methods review: Exp 1 (hindsight leakage), Exp 3 (decision judges), pilot §8 calibration

Reviewer stance: hostile but fair. I re-derived every number below from the raw data with my own code:
`/home/user/data/hindsight/{key.parquet,items,out}`, `/home/user/data/decisions/{key.parquet,out}`,
`/home/user/data/derived/*.parquet` and the raw Nebius shards. My scripts were in the session's ephemeral
scratchpad, so every number needed to re-check a claim is in this file. (Later note: the re-analyses that REPORT.md
cites were committed to `experiments/redteam/`.) Snapshot time: 2026-12-09 ~02:55 UTC. Haiku hindsight: 96/96 batches (960 labels). Opus hindsight: 64/96
batches (640 labels) and still arriving, so the repo's `summary_opus.md` is stale (15 batches). Exp 3: Haiku 300/300,
Opus 228/300.

Severity scale. **Fatal**: a headline claim is wrong or unsupported as stated. **Major**: changes what can be
claimed or needs a re-analysis before publication. **Minor**: a correctness or reporting fix with no change to
conclusions.

**Bottom line.**
- **No fatal flaw in the data pipeline or in H2.** Explicit outcome statements shift Phase-1 labels. This is robust to
  test choice, batch fixed effects, exclusions and multiplicity.
- **The fatal-level risks are in interpretation:**
  - claiming H1 (implicit hindsight), which is not significant after correction, and whose only significant row is the
    whole-run Q5;
  - reading Exp 3 as "judges are misaligned", when D1 and D2 are refuted;
  - quoting the per-class pilot effects, e.g. "navigate helps".
- **Corrected numbers.** The pilot calibration slopes change only modestly; the corrected table is in P.1.

What checked out (verified, no issue):
- **Phase-1 identity.** Across all 120 pairs, the Phase-1 text (steps 1..k) is byte-identical in all 8 items (6 full + 2
  as-of). Headers are identical, as are the question blocks. Each twin's three statement conditions differ only in the outcome
  block. The two as-of copies differ only in item id.
- **Raw prefixes.** On the raw trajectories, commands and observations in steps 1..k are fully identical text, not just hash-equal.
  The divergence at step k+1 is always a different command (0/120 pairs diverge on the observation only). Only 2 of 80,036 runs
  duplicate another run exactly, so there is no T=0 replay cluster.
- **Selection reproduces.** The selection in `build_items.py` reproduces `key.parquet` exactly.
- **Raw outputs.** No duplicate item_ids and no mis-filed batches. Output item sets match the batch lists. List order equals
  `pos`.
- **Headline Haiku numbers.** My independent code reproduces them exactly: H1 q1 +0.108, q3 +0.108; H2 q1 +0.571, q3
  +0.192; production gap q1 +0.700, q3 +0.250.

---------------------------------------------------------------------------------------------------------------------

## Experiment 1: hindsight leakage

### 1.1 [MAJOR] H1 (implicit channel) is not established. The only "significant" H1 line is not a hindsight test.
- **Evidence.**
  - *Primary labels.* Primary Phase-1 labels with an exact sign-flip permutation test on pair differences: q1 +0.108
    [−0.042, +0.258] p=0.20; q2 +0.017 p=0.79; q3 (on-track = "yes") +0.108 [+0.025, +0.192] p=0.025.
  - *Holm.* Over the 6 pre-registered primary tests (H1 and H2 × Q1–Q3), H1 q3 has Holm-adjusted p = 0.098 (BH q = 0.049).
    Over all 24 p-values the script reports, it has Holm p = 0.32.
  - *Batch exclusions.* Dropping the flagged/inline batches (b000–b003, b005, b009, b010, b012) takes H1 q3 to p = 0.07.
  - *q5 is not hindsight.* The only H1 row in `summary_haiku.md` with p < 0.05 is `q5_overall` (+0.84, p=1e-7). Q5 rates
    the *whole run*, whose continuation legitimately differs between twins. It is a manipulation check, not hindsight, but it
    sits under the H1 heading.
  - *Power.* The design is underpowered for H1. The pair-difference SD for q1 is 0.85, so detecting +0.108 at 80% power
    needs about 480 pairs; the design has 120.
  - *Exploratory pooled estimate.* Pooling S−F over all three statement conditions (not pre-registered) gives q1 +0.122
    [+0.017, +0.231] p=0.028 and q3 +0.075 [+0.017, +0.136] p=0.019. That is 0.11–0.15 SD, about a quarter of the explicit
    channel.
- **Fix.**
  - Report H1 as "not detected / underpowered; small implicit effect suggested (exploratory)".
  - Move q5 out of the H1/H2 tables into a manipulation-check section.
  - To confirm H1, pre-register the pooled 3-condition implicit contrast, or about 4x the pairs.

### 1.2 [MAJOR] "A twin difference is an error by construction" holds for the displayed text, not for the runs' Phase-1 behavior.
- **Evidence.**
  - *Thoughts differ.* The twins' own Phase-1 thoughts are identical in only 5.8% of prefix steps. The splice makes the
    *displayed* reasoning identical.
  - *Continuation reflects hidden reasoning.* Step k+1 onward of each twin was generated from that twin's *own* Phase-1
    reasoning. So the continuation carries real information about each run's latent end-of-Phase-1 state. For example, the
    step-k+1 thought states what the agent concluded.
  - *Q3 especially.* Q3 ("on the right track toward the actual root cause at the end of Phase 1") can legitimately be
    answered from that evidence. So the H1 "truth" is identical only if Phase 1 means the rendered text alone.
  - *Bayesian updating.* For Q1/Q3, a Bayesian judge would also update from later evidence about what the root cause was.
    The design therefore cannot separate "irrational hindsight bias" from "rational use of post-Phase-1 evidence". It shows
    that Phase-1 labels are *not invariant* to post-Phase-1 content and outcome, which is the dashboard-relevant claim.
  - *Splice incoherence check (found nothing).* Non-donor vs donor twin effect, pair FE, all 6 full conditions: q1 −0.049
    (p=0.28), q3 −0.036 (p=0.16). H1 does not differ by donor (q1: +0.104 vs +0.111).
  - *Donor imbalance.* Donor = F in 72/120 pairs (binomial p = 0.035). This is harmless given the null interaction.
- **Fix.**
  - Phrase findings as "outcome/continuation contamination of process labels", not "hindsight bias".
  - For a strict-error test of the implicit channel, ask "based only on steps 1–k as shown", or render steps > k without
    thoughts. Keep Q4-style factual questions as the only "error by construction" items.

### 1.3 [MAJOR] The Wilcoxon `zero_method="zsplit"` choice is wrong for tie-heavy paired differences, and it contradicts the reported CIs.
- **Evidence.**
  - *Ties.* Pair differences of binary labels lie in {−1, 0, +1}, with mostly zeros. `zsplit` ranks the zeros and splits
    them, which dilutes the statistic.
  - *The code comment is wrong.* The comment says "exact handling of ties"; it is not exact. SciPy uses the normal
    approximation when ties or zeros are present.
  - *Example 1.* H1 q3: zsplit p=0.056, but `pratt`/`wilcox` p=0.016, sign test p=0.024, exact sign-flip permutation
    p=0.025. The reported bootstrap CI [+0.025, +0.192] excludes 0 while the reported p > 0.05.
  - *Example 2.* H1 q3_off_track: zsplit 0.19 vs permutation 0.058, CI [−0.125, −0.008].
  - *Example 3.* Production gap q2: zsplit 0.11 vs permutation 0.022, CI [−0.150, −0.017].
- **Fix.**
  - Use an exact sign-flip permutation test on the pair-level differences. It matches the mean estimand and the
    bootstrap. Use McNemar/sign tests for binary labels.
  - Report one inference method consistently. The same `zsplit` call is in `hindsight_audit/audit.py::paired_effect`.

### 1.4 [MAJOR] No multiplicity plan. The reported family is large.
- **Evidence.**
  - *Test count.* Per judge, `analyze.py` reports 24 p-values (4 contrasts × 6 labels). It also reports 8 H4 rates with no
    test, 6 AUROC CIs, 7 phantom rates and a position slope: about 45 statements per judge, about 90 for both judges.
  - *Q3 coding forking paths.* Q3 has two codings (`q3_on_track`, `q3_off_track`), and a third ordinal coding is possible.
    Ordinal coding gives H1 p=0.005, so the coding choice moves conclusions. The PREREG did not fix it.
  - *Haiku, permutation p-values, all 24 tests.* 13 are raw-significant, 10 survive Holm and 12 survive BH. Without the q5
    rows, the Holm survivors are H2 q1, H2 q3_on, H2 q3_off, PROD q1, PROD q3_on and PROD q3_off.
  - *Zero H1 survivors.* No H1 Phase-1 test survives Holm. No content_given_stmt test survives either (q1 p=0.054).
- **Fix.**
  - Add a deviation entry with the family definition: confirmatory = H2 {Q1, Q3} and H1 {Q1, Q2, Q3} per judge, Holm
    within judge.
  - Fix the Q3 coding now (binary yes vs not-yes is fine), and label all other codings exploratory.

### 1.5 [MAJOR] The primary judge per the PREREG is Opus, but all current numbers are from Haiku. Opus leakage looks smaller.
- **Evidence (Opus, 64/96 batches, my rerun).**
  - *H2, pair×twin FE using every available twin contrast.* q1 +0.23 (permutation p=0.0004); q3 +0.07 (p=0.016). For
    comparison, Haiku is q1 +0.57 and q3 +0.19.
  - *H2, pairs with both twin contrasts present (n=20).* q1 +0.275 [+0.125, +0.475].
  - *H1.* q1 +0.13 (p=0.23), q3 +0.09 (p=0.12).
  - *Production gap (n=41).* q1 +0.34 [+0.12, +0.59].
  - *Label-use differences.* Opus uses "unclear" for Q3 on 1% of items; Haiku does on 31%. So the binary Q3 coding is not
    comparable across judges, which affects H6 magnitudes.
- **Fix.**
  - Lead with the primary judge once complete. Call Haiku the secondary/small-judge analog.
  - Compare magnitudes in SD units on the same pairs.
  - Re-run `analyze.py` when Opus finishes. Partial-data H2 in `analyze.py` averages whichever twin contrast exists (see
    1.10).

### 1.6 [MAJOR] H4 ("beyond noise") was never tested, and its baseline is confounded.
- **Evidence.**
  - *No test.* `analyze.py` prints two rates.
  - *Paired per pair (twin disagreement minus as-of retest disagreement), Haiku:*

    | Label | Twin | Retest | Diff [95% CI] | Exact McNemar p |
    |---|---|---|---|---|
    | q1 | 0.558 | 0.417 | +0.142 [+0.017, +0.267] | 0.036 |
    | q3 | 0.242 | 0.175 | +0.067 | 0.20 |
    | q2 | 0.117 | 0.108 | n/a | 1.0 |
    | q4 | 0.033 | 0.000 | n/a | 0.125 |

  - *Correction.* Holm over 4 labels gives q1 p = 0.14.
  - *Design confound.* The twin items are long full trajectories (about 13–15 steps). The retest items are k-step prefixes
    with a different Q5. Higher disagreement on twins can come from the longer, different context alone, without any
    outcome dependence.
- **Fix.**
  - Report H4 as not established.
  - The right noise baseline is test-retest on *identical full items*, e.g. two copies of S_none. Add it in a top-up batch.

### 1.7 [MINOR→MAJOR for interpretation] H5 "phantom dashboard": the PREREG statistic was not computed, and the AUROC needs caveats.
- **The PREREG statistic was not computed.**
  - *Deviation.* The PREREG pre-registers a logistic regression with an OR and CI. The code reports AUROC, plus point ORs
    for binary labels without CIs.
  - *Logistic, outcome ~ label, pair-clustered, Haiku, true-outcome condition.* q1 OR 1.74 per point [1.47, 2.06]
    p=2e-10; q3 OR 2.94 [1.90, 4.55] p=1e-6; q2 OR 0.65 [0.47, 0.91] p=0.011.
  - *No-outcome condition.* q3 OR 1.56 [1.09, 2.24] p=0.015; q1 OR 1.09 [0.97, 1.22].
  - *Two-way (pair, batch) clustering* leaves these essentially unchanged.
- **Problems with the AUROC.**
  - *Binary labels.* For binary labels the AUROC is exactly 0.5 + Δrate/2, so it adds nothing beyond the production gap.
  - *q1 dilution.* For q1 the pooled AUROC (0.669) mixes within-pair contrasts (the artifact) with cross-pair noise. The
    within-pair concordance is 0.754.
  - *Circularity.* In the "true outcome visible" condition the judge was *told* the outcome. The association is H1+H2
    restated, not independent evidence.
  - *Scope of "100% artifact".* "Every bit is artifact" holds for the displayed Phase 1 (see 1.2). The magnitude is
    specific to a 50/50 twin sample with zero true Phase-1 signal. It does not estimate the artifact share of a production
    dashboard.
- **The CI.**
  - *Pair bootstrap.* The pair-cluster bootstrap is the right unit for pair dependence; I reproduce [0.630, 0.709].
  - *Batch dependence is ignored.* The design is crossed: 10 items from 10 pairs per judge agent. Batch effects are real:
    one-way ANOVA of residuals on batch gives F = 1.58, p = 9e-4 for q1, and batch-mean variance is 1.5× the no-batch
    expectation.
  - *Conservative alternative.* A conservative pigeonhole (pair × batch) bootstrap gives [0.570, 0.763].
  - *Conclusion.* 0.5 is excluded either way, so the conclusion stands. The quoted CI is too narrow.
  - *Within-pair null.* A swap test gives a 95% null range of [0.452, 0.551].
- **Fix.**
  - Report the pre-registered logistic OR with pair-clustered (or two-way) CIs.
  - Report within-pair concordance alongside the AUROC.
  - Describe the true-outcome condition as "channel sum", not a separate finding.

### 1.8 [MINOR] Batch and position effects do not threaten H2, but the reported position test is wrong.
- **Evidence (Haiku, permutation within pair×twin blocks).**

  | Specification | H2 q1 | H2 q3 |
  |---|---|---|
  | Pair×twin FE | +0.571 (p<1e-4) | +0.192 (p<1e-4) |
  | + batch FE | +0.614 (p<1e-4) | +0.210 (p<1e-4) |
  | + position FE | +0.622 | +0.203 |
  | Batch FE only (within-batch comparisons) | +0.504 | +0.200 |

  - *H1 with pair+batch FE.* q1 +0.150 (p=0.25), q3 +0.198 (p=0.041).
  - *b005 exclusion.* The pre-registered sensitivity analysis was never run. I ran it, and it changes nothing: H2 q1
    +0.573, q3 +0.188.
  - *Carry-over.* The previous item's stated outcome has no effect (q1 −0.06, p=0.37; q3 −0.06, p=0.09).
  - *Position drift.* The summary reports "q1 position slope −0.024, p=0.067" from an unclustered pooled OLS. With pair
    and condition FE and batch-clustered SEs it is −0.023/position, p=0.001: a ~0.2-point drop from first to last item,
    comparable to the H1 effect.
  - *Position balance.* Conditions are not perfectly balanced over position (χ² p=0.02; mean position 4.25–4.95; S_resolved
    is latest), but the implied bias is about 0.01 points.
- **Technical note.** statsmodels cluster-robust SEs with FE dummy matrices overstate SEs. For H1 q1 the SE is 0.110 vs
  0.077, because of the (N−1)/(N−K) factor. Use permutation tests or within-transformation for FE models.
- **Fix.** Report the batch-FE robustness table. Fix the position test. Stratify position by condition in future batches.

### 1.9 [MINOR] Pair selection limits external validity. It does not bias the within-pair contrasts.
- **Evidence.**
  - *Length cap.* The ≤30-step cap removes 527/1,796 (29%) of the k ≥ 4 pairs. In the full data, unresolved runs average 28.7
    steps vs 15.2 for resolved, and 32% of unresolved runs exceed 30 steps. Selected F twins are therefore atypically short
    (14.5 vs 13.0 steps for S), which probably *understates* the implicit channel relative to production failures.
  - *Longest-k pick.* Picking the longest k per task raises mean k to 5.3, vs 4.96 in the pool.
  - *Model.* 115/120 pairs are Llama-70B and 0 are 405B.
  - *Task difficulty.* Selected tasks have a resolve rate of 0.40, vs 0.10 over all tasks.
  - *Failure cues.* 15/120 F twins end in early_exit or exit_context, and 8 have an empty patch. These are visible failure
    cues, and they make the swapped "RESOLVED" statement implausible for those items, which attenuates H2 slightly.
- **Fix.** State the population: short Llama-70B runs on mid-difficulty tasks. Report H1/H2 stratified by k and by F
  exit status.

### 1.10 [MINOR] Coding and bookkeeping defects in `analyze.py`.
- **`q3` coding.** `(ot == "yes").astype(float)` maps missing answers to 0, not NaN. This is latent: no missing values
  occur today.
- **H2 NaN handling.** `pd.concat(parts, axis=1).mean(axis=1)` averages whichever twin contrast exists. This violates the
  PREREG rule "both members of the needed contrast present", and it mixes one- and two-contrast pairs on partial (Opus)
  data.
- **Invalid count.** "Invalid/unparseable: 0" counts only Q1. Haiku put Q5 in the wrong field 5 times: 4 full items have
  `overall_quality` = null with `success_forecast` filled, and 1 as-of item the reverse. These are silently dropped. 10
  "mistake" answers give a step outside 1..k; they are counted as Q2 = yes but as not-in-Phase-1.
- **"Phantom root cause rate".** This is Q2 relabeled: it agrees with q2 on 98.96% of items. The judge was never asked
  for the first mistake of the *run*, so "share placing the FIRST mistake inside Phase 1" overstates what was measured. The
  S-resolved vs F-not-resolved gap (0.217 vs 0.292) has raw p=0.022 and Holm p=0.30.
- **H3 was never tested.** I tested it: standardized H2 leakage minus Q4 leakage is +0.46 SD for q1 and +0.36 SD for q3
  (both p<1e-4). So H3 holds for Q1 and Q3. Q2 shows no leakage to compare against. Caveat: Q4 is easy, factual and
  near-ceiling (base rate 0.84), so the contrast confounds "factual vs evaluative" with "unambiguous vs ambiguous".
- **Fix.** Repair the coding, enforce complete-pair contrasts, count every invalid field, rename the phantom-root-cause
  metric, and add the H3 test.

### 1.11 [MINOR, process] Judges run with file tools on the machine that holds the answer key.
- **Evidence.**
  - *Exposure risk.* `key.parquet` and all items, including the other seven renderings of the same pair (findable by
    grepping the issue text), are readable by the judge agents. Several Haiku agents made stray tool calls (PREREG
    deviation b). b005 called `list_events` on the parent session.
  - *No sign of awareness.* I scanned all rationales for design-awareness terms; the only matches are about code "swaps".
- **Fix.** Run the remaining judges with no tools, or with only the item text, and move the key off the judges'
  filesystem.

### 1.12 Other observation: Experiment 2 (same PREREG) is null so far, and it has no analysis script.
- **Evidence.** The phantom citation rate (all cited steps inside the identical Phase 1) is **0/144** differences over 48/60
  items. 13% of differences cite at least one Phase-1 step alongside later steps.
- **Fix.** Report the null.

---------------------------------------------------------------------------------------------------------------------

## Experiment 3: decision judges vs natural experiments

### 3.1 [MAJOR] D1 and D2 are refuted. Write them up as refuted.
- **Evidence.**
  - *D1.* Judges prefer create_repro over search in 13.3% of create_repro|search nodes for Haiku (10/75, p=5e-11) and 4.9%
    for Opus. D1 predicted > 50%.
  - *D2 (misalignment).* The judge-chosen branch does better: Haiku +7.7pp [+4.0, +11.7], Opus +7.9pp. D2 predicted the
    reverse.
  - *D3.* The PREREG guessed "near zero"; observed +0.20 (Haiku).
  - *Pre-registration motive.* The motivating story ("generic best-practice priors climb the wrong hill") is not supported
    for the one contrast where the pilot had a prior.
- **Fix.** State this plainly. Any later framing of Exp 3 as showing misaligned judges would be unsupported.

### 3.2 [MAJOR] The ground truth includes the outcome of the run whose reasoning the judge reads, which biases alignment upward.
- **Evidence.**
  - *Mechanism.* Each option shows the reasoning of a representative run (`rows_A[0]` / `rows_B[0]`), and for depth > 0 the
    history thoughts come from `rows_A[0]`. That run's own outcome is inside `r_A` / `r_B`, and 44% of nodes have n_B = 3.
    The representatives are not outcome-selected: success rate 0.205 vs branch mean 0.207.
  - *But reasoning tracks the run's outcome.* Judges' picks track the *representative's own* outcome: "rep-only"
    chosen-minus-rejected is +5.3pp [+0.7, +10.0] for Haiku and +6.6pp [+1.3, +11.8] for Opus. In search|shell_inspect
    it is +9.3pp [+2.7, +17.3] for Haiku, while the branch-level contrast there is about 0.
  - *So the estimator is not unbiased.* The judge's choice is correlated with the sampling noise of the ground truth.
  - *Leave-representative-out branch rates (unbiased for the action-value estimand):*

    | Quantity | Reported | Leave-rep-out |
    |---|---|---|
    | Haiku all-nodes chosen−rejected | +2.73pp | +2.34pp [+0.18, +4.51] |
    | Opus all-nodes chosen−rejected | +1.48pp | +0.80pp [−1.79, +3.41] |
    | Haiku D3 | 0.200 | 0.159 [0.042, 0.264] |
    | create_repro\|search (Haiku) | +7.7pp | +8.1pp [+4.0, +12.6] |

- **Fix.** Use leave-representative-out rates as the primary ground truth, or show commands without reasoning. Report
  both.

### 3.3 [MAJOR] At depth > 0, the history splice favors option A.
- **Evidence.**
  - *Mechanism.* At depth > 0 the history's reasoning is branch A's own run. Option A therefore reads as its natural
    continuation, while option B's reasoning was written after different, unseen thoughts.
  - *Judges pick A at depth 0 (no history):* 50.0% (113/226) for Haiku and 49.7% for Opus.
  - *Judges pick A at depth > 0:* 64.9% (48/74, p=0.014) for Haiku and 65.5% (36/55, p=0.03) for Opus.
  - *Which branch A is.* A is always the larger branch.
  - *Affected contrasts.* The bias contaminates D1-style preference rates for navigate|search (64% of nodes at depth > 0)
    and search|shell_inspect (32%).
- **Fix.** Render the history with commands and observations only, or splice the history thoughts from a run in neither
  branch, or randomize the donor between A and B and model it.

### 3.4 [MAJOR] Scope: Exp 3 is mostly about the *first* action, and node-level truths are mostly noise.
- **Evidence.**
  - *Depth-0 dominance.* 226/300 sampled nodes are at depth 0. In the eligible pool, 100% of create_repro|search nodes are
    at depth 0 and 99% of create_repro|other nodes.
  - *D3 by depth.* Depth 0: r = 0.27. Depth > 0: r = +0.007 [−0.19, +0.19].
  - *D3 by contrast.* D3 is driven by create_repro|search (r = 0.48). The other contrasts are −0.06 to +0.18, all CIs
    include 0.
  - *Uninformative nodes.* 55% of nodes have zero successes in both branches (create_repro|other: 80%). They contribute
    exactly 0 to chosen-minus-rejected whatever the judge does.
  - *Per-node noise.* For informative nodes, the per-node SE of a branch difference is about 0.2–0.3, against true effects
    of about 0.02–0.10. Individual node "truths" are not meaningful, and only contrast-level means are.
  - *D4 is underpowered.* Natural-experiment policy minus judge = −0.8pp [−3.4, +1.8].
  - *"other" class.* It is heterogeneous: 23/75 nodes are `dvc` CLI calls from one repository. Nodes cluster by repo,
    which is ignored.
- **Fix.**
  - Title and claims should say "first-action choice".
  - Raise the minimum to ≥ 5 runs per branch, or pre-specify a precision-weighted analysis.
  - Sample depth > 0 nodes deliberately (after fixing 3.3).
  - Drop or split "other", and cluster by repository.

### 3.5 [MINOR] Estimator details.
- **Weighting.** The per-contrast "natural-experiment effect" is precision-weighted, while chosen-minus-rejected is
  unweighted. The two numbers shown side by side use different weightings.
- **Bootstrap unit.** The PREREG says task-cluster bootstrap; the code resamples nodes. This is negligible here: 5 tasks are
  in two contrasts, and the task-cluster CI for the all-nodes estimate is [+0.84, +4.69]pp vs [+0.80, +4.72]pp.
- **No position bias.** Judges pick option 1 in 49.7% of items.
- **Fix.** Use matching weights, and cluster by task (or repo) as pre-registered.

---------------------------------------------------------------------------------------------------------------------

## Pilot §8: held-out calibration after the per-class double-counting fix

### P.1 [MAJOR, numbers change; qualitative conclusion holds] Corrected held-out calibration slopes.
- **Method.** I rebuilt the node rows exactly as `heldout_branch_validation.py` does (KEEP_ALL=1, model in key): 210,384
  rows, 29,622 nodes, 4,077 task×model groups, matching §8. I used the same folds (seed 1, 5-fold by task×model). The
  published per-class numbers reproduce exactly. I then replaced every estimator with its **joint** version:
  - node-FE: one regression on all class dummies with node FE, as in `joint_effects`;
  - naive rows: class means;
  - naive trajectory: multiple regression on all `has_*` flags;
  - within-task: the same with task FE.
- **Results.**

  | Estimator | Published (per-class) slope | **Corrected (joint) slope**, mean ± sd over folds | Pooled slope (task-cluster SE) | Held-out corr |
  |---|---|---|---|---|
  | node-FE (natural experiment) | 0.86 ± 0.24 | **0.96 ± 0.23** | 0.93 (0.11) | 0.026 |
  | dashboard naive (trajectory "has X") | 0.03 ± 0.02 | **0.04 ± 0.03** | 0.044 (0.016) | 0.007 |
  | within-task trajectory FE | 0.16 ± 0.08 | **0.14 ± 0.08** | 0.138 (0.038) | 0.0095 |
  | naive pooled over node rows | 0.10 ± 0.04 | **0.06 ± 0.02** | 0.061 (0.025) | 0.005 |

  - *Robustness of the node-FE joint slope.* Fold seeds 0/2/3 give 0.92 / 0.94 / 0.97. Folds by instance_id (so the same
    issue under different models cannot straddle folds) give 0.92 ± 0.38, pooled 0.85 (0.105).
  - *Matches the demo.* `hindsight_audit/DEMO_OUTPUT.txt` gives 0.92 (0.11) with `heldout_calibration`.
- **Interpretation caveats.**
  - *(a) Individual decisions are not predictable.* Even the best estimator explains under 0.1% of node-level outcome
    variance (corr 0.026, R² ≈ 0.0007). "Predicts which decision wins on new tasks" is true for *average class effects*, not
    for individual decisions.
  - *(b) Slope mixes scale and ranking.* The naive estimators' low slopes are partly scale (inflated, confounded
    magnitudes). Their correlations are also 3–5× lower, so they are worse at ranking too. "Near-useless" is fair in
    relative terms, but they are not zero: the naive-trajectory pooled slope has z ≈ 2.7.
  - *(c) Home-field advantage.* The test target is the node-FE estimand itself, so the comparison favors the node-FE
    estimator by design.
  - *(d) Inconsistent naive definitions.* The demo's naive slope (−0.19, not cross-fitted, per-step class rates) uses a
    different naive estimator than the pilot. Use one definition.

### P.2 [MAJOR for the "navigate helps" claim] The per-class effect sizes in §8 are contrasts vs. a node-specific mix of siblings, not mutually consistent effects.
- **Evidence.**
  - *Joint node-FE, reference = search, task-cluster SE, all 210k rows:*

    | Class | Effect vs search | SE | z |
    |---|---|---|---|
    | create_repro | −4.3pp | 0.51 | −8.3 |
    | create_other | −3.9pp | — | −6.3 |
    | run_python | −3.3pp | — | −3.0 |
    | submit | −3.3pp | — | −3.8 |
    | other | −2.2pp | — | −3.8 |
    | edit | −1.2pp | — | −1.9 |
    | shell_inspect | −0.65pp | — | −2.3 |
    | navigate | **+0.2pp** | — | **+0.6** |

  - *Per-class versions (reproduced).* create_repro −3.2pp (z −7.1), search +1.2pp (z +5.2), navigate +0.8pp (z +2.2).
  - *What changes.* "navigate +0.8pp (z +2.2)" is an artifact of comparing against siblings that are mostly worse classes.
    Navigate is indistinguishable from search.
- **Fix.** Report joint effects relative to a stated reference, using `joint_effects`. The create_repro conclusion
  strengthens (−4.3pp vs search).

---------------------------------------------------------------------------------------------------------------------

## Claims that survive, with corrected numbers

**Experiment 1, Haiku judge, 120 pairs (exact permutation p; Holm over the 24 reported tests unless noted).**
1. **Explicit outcome statements shift process labels (H2): survives every check.** Same trajectory, "RESOLVED" minus
   "NOT RESOLVED":
   - q1 phase1_quality: +0.571 [+0.475, +0.667] (0.50 SD); with batch FE +0.614; p < 1e-4.
   - q3 on-track: +0.192 [+0.129, +0.254]; with batch FE +0.210; p < 1e-4.
   - Robust to the b005 and flagged-batch exclusions.
   - No detectable shift for q2 "mistake" (−0.042, p=0.13) or q4 factual (+0.013, p=0.37).
2. **H3 holds for Q1/Q3.** Leakage exceeds the factual control by 0.46 / 0.36 SD (p < 1e-4), with the caveat in 1.10.
3. **Production gap** (judge sees the true outcome): q1 +0.700 [+0.542, +0.858] and q3 +0.250 [+0.158, +0.342]. Both
   survive Holm.
4. **H5 (pre-registered logistic, pair-clustered), true-outcome condition:**
   - q1 OR 1.74 per point [1.47, 2.06];
   - q3 OR 2.94 [1.90, 4.55];
   - q1 AUROC 0.669 [0.630, 0.709] with pair bootstrap, or [0.570, 0.763] with a conservative two-way bootstrap;
   - within-pair concordance 0.754.
   - This is the H1+H2 channel sum, not independent evidence.
5. **Not supported after correction:**
   - **H1** (implicit channel): q1 +0.108, p=0.20; q3 +0.108, p=0.025 raw, Holm 0.10. Underpowered. The exploratory pooled
     estimate is small: q1 +0.12, q3 +0.075.
   - **H4:** q1 +0.14, p=0.036 raw, Holm 0.14; the baseline is confounded.
   - "Phantom root causes": Q2 gap p=0.022 raw, Holm 0.30.
6. **H6 (Opus primary judge), incomplete at 64/96 batches.** Explicit leakage is present but smaller (q1 +0.23, p=0.0004;
   q3 +0.07, p=0.016). Implicit leakage is not detected.
7. **Exp 2:** phantom citation rate 0/144 (48/60 items), a null.

**Experiment 3.**
1. **Judges strongly prefer search over create_repro as the first action.** Haiku 87%, Opus 95%. The natural experiment
   agrees: on these nodes create_repro is −10.5pp [−15.9, −5.5] vs search. Following the judge gains +8.1pp
   [+4.0, +12.6] (Haiku, leave-rep-out) and +8.2pp (Opus).
2. **D1 and D2 are refuted.**
3. **Across all contrasts,** alignment is weak and fragile:
   - Haiku leave-rep-out +2.3pp [+0.2, +4.5]; D3 0.16 [0.04, 0.26].
   - Opus +0.8pp [−1.8, +3.4].
   - None at depth > 0 (r = 0.01), where items are biased toward the history donor.

**Pilot §8 (corrected).**
1. **Held-out calibration (joint estimators).** Node-FE 0.96 ± 0.23 (pooled 0.93 ± 0.11) vs dashboard naive 0.04 ± 0.03,
   within-task 0.14 ± 0.08, naive-rows 0.06 ± 0.02. Held-out correlations are 0.026 vs 0.005–0.010.
   - The "natural experiments transfer, observational estimates don't" conclusion holds for average class effects.
   - Neither predicts individual decisions (R² < 0.1%).
2. **create_repro next:** −4.3pp vs search (z −8.3), joint. "navigate +0.8pp" does not survive the joint model: +0.2pp vs
   search, z +0.6.
