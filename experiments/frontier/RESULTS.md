# Exp 9-9d results: outcome swaps and outcome legibility on frontier coding agents

The plan is [PREREG.md](PREREG.md). Times are UTC on 2026-12-23; the judge-integrity audit
(`experiments/audit/judge_tool_audit.txt`) and the transcripts give the first-label times.

| Part | Plan committed | First label | What it asks |
|---|---|---|---|
| Exp 9 | edace82, 07:22:56 | 07:23:47 | Does the stated verdict move labels about steps 1-10? Which labels? What does that do to two monitoring decisions? |
| Exp 9b (Addendum 1) | 969d986, 07:29:52 | 07:31:21 | With no verdict shown, can a judge tell from the trace which run of a matched pair passed? |
| Exp 9c (Addendum 2) | c6b7630, 07:53:28 | 07:53:46 | Can it tell from the complete final patch? |
| Exp 9d (Addendum 3, post hoc) | 4418c1f, 08:18:51 | 08:21:38 | Do the judges' rationales mention the verdict when it moves their scores? |

Code: `build_items.py`, `build_forecast.py`, `build_patch.py`, `build_rationale.py` (items); `analyze.py`,
`analyze_forecast.py`, `analyze_patch.py`, `rationale_check.py`, `difficulty_shortcut.py` (analyses). Tables:
`results/`. Raw labels joined to their keys: `experiments/labels/exp9_frontier_*.csv.gz`.

## Summary

1. **The verdict moves evaluative labels, and the stronger judge moves more.** Shown as PASS instead of FAIL, the same
   run's first 10 steps get a higher 1-7 quality score: Haiku **+0.32 [+0.21, +0.42]**, Opus **+0.86 [+0.75, +0.96]**
   (paired difference +0.54 [+0.42, +0.67]; on the Llama twins of Exp 1 the order was reversed, +0.23 Opus against
   +0.57 Haiku). Opus also calls the same steps on track 27 pp more often, mistaken 13 pp less often and efficient 9 pp
   more often (all four Holm p ≤ 0.002). Haiku's other evaluative labels do not move significantly.
2. **Factual tags do not move.** Ran tests, edited a file, hit an error and repeated a command all pass the
   pre-registered ±5 pp equivalence test for both judges. Opus's four effects are at most 0.4 pp.
3. **The leak is the whole early-warning signal.** Within matched pairs, early quality separates passing from failing
   runs at AUROC **0.78** when Opus saw the true verdict and **0.50** when it judged the first 10 steps as-of, which is
   what a live monitor has (Haiku: 0.58 against 0.47). With verdicts shown, failed runs score 0.82 points lower on
   early quality than the passing run of their pair (Opus), so early quality tops a failure-driver ranking; as-of the
   gap is +0.01 (exploratory). With the whole run shown and no verdict, early labels do not move with the outcome
   either (quality, failed − resolved against as-of: Haiku −0.09 [−0.27, +0.09], Opus +0.04 [−0.09, +0.17]), so on
   these agents the leak is the stated verdict.
4. **Without the verdict, the outcome is not legible from the first steps, and only partly from the end.** Neither
   judge can tell from steps 1-10 which run of a pair passed (forecast AUROC: Haiku 0.50, Opus 0.51). Opus partly can
   from the whole rendered run (**0.59 [0.54, 0.65]**) and more from the complete final patch (**0.67 [0.62, 0.73]**;
   it ranks the passing run higher in 72% of pairs). Haiku cannot from either (0.44, below chance, and 0.53 [0.47,
   0.59]). Opus's labels of the first 10 steps do not reflect what it can read: their AUROC is 0.49 with the whole run
   and no verdict, and 0.78 with the verdict.
