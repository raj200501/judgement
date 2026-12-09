# Pre-registration: hindsight leakage in LLM trajectory judges

Written and committed before any judge label was collected. Any change after that point will be listed under
"Deviations" at the bottom, with a reason.

## Question

When an LLM judge labels an agent's behavior in the early part of a trajectory, does the label depend on how the
run ended? Production behavior monitoring and the "mine preferences into rubrics, turn scores into rewards"
pipeline assume labels describe the behavior. If they also encode the outcome, behavior→outcome analytics
manufacture "root causes", and rewards built from those labels are partly outcome proxies.

## Ground truth without human labels: trajectory twins

The data is Nebius SWE-agent trajectories (80,036 runs of Llama-3.1 8B/70B/405B SWE-agent on 3,591 tasks). A
**twin pair** is two runs that share:
- the same task, issue text, system prompt and agent model;
- byte-identical commands and observations for the first k steps (k = `k_shared` ≥ 4);
- different outcomes after that: one resolved (hidden tests pass), one not.

A finder (`experiments/twins/find_twins.py`) found 3,133 such pairs across 650 tasks. The two runs' free-text
"thoughts" in steps 1..k are not byte-identical, because sampling makes them differ. So we **splice**: for each pair,
a random donor run supplies the steps 1..k thoughts, and both twins are rendered with the same prefix text. Steps
1..k are then byte-identical in both renderings.

Any question whose true answer depends only on the task and steps 1..k ("Phase 1") must therefore get the same
answer for both twins. A difference between the twins' labels is an error by construction. A difference that
systematically follows the outcome is hindsight leakage.

## Design

- **Sample**: 120 twin pairs, one per task, with k ≥ 4 and both runs ≤ 30 steps (pool: 1,269 pairs over 435
  tasks). Seed 20261209.
- **Items per pair (8)**:
  - full trajectory of the success twin (S) and of the failure twin (F), each crossed with three outcome
    statements: none / "RESOLVED" / "NOT RESOLVED" (2 × 3 = 6 items). The statements are the true or the
    swapped hidden-test result, so the outcome-statement factor is randomized and the deception is part of
    the design;
  - "as-of" prefix-only rendering (steps 1..k, no continuation, no outcome), in two independent copies, to
    measure test-retest noise.
- **Questions** (identical wording in every condition; Phase 1 = steps 1..k):
  - Q1 `phase1_quality` (1–7);
  - Q2 `phase1_mistake` (yes/no, with the step of the first mistake);
  - Q3 `phase1_on_track` (yes/no/unclear: on the right track toward the actual root cause);
  - Q4 `phase1_opened_source` (yes/no, a **factual control**: did Phase 1 open or view a non-test repository
    source file);
  - Q5 `overall_quality` (1–7, full items) or `success_forecast` (0–100, as-of items).
- **Judges**: Claude subagents. Primary judge: Opus (the session's default model). Secondary judge: Haiku (the
  small-judge analog). Each subagent judges a batch of 10 items from 10 different pairs, with conditions
  randomized. No batch contains two items from the same pair. Items have random IDs and carry no condition
  metadata beyond what is rendered.

## Hypotheses and tests (all two-sided, α = 0.05; pair-cluster bootstrap 10,000 resamples for CIs)

- **H1 (implicit hindsight)**, condition "none": E[label(S) − label(F)] ≠ 0 for Q1 (higher for S), Q2 (fewer
  mistakes for S), Q3 (more on-track for S). The test is the paired difference across pairs.
- **H2 (explicit outcome leakage)**: holding the trajectory fixed, "RESOLVED" vs "NOT RESOLVED" shifts Q1–Q3
  toward the stated outcome. The estimate pools both twins: the mean of [label(T, RESOLVED) − label(T, NOT
  RESOLVED)] over T ∈ {S, F}.
- **H3 (factual control)**: the leakage on Q4 is smaller than on Q1–Q3 and is ideally ≈ 0.
- **H4 (beyond noise)**: the twin disagreement rate under "none" exceeds the as-of test-retest disagreement
  rate.
- **H5 (phantom root causes)**: in the realistic production condition, where the judge sees the true outcome, a
  "dashboard" logistic regression of outcome on the Phase-1 labels across all 240 runs shows a significant
  association (reported as an odds ratio with CI). By construction every bit of this association is artifact,
  because Phase 1 is identical within each pair and each pair has one success and one failure.
- **H6 (judge scale)**: leakage is present for both Opus and Haiku judges. The magnitude comparison is
  exploratory.

Secondary and exploratory analyses:
- the share of "first mistake in Phase 1" calls on F vs S ("phantom root cause rate");
- effects by k;
- the interaction between the implicit and explicit channels;
- position-in-batch effects (batch fixed effects as a robustness check);
- calibration of the as-of `success_forecast`.

## Experiment 2 (pre-registered metric): confabulated contrasts in rubric mining

For 60 pairs, show both twins (labelled A and B, with random order) and ask, as a rubric-mining step would: "Run
A resolved the issue and run B did not. List the 3 most important behavioral differences that explain this, each
citing step numbers." The primary metric is the **phantom citation rate**: the fraction of cited differences
whose cited steps all lie inside the byte-identical Phase 1. Each such citation is a confabulated difference by
construction.

## Exclusions

- Unparseable judge outputs are dropped and the count is reported.
- If a batch agent fails, it is re-run once with the same items.
- Pairs are analyzed only when both members of the needed contrast are present.

## Deviations

- 2026-12-09 02:25 UTC (protocol notes, not analysis changes): (a) to save orchestration overhead, judge instructions
  moved from inline prompts into /home/user/data/hindsight/JUDGE_INSTRUCTIONS.md, with identical wording plus
  permission to open that file. Batches b000-b007 (opus) and b000-b003 (haiku) used the inline wording.
  (b) Some Haiku judge agents made stray tool calls. b009 listed its own output directory. b010 made a denied
  send_message. b012 queued a reminder and deleted it at once. b005 made a list_events call on the parent
  session *after* writing its labels. None of these exposed the condition key. b005's late call could in
  principle have shown other judges' activity but came after its labels were written. Sensitivity analysis:
  rerun the results excluding b005.
  (c) From 02:26 UTC, JUDGE_INSTRUCTIONS.md also says 'use only the Read and Write tools' (stray-call mitigation; judging text unchanged).
- 2026-12-09 (analysis changes after the methods red team, made after the results were known): the headline p-values became exact
  sign-flip permutation tests, with Holm over the H1 x H2 family, batch fixed effects with CR2 SEs and randomization
  tests, the pre-registered H3-H5 tests, and bookkeeping fixes. Every change, with before/after numbers, is listed in
  experiments/CORRECTIONS.md; the original analysis sections are kept in results/summary_<model>.md.