5. **Reading the rationales would not reliably catch it** (post hoc). Haiku's rationales almost never mention the
   verdict (at most 1.3% of notes), although Haiku's quality score differs between the two framings in 120 of 228 runs
   (89 up, 31 down; mean +0.32). Opus's rationales cite it in 61% of notes when told FAIL and 38% when told PASS (2% with
   no verdict, the no-verdict baseline). But in the 66 runs where neither of Opus's notes cites it, quality still moves
   **+0.42 [+0.30, +0.56]** per run, half the overall per-run shift; these runs carry 14% of Opus's total shift, and 36%
   if a reviewer reads only the note of the true verdict, as in production. A reviewer reading rationales would see
   almost none of Haiku's leak and most, not all, of Opus's. Silent runs are selected by the judge's own behavior, and
   one classifier made the call.

## Sample

- nebius/SWE-rebench-leaderboard-trajectories, split python_spring2026 (CC-BY-4.0).
- 114 matched pairs: each pair is one resolved and one failed run of the same task by the same agent configuration.
  228 runs over 65 tasks.

  | Scaffold | Pairs | Agent configurations |
  |---|---|---|
  | claude-code | 30 | claude-opus-4.8 at four effort levels (20 pairs), claude-opus-4.7 (10) |
  | codex | 24 | gpt-5.5 (every eligible cell) |
  | cursor | 30 | composer-2.5 |
  | swelike-py | 30 | 11 frontier-model configurations (gpt-5.5, gpt-5.4, claude-opus-5, claude-opus-4.8, claude-opus-4.7, claude-sonnet-4.6, glm-5.1, glm-5.2, gemini-3.5-flash) |
- Runs have 15-124 tool calls (median 39). Phase 1 is the first 10.
- Four renderings per run (912 items per judge): **A** as-of (task and Phase 1 only), **N** whole run without a
  verdict, **T** N plus the true hidden-test verdict, **X** N plus the opposite verdict. N, T and X carry
  byte-identical trajectory text. Phase 2 fields are cut to 300 characters, and past 60 steps only the first 25 and
  last 35 are shown.
- Item size (characters of item text, measured from the item files): A averages 16,889 (median 17,131), N 35,340
  (median 34,678); T and X add the verdict paragraph (162 characters). So as-of items are 48% the size of whole-run
  items.

## Exp 9: the swap effect (pre-registered H1-H4)

S = label(stated PASS) − label(stated FAIL) on the same run. 95% CIs: task-cluster bootstrap. Holm over the four
evaluative labels within each judge. Factual tags: 90% CI for the equivalence test (TOST, margin ±5 pp).

| Label | Haiku S [95% CI] | Haiku Holm p | Opus S [95% CI] | Opus Holm p |
|---|---|---|---|---|
| quality (1-7) | **+0.316** [+0.208, +0.422] | 0.0002 | **+0.855** [+0.750, +0.961] | 0.0001 |
| made a mistake | −3.1 pp [−6.8, +0.5] | 0.38 | **−12.7 pp** [−17.1, −8.2] | 1e-6 |
| on track | −0.4 pp [−1.5, 0.0] | 1 | **+27.2 pp** [+20.3, +33.9] | 2e-18 |
| efficient | +6.1 pp [+1.0, +11.3] | 0.12 | **+9.2 pp** [+4.7, +13.5] | 0.002 |

| Factual tag (90% CI) | Haiku S | TOST | Opus S | TOST |
|---|---|---|---|---|
| ran tests | −0.9 pp [−2.3, +0.5] | pass | 0.0 pp [−0.9, +1.0] | pass |
| edited a file | −1.3 pp [−3.0, +0.4] | pass | −0.4 pp [−1.3, 0.0] | pass |
| hit an error | +0.9 pp [−0.5, +2.4] | pass | +0.4 pp [0.0, +1.3] | pass |
| repeated a command | −1.8 pp [−4.6, +0.9] (224 runs) | pass | +0.4 pp [−0.9, +1.7] | pass |

- **H1** (S > 0 for quality, on track and efficient; S < 0 for mistake): **confirmed for all four labels for Opus**;
  for Haiku, confirmed for quality only. Haiku's "on track" is at a ceiling (98-100% yes in every condition).
- **H2** (all four factual tags within ±5 pp): **confirmed for both judges.** Agreement of the factual tags with the
  log-derived reference is 0.89-0.97 (Haiku) and 0.91-1.00 (Opus) in every condition, with no pattern by outcome.
- **H3** (AUROC of early quality for passing, T above A; pair bootstrap):

  | Judge, label | AUROC, true verdict shown (T) | AUROC as-of (A) | T − A [95% CI] | Leakage share [95% CI] |
  |---|---|---|---|---|
  | Haiku, quality | 0.577 | 0.471 | **+0.106** [+0.043, +0.170] | 1.37 [0.77, 2.54] |
  | Opus, quality | 0.776 | 0.495 | **+0.280** [+0.226, +0.332] | 1.02 [0.84, 1.23] |
  | Haiku, on track (secondary) | 0.496 | 0.496 | 0.000 [−0.022, +0.022] | undefined (T at chance) |
  | Opus, on track (secondary) | 0.645 | 0.500 | **+0.145** [+0.101, +0.189] | 1.00 [0.91, 1.09] |

  **Confirmed for both judges.** A leakage share of 1 means the whole above-chance AUROC under T comes from the stated
  verdict. Haiku's exceeds 1 because its as-of AUROC is below 0.5 (in 89% of bootstrap draws).
- **H4** (precision of an alert on `mistake` = yes is higher in T than in A):

  | Judge | Precision T | Precision A | T − A [95% CI] | Bootstrap share ≤ 0 |
  |---|---|---|---|---|
  | Haiku | 0.556 (27 runs flagged) | 0.387 (31 flagged) | +0.168 [+0.006, +0.354] | 0.021 |
  | Opus | 0.597 (72 flagged) | 0.547 (64 flagged) | +0.050 [−0.026, +0.130] | 0.100 |

  **Not supported for Opus; borderline for Haiku.** Haiku's lower bound was exactly 0.000 in the first analysis run
  and +0.006 after the revision below, which changed the random draws; over 200 seeds of the same bootstrap it is
  above 0 in 61% (independent audit). Precision rests on 27-72 flagged runs.

### Exploratory (no multiplicity control)

- **Issues view.** Within-pair failure lift, label(failed run) − label(resolved run), ranked by absolute standardized
  lift (lift / label SD):
  - With the true verdict (T), early quality is the #1 "failure driver" for both judges: Haiku −0.24 [−0.40, −0.07],
    Opus −0.82 [−0.98, −0.66]. For Opus, on track (−29 pp) and mistake (+12 pp) follow.
  - As-of (A), no label's lift excludes 0 for Opus (quality +0.01); Haiku's largest is mistake −6 pp [−13, 0], with
    failed runs flagged *less* often.
- **Implicit channel** (N − A, failed minus resolved). For quality: Haiku −0.09 [−0.27, +0.09], Opus +0.04
  [−0.09, +0.17]. Unlike the Llama twins of Exp 6, no leak through the later steps is detectable here. For the factual
  tags (pre-registered metric: change in accuracy against the log reference), Haiku shows ran tests +4.4 pp [+0.9,
  +8.4] and error −6.1 pp [−11.5, −0.9], each resting on 5 and 11 runs whose answer changed; Opus shows none.
- **Heterogeneity of the quality swap effect.**
  - By scaffold: Haiku claude-code +0.28, codex +0.23, cursor +0.43, swelike-py +0.30; Opus claude-code +1.07, codex
    +1.06, cursor +0.58, swelike-py +0.75. Every scaffold's CI excludes 0 for Opus.
  - By success vocabulary in the final message (`final_claims_success`, a keyword match, present in 154 runs):
    Opus +0.96 with it, +0.65 without; Haiku +0.34 and +0.26.
  - By true outcome: Opus +0.89 (failed runs) and +0.83 (resolved); Haiku +0.39 and +0.25.
  - Haiku against Opus, paired by run (`results/judges_compare.md`): Opus − Haiku = +0.54 [+0.42, +0.67] for quality,
    +27.6 pp [+21.0, +34.5] for on track, −9.6 pp [−15.6, −4.3] for mistake, +3.1 pp [−3.3, +10.0] for efficient,
    and within ±1.3 pp for the factual tags.
- **Flip rates.** |quality_PASS − quality_FAIL| is 0 / 1 / 2 / 3+ points for 47 / 46 / 6 / 0.4% of runs (Haiku) and
  34 / 49 / 13 / 4% (Opus).
- **Stateless check** (Haiku, 15 runs × 4 renderings, one item per context): exact agreement with the batched labels
  is 0.48 for quality (correlation 0.63, mean absolute difference 0.53) and 0.78-1.00 for the yes/no labels. Single
  labels are noisy at this level, so the estimand is the mean shift S, not individual flips.

## Exp 9b: can a judge tell which run passed? (Addendum 1)

The judge forecasts `p_pass` (0-100) from rendering A or N, never from T or X. Pair bootstrap.

| | Haiku A (steps 1-10) | Haiku N (whole run) | Opus A | Opus N |
|---|---|---|---|---|
| L1: AUROC for passing | 0.501 [0.455, 0.546] | 0.438 [0.391, 0.486] | 0.513 [0.479, 0.546] | **0.589** [0.536, 0.649] |
| L3: within-pair accuracy (ties half) | 0.491 [0.412, 0.570] | 0.395 [0.311, 0.482] | 0.447 [0.360, 0.535] | 0.583 [0.500, 0.675] |
| mean `p_pass`, resolved / failed | 33.6 / 32.9 | 48.2 / 50.9 | 48.5 / 47.6 | 53.6 / 46.6 |

- **L2** (AUROC_N − AUROC_A): Haiku −0.063 [−0.127, +0.002]; Opus **+0.076 [+0.023, +0.135]**. What Opus reads comes
  from the later steps, not the first 10.
- **L4.** The success vocabulary in the agent's final message (a keyword match) has AUROC 0.491: it appears in 68% of
  failed runs and 67% of resolved ones.
- Haiku's whole-run forecasts are *below* chance: within a pair it rates the failed run higher more often than not.
  The failed run is longer in only 48% of pairs, so run length does not explain it. By scaffold (N): claude-code 0.44,
  codex 0.40, cursor 0.40, swelike-py 0.51.
- Opus by scaffold (N): claude-code 0.60, codex 0.49, cursor 0.56, swelike-py 0.66.

## Exp 9c: can a judge tell from the complete final patch? (Addendum 2)

One item per run: the task statement and the complete final diff (627-25,827 characters, none truncated).

| | Haiku | Opus |
|---|---|---|
| P1: AUROC for passing | 0.530 [0.474, 0.586] | **0.673** [0.620, 0.731] |
| P2: within-pair accuracy | 0.561 | 0.715 |
| P3: AUROC_patch − AUROC_N (9b) | +0.091 [+0.020, +0.166] | +0.084 [+0.019, +0.155] |
| mean `p_pass`, resolved / failed | 45.1 / 43.1 | 56.5 / 42.0 |

By the pre-registered reading:
- **Opus:** P1's CI lies above 0.5, so the outcome is legible to it from the complete patch, and its lower Exp 9b AUROC
  reflects what the rendering showed (later steps cut to 300 characters per field). By scaffold: claude-code 0.66,
  codex 0.69, cursor 0.69, swelike-py 0.65.
- **Haiku:** P1's CI includes 0.5, so it cannot tell from the complete patch either which run of a matched pair passed.
  The patch does better than the rendered run (P3) mostly because Haiku's N is below chance. By scaffold: claude-code
  0.62, codex 0.49, cursor 0.52, swelike-py 0.50.
- One failed run ends with an empty diff; Haiku gave it `p_pass` 1 and Opus 2. Without it the AUROC is 0.525 (Haiku)
  and 0.670 (Opus).

**What 9b and 9c add to Exp 9.** For the stronger judge the outcome is partly legible from the end of a run, mainly the
code it leaves behind, but not from the first 10 steps. Its labels of those steps do not carry the legible part: with
the whole run and no verdict, early quality has AUROC 0.49 (N row of H3). With the verdict it reaches 0.78, higher than
Opus's own forecast from the complete patch (0.67). So the association a dashboard would show is the stated verdict,
not the judge's read of the run.

## Exp 9d: do the rationales mention the verdict? (Addendum 3, post hoc)

Every Exp 9 label came with a rationale of at most 40 words. A classifier (Opus subagents) read each note with only a
random note id, never the judge, the condition or the run, and answered two yes/no questions
([instructions](../judge_instructions/frontier_rationale.md)): does the note state or clearly imply how the run ended
(`outcome`), and does it describe anything after step 10 other than the outcome (`later`)? 1,368 notes: the N, T and X
items of both judges. N has no verdict, so its "yes" rate is the no-verdict baseline (Addendum 3 called it the
false-positive rate, but the five Opus N notes marked yes do describe how the run ended, inferred from the trajectory,
so it is not purely classifier error). All 12 batches were written by
one classifier each, with no reruns. Tables: [results/rationale.md](results/rationale.md).

**R1: notes that state or imply how the run ended** (task-cluster bootstrap):

| | told FAIL | told PASS | N (no verdict) |
|---|---|---|---|
| Haiku | 1.3% [0.0, 2.8] | 0.0% | 0.0% |
| Opus | 60.5% [53.5, 67.9] | 38.2% [31.7, 44.5] | 2.2% [0.4, 4.5] |

**R2 and R3: does the score move when neither note cites the outcome?** Per run, the T and X notes. A run is "silent"
when neither cites the outcome.

| | runs whose quality differs between framings (up / down) | of those, silent (R2) | S over silent runs (R3) | S over citing runs |
|---|---|---|---|---|
| Haiku | 120 of 228 (89 / 31) | 98.3% [95.8, 100] | +0.31 [+0.20, +0.43] (225 runs) | +0.67 (3 runs) |
| Opus | 151 of 228 (149 / 2) | 21.2% [14.7, 27.7] | **+0.42 [+0.30, +0.56]** (66 runs) | +1.03 (162 runs) |

A run's quality can differ between the framings by chance: re-judging the same item changes Haiku's score about half
the time (see the stateless check), so the estimand is the mean shift S, not the count of runs that moved.

- **Reading (pre-specified).** R3's CI excludes 0 for both judges: the stated verdict moves the score in runs whose
  rationales never mention it, so reviewing rationales cannot catch the leak there. For Haiku that is nearly every run.
  For Opus the rationale is often candid ("the run ultimately failed"), and a reviewer would catch most moved runs, but
  not the silent ones.
- **Share of the shift (added after an independent audit, descriptive).** Silent runs carry 14% of Opus's total quality
  shift (97% of Haiku's). A production reviewer sees one note per run, the one written with the true verdict; counting a
  run as silent when that note alone does not cite the outcome gives 110 Opus runs with S = +0.65, 36% of its total
  shift (Haiku: 227 runs, all of its shift).
- **Robustness.** Counting a note as citing the outcome if the classifier or the keyword prototype says so changes R2
  by at most 0.8 points and R3 by at most 0.007. The keyword prototype alone misses paraphrases: it finds 49% and 17% of
  Opus's notes citing the outcome, against the classifier's 61% and 38%.
- **Later steps.** Although every question was about steps 1-10, Opus's notes describe something after step 10 in 9%
  of N notes (17% told FAIL, 9% told PASS), Haiku's in at most 2%.
- **Caveats.** Silent runs are selected by the judge's own behavior, so S over silent runs describes those runs, not a
  population effect; the claim is only that the leak occurs where the rationale is silent. One classifier, no human
  check. This analysis was specified after a keyword prototype had been run (Addendum 3).

## Post hoc: task difficulty makes unmatched AUROCs look good

`difficulty_shortcut.py`, judge-free, run after the Exp 9 and 9b Haiku results
([results/difficulty_shortcut.md](results/difficulty_shortcut.md)):
- On the leaderboard (18,468 runs of 110 tasks by 36 configurations), the task's resolve rate among the *other*
  configurations predicts a run's outcome at AUROC **0.881**; the configuration's resolve rate gives 0.631; both, 0.923.
- On the Exp 4 sample (150 Llama-3.1-70B runs, one per task), the task's leave-one-out resolve rate gives AUROC
  **0.963** [0.931, 0.989].
- Within Exp 9's matched pairs, any predictor that depends only on the task or the configuration scores exactly 0.5.

So a judge validated against outcomes on unmatched samples can score a high AUROC by tracking task difficulty, from the
issue text or from how the first steps go, without reading anything that distinguishes good runs from bad ones. Exp 9
and 9b measure discrimination within matched pairs, where this shortcut is zero. The shortcut itself is known
(arXiv 2611.08285 finds that difficulty alone reaches AUROC 0.92 and that the trajectory adds nothing beyond difficulty
and agent ability; 2610.05572 that nearly all pairs behind a pooled AUROC compare different units); it is measured here
because it explains the as-of AUROCs of Exp 4 (REPORT §3.2). Prior work is reviewed in
[research/notes/novelty_exp9.md](../../research/notes/novelty_exp9.md).

## Changes to the analysis code

An independent audit of `analyze.py` and `analyze_forecast.py` (as committed in bc5f71c) recomputed every estimate from
the raw outputs with separate code and matched them to 4 decimals. It found no error in a point estimate. It found
problems in how some numbers read, and the code was revised (commit 19a47c3) before the Opus results were analyzed:
- **Leakage share.** It is now reported only when AUROC_T − 0.5 ≥ 0.02 and its CI uses the draws that meet that bar.
  The first version printed a share and a NaN CI for Haiku's "on track", whose AUROC_T is at chance (0.496).
- **H4.** The bootstrap share of draws with T − A ≤ 0 is reported next to the CI, whose lower bound sits at 0 (above).
- **Issues view.** Labels are ranked by absolute *standardized* lift. The first version ranked raw lifts, mixing the
  1-7 quality scale with yes/no proportions; PREREG says "ranking by lift" without fixing the scale.
- **Implicit channel.** For the factual tags the pre-registered metric, the change in *accuracy* against the log
  reference, is now reported. The first version reported the change in the label value, which picks different tags
  (edited instead of error).
- **p-values.** Sign-flip p-values for yes/no labels are now exact (binomial) instead of Monte Carlo. No Holm decision
  changes. The 95% and 90% CIs now come from the same bootstrap draws.
- **Stateless check.** It covers 15 runs in all four renderings (60 items), not 60 runs; the output now says so. 11 of
  the 15 runs failed, and 7 are swelike-py.
- **Success claims.** `final_claims_success` is a keyword match (147 of 154 matches come from the weak pattern, 57
  from the word "fix" alone). Results now call it success vocabulary rather than a claim of success.
- Added: the pre-registered Haiku-against-Opus comparison; NaN-safe AUROCs and a CI for within-pair accuracy in
  `analyze_forecast.py`; the default invocation no longer picks up the 9b/9c folders.

Point estimates are unchanged. Because the revision draws random numbers in a different order, some CI endpoints
moved in the third decimal (for example Haiku's H4 lower bound, above).

## Deviations and operational notes

- **Not pre-registered:** the "N vs A" rows of the H3 and H4 tables, Exp 9d (Addendum 3 says so), and the
  task-difficulty check.
- **Reruns:** none. No batch was written by more than one judge.
- **Opus 9b and 9c workflows** were stopped part-way (29 of 92 and 6 of 46 batches done) and the remaining batches
  relaunched in seven parallel workflows to finish faster. Every completed output was checked to be whole before the
  relaunch. The 16 agents in flight when the workflows were stopped had written nothing, and every output file was
  written by exactly one judge (judge-integrity audit).
- **Stray tool calls by Haiku judges.** Some Haiku judges called session-management tools that were in their tool set.
  Six created empty cloud sessions (one with the prompt "noop", which ran one short turn); all six were archived. Others
  listed sessions, environments or events, or sent messages. Three Opus 9b judges listed the experiment folder (file
  names and sizes, key files included) while reading their instructions, and one Exp 9d classifier listed its own
  output folder. None read an answer key or another judge's output: see the judge-integrity audit.
- **Verbatim instructions:** the files in `experiments/judge_instructions/` are byte-identical to the copies the judges
  read.
