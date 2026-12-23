# Free experiments hidden in agent logs: catching phantom failure drivers and auditing agent judges without labels

*A research report on Judgment Labs' thesis that production data is the highest-signal source for improving agents.
It uses public trajectory datasets only, Claude models as LLM judges, and no paid APIs. Every judge experiment was
pre-registered before its labels were collected, except one labeled post hoc check (Exp 9d), whose plan was committed
before its classifier ran.*

**Summary.** Agent analytics ask what makes runs fail, using labels and behaviors that are themselves shaped by how
runs end. We measure three ways this invents causes, each with a control built from the logs themselves (as-of views,
outcome swaps, landmarks and negative controls work on any log; twins, branch points and matched pairs need repeated
runs of the same task; §7). (1) **Claude judges read the ending into labels about early steps.** On 114 matched pairs of
frontier coding-agent runs (Claude Code, Codex, Cursor and a SWE-agent-style harness; each pair one passed and one
failed run of the same task by the same agent), showing a run as PASS instead of FAIL raises the 1-7 quality score of
its first 10 steps by +0.21 (Haiku) and +0.74 (Opus) when each item is judged in its own call, and by +0.32 and +0.86
when five items share a judge's context, while factual tags about the same steps stay within ±5 pp (all four for Opus;
three of four for Haiku under single calls). With the verdict shown, early quality separates passing from failing runs
at AUROC 0.77 (Opus, single call); judged as-of, as a live monitor sees the run, 0.50. Without the verdict neither
judge forecasts the outcome from the first 10 steps, and showing the rest of the run without the verdict does not
detectably shift their early-step quality scores differently for passed and failed runs on these pairs: for frontier
agents the only leak detected on quality is the stated verdict. Opus partly reads the outcome from the final patch
(AUROC 0.67), but its early-step labels do not reflect that until it is told, and the judges' rationales often leave
out the verdict that moved them. On a Llama-3.1 SWE-agent, early steps with the same commands and observations, shown
as byte-identical text, get different scores depending on how the run ended even when no outcome is stated (470 twin
pairs: Haiku +0.19, Opus +0.26), and for Haiku neither removing the agent's narration nor telling the judge to ignore
the outcome removes the leak. Only as-of rendering does, by construction. (2) Long runs give any label more chances to
fire: in 74,277 Llama-3.1-70B SWE-agent runs, a coin-flip label is a significant failure driver in 200 of 200 draws,
even within task, and landmarking removes it. (3) Failing runs produce their own symptoms: success words in the final message, which cannot change the test
result, top a Llama agent's driver list even within task; provable-null negative controls detect this. Branch points,
where sibling runs share a history and then sample different actions, act as a label-free referee. For a Llama-3.1
SWE-agent, their class-effect estimates are calibrated on held-out tasks (slope 0.85-0.96, against 0.04-0.14 for
dashboard-style estimates; the held-out target is the branch-point estimand itself), and they show that writing a
reproduction script instead of searching lowers its resolve rate by 4.4 pp where it chooses between the two
(exploratory: first seen in an unregistered pilot on the same runs). For a
stronger agent (Qwen3-Coder on OpenHands) branch effects are small and show no transferable signal (held-out slope
0.07 ± 0.30). Every number below comes from a committed script; the audit trail is in
[§9](#9-reproducibility-and-audit-trail).

---

## TL;DR

1. **On frontier coding agents, the stated verdict drives early-step judge scores** (Exp 9-9e, §3.5; pre-registered
   except 9d and the task-difficulty check).
   - The same run shown as PASS instead of FAIL, each item judged in its own call (Exp 9e): quality of steps 1-10
     **+0.21** (Haiku) and **+0.74** (Opus) on a 1-7 scale; Opus also moves on-track (+25 pp) and "made a mistake"
     (−9 pp). On these traces the stronger judge leaks more (paired difference +0.52 [+0.38, +0.66]); on the Llama
     twins of Exp 1 it leaked less (+0.23 vs +0.57).
   - Judging five items in one context, as Exp 9 did, made the effect larger: +0.32 and +0.86. By the pre-registered
     rule, Opus's extra +0.12 [+0.01, +0.21] is reported as a context effect of batching (CIs not corrected across the
     eight labels; Haiku's +0.10 [−0.04, +0.25] is not significant).
   - Four factual tags about the same steps (ran tests, edited a file, hit an error, repeated a command) stay inside a
     pre-registered ±5 pp equivalence margin for both judges in the batches and for Opus under single calls; under
     single calls Haiku's "repeated a command" misses by a hair (−2.2 pp, 90% CI [−5.05, +0.84]).
   - The dashboard consequence: on matched pairs, early quality separates passing from failing runs at AUROC **0.77**
     with the verdict shown (single call; 0.78 batched) and **0.50** as-of (Opus; Haiku 0.59 and 0.47). With verdicts
     shown it is the top "failure driver"; as-of, the pair's two runs score the same on average (failed − resolved:
     Opus +0.01 [−0.13, +0.15], Haiku +0.10 [−0.04, +0.23]; an exploratory ranking).
   - With the whole run shown but no verdict, early quality does not detectably move with the outcome on these pairs
     (failed − resolved, against as-of: Haiku −0.09 [−0.27, +0.09], Opus +0.04 [−0.09, +0.17]). Opus's interval rules
     out a shift the size of its Llama-twin leak below (0.26 points); Haiku's does not rule out its own (0.19). Two of
     Haiku's factual tags shift a little with the outcome (accuracy: ran tests +4.4 pp, hit an error −6.1 pp;
     exploratory).
   - Without the verdict, neither judge can tell from the first 10 steps which run of a pair passed (forecast AUROC
     0.50 Haiku, 0.51 Opus). Opus partly can from the end of the run (0.59 from the whole run, 0.67 from the complete
     final patch); Haiku cannot (0.44 and 0.53). For both judges, the early-step labels carry the outcome only when
     told.
   - The judges' rationales do not reliably show the leak (post hoc): Haiku's almost never mention the verdict, and
     where neither of Opus's two notes on a run does, its quality score still moves +0.42 [+0.30, +0.56] (66 of 228
     runs, carrying 14% of Opus's total shift; 36% if only the note written with the true verdict is read).
   - On unmatched runs, task difficulty alone predicts the outcome at AUROC 0.88 with no judge (a known shortcut), so a
     judge's AUROC against outcomes should be measured within matched pairs.
2. **Logs of repeated agent runs contain free controlled experiments.**
   - **Trajectory twins:** two runs of the same task whose first *k* commands and observations are byte-identical, and
     which then end differently. Their reasoning text differs, so both are rendered with one twin's reasoning; any
     label about those *k* steps must then come out the same for both.
   - **Branch points:** sibling runs share an identical history of commands and observations, then sample different
     next actions. At the first step the history is just the prompt, so the choice is randomized by sampling alone.
   - We turn both into **label-free instruments**: an invariance audit for judge labels, and a causal referee for
     behavior analytics and judges.
3. **On an open-weight agent, twins show the leak even when no verdict is stated** (Llama-3.1 SWE-agent, §3.1-3.4).
   - Told how the run ended, Haiku rates the identical early steps +0.57 higher on a 1-7 quality scale and +19 pp more
     "on track"; Opus moves less there (+0.23, +6 pp; an exploratory comparison).
   - Told nothing, both still shift the same steps (470 pairs, pre-registered): Haiku +0.19 quality and +9.4 pp "on
     track" (Holm p = 1e-4), Opus +0.26 and +6.2 pp (Holm p ≤ 4e-5). Same-outcome placebo twins disagree on "on track"
     about half as often (11.5% vs 20.3%, Haiku).
   - On ordinary runs, disclosing the outcome inflates the AUROC of early-step labels by +0.09 to +0.10 for Haiku (32-45%
     of their apparent signal) and +0.06 to +0.07 for Opus (17-32%).
   - Stripping the agent's narration after the prefix leaves a significant leak (Exp 7, Haiku), and so does telling the
     judge to ignore the outcome (Exp 8, Haiku): it cut the stated-verdict leak on quality by about a quarter and made no
     detectable change to the implicit one.
   - Only an as-of rendering, truncated at the step being labeled, removes the leak by construction.
4. **For a Llama SWE-agent, natural experiments are calibrated where dashboards are not** (§5).
   - Out-of-sample calibration of branch-point class effects: slope **0.85-0.96**; dashboard-style estimates **0.04**
     (naive) and **0.14** (within-task).
   - **Reproduce-first reversal.** For a Llama-3.1-70B SWE-agent, writing a reproduction script as the next action, as its
     own prompt tells it to, *lowers* the resolve rate by **4.4 pp [2.8, 6.2]** compared with searching. At those decision
     points the agent still picks it 52% of the time.
   - For a stronger agent, Qwen3-Coder-480B on OpenHands, branch effects are small and class effects show no
     transferable signal (held-out slope 0.07 ± 0.30).
5. **Judge-free phantom drivers** (§4).
   - **Immortal steps.** Failing runs are longer, so a coin-flip label that fires on 1% of steps is a significant
     "failure driver" in **200 of 200** draws, even with within-task fixed effects (−2.1 pp, z ≈ −8). Landmarking flags
     it in 2 of 200.
   - **Provable nulls.** Nothing after the agent's last potential write can change the test result. Yet for the Llama
     agent, success words in the final message rank #1 by z among 25 within-task "drivers" (+6.9 pp, z = 16). For
     frontier agents the within-task effects are small: 0 of 9 flagged.
6. **Judges, checked against the referee** (§5.4, §6).
   - Outcome-blind judges choosing between sibling next actions have weak causal skill: following them gains Haiku
     **+4.1 pp [+1.4, +6.9]**, Opus **+2.3 pp [−0.6, +5.2]** (precision-weighted, with leave-representative-out ground
     truth, both adopted after the results; as first computed, +2.7 [+0.8, +4.7] and +2.2 [+0.3, +4.1]). Almost all of it comes from one
     choice, search over writing a repro script, where the natural experiment agrees.
   - Side-by-side rubric mining on twins cited no difference located only inside the identical prefix: **0 of 180**
     (one Opus miner, 60 pairs; 21 also cited a prefix step alongside later ones, and whether the differences were true
     was not checked).

**What to ship**, detailed in [§7](#7-what-this-means-for-judgments-pipeline):
- an *as-of* rendering mode for process labels, and factual tags as the default index;
- a *twin invariance audit* and an *outcome-swap audit* for any judge;
- judge validation on *matched pairs* rather than pooled AUROCs;
- *landmarked* impact estimates for Issues;
- *negative controls* derived from tool semantics;
- a branch-point *causal-validity column* next to judge agreement.

The toolkit `hindsight_audit/` implements the instruments as a Python package with a command-line tool and trace
adapters (§8).

**Terms used throughout.**
- *As-of view*: a run rendered only up to the step being labeled, with the outcome and anything that reveals the ending
  removed. It is what a live monitor sees.
- *Outcome swap*: the same trajectory shown once with the true verdict and once with the opposite one. S is the label
  under "passed" minus the label under "failed".
- *Matched pair*: one passed and one failed run of the same task by the same agent configuration.
- *Trajectory twins*: two runs of the same task whose first k commands and observations are byte-identical and which
  end differently; both are rendered with one twin's reasoning for those steps.
- *Branch point*: a step where sibling runs share an identical history and then sample different next actions.
- *Phantom driver*: a behavior that looks like a cause of failure only because of how runs end.
- *Landmark contrast*: eventual success of runs that showed a behavior by step t−1 against those that did not, among
  runs still running at step t.
- *Provable-null control*: a behavior that cannot change the outcome, such as anything after the last write the tests
  can see. A method that calls it a driver is biased.
- *Leakage share*: the share of a label's above-chance AUROC that disappears when the label is made as-of.

---

## 1. Why this matters for Judgment Labs

Judgment's pipeline turns production agent traces into improvement signal:
1. capture trajectories;
2. bucket scenarios;
3. let judges and an Issues agent label behaviors and group failures by root cause;
4. mine preferences into rubrics;
5. turn scores into rewards.

Their public docs describe session-level judges and an Issues agent that reads whole traces after the fact. Session
scoring runs "after inactivity", over the whole session, so the judge reads how the session ended
(research/notes/novelty_hindsight_exchange_rates.md). How explicit that ending is depends on the feature:

| Feature | What the judge sees of the outcome | Closest condition here |
|---|---|---|
| Live guardrails, online span-level judges | Nothing: the outcome does not exist yet | As-of: no leak by construction |
| Session scoring after inactivity | The ending is in the trace (test output, errors, the user's reaction): often salient, rarely an explicit verdict | Between no verdict and a stated verdict |
| Issues and root-cause triage, rubric mining from failures | Told, or selected on, failure | Stated verdict |
| Judges fed external feedback (CI, ratings) | The outcome itself | n/a |

Judging a session once it is over is natural. But it opens three failure points.

| Stage | Failure mode | Measured here |
|---|---|---|
| Process labels (judges, Issues) | Labels about early steps absorb the ending, through the stated verdict and through what the later steps show | Exp 1, 4, 6, 7, 8, 9 |
| Driver analytics ("what predicts failure") | Outcome-informed labels used to explain the outcome are circular. Exposure length biases any label that can fire at any step toward looking harmful (even a coin-flip label is flagged as a failure driver). Reverse causation makes behaviors that cannot matter look like drivers. For the Llama agent, within-task fixed effects remove none of these (they shrink the last two): the leak is within-pair, and exposure and stopping vary within task. For frontier agents, provable-null effects within config × task were small (0 of 9 flagged, against 3 of 9 with config effects only) | Exp 1 (H5), Exp 4, §4.1, §4.2 |
| Rubric/reward validation | Agreement-based validation cannot tell whether a rewarded behavior *causes* success, and a widely recommended practice (reproduce first, which the agent's own prompt instructs) is causally negative at create_repro-vs-search decision nodes for one agent (Llama-3.1-70B SWE-agent). Validation against outcomes on unmatched samples is dominated by task difficulty, a known shortcut: task identity alone predicts success at AUROC 0.88-0.96 here (a post hoc, judge-free check) | Natural experiments, Exp 3, Exp 5, Exp 9b, task-difficulty check (§3.5) |

**Why it matters for rewards.**
- Process rewards exist to credit individual steps, rather than paying every step for the luck of the whole run.
- A process label that absorbs the ending gives byte-identical steps different rewards depending on how the run ended.
  That reintroduces the credit-assignment problem process supervision was meant to solve.
- The twin gap measures this directly. On identical steps the reward difference should be exactly zero.

The good news is the thesis itself. Production data, stored the way Judgment's TrajectoryStore stores it, can expose the
twins and branch points needed to test all three, with no labels and no extra rollouts, whenever the logs hold repeated
runs of the same task. The join must key on commands and observations, not on whole assistant messages, whose sampled
reasoning differs between twins. TrajectoryStore keeps content-hashed items, with each LLM call's input as an ordered list of
hashes, so runs that share an identical prefix share the same hash sequence; the cross-run twin join is our inference. We
showed this on public SWE-agent benchmark datasets. How many such controls real production traffic contains is untested,
especially for strong agents, which branch less.

## 2. Two free instruments

**Twin invariance audit (gold-free).**
- Let L be any label defined on the prefix h_k (steps 1..k): "was Phase 1 good?", "was the agent on track after step k?".
- For twins, h_k is identical, so L(twin S) − L(twin F) must be 0. Any systematic difference is leakage from the suffix
  or the outcome into a label that claims to be about the prefix.
- Real twins differ in their reasoning text, so we splice one donor's reasoning into both renderings. The displayed Phase 1
  is then byte-identical, which the red team verified for all 8 renderings (6 full, 2 as-of) of each of the 120 Exp 1
  pairs.
- Data: nebius/SWE-agent-trajectories (Llama-3.1 SWE-agent, 80k runs) has 3,133 twin pairs (k ≥ 3) over 742 contexts.

**Branch-point natural experiments (causal referee).**
- At a node where sibling runs share an identical history of commands and observations and then sample different
  actions, the action is as-if randomized given that history. Earlier reasoning text can differ at depth > 0, so
  identification is exact only at depth 0.
- The outcome difference between branches estimates that action's causal value *for this agent at this state*.
- We fit node fixed effects jointly across action classes, and cluster standard errors by task.
- Identification is cleanest at depth 0, where the history is the identical prompt. 256 of 257 create_repro|search nodes
  in the Llama data are at depth 0.
- We include **all** nodes, never only those with mixed outcomes: that filter conditions on the outcome and inflated
  effects 2.5-3x in our pilot.

## 3. Outcome leakage: the judge's hindsight

**Is this "bias"? It is leakage.**
- A Bayesian judge *should* update its belief about early-step quality after learning the outcome. The red team found
  that the data cannot tell this apart from rational updating, and that parts of it fit the Bayesian account
  (research/notes/redteam_interpretation.md, issue 1).
- The problem is using such labels to *explain* outcomes. A label that saw the outcome cannot be evidence about what
  caused it.
- The twin design makes this exact: the label is demonstrably not a function of the steps it claims to describe.

### 3.1 Exp 1: twins (120 pairs, 960 items per judge; pre-registered in experiments/hindsight/PREREG.md)
Each pair is rendered three ways: no outcome, "RESOLVED", and "NOT RESOLVED". There are also two as-of copies. Numbers
are corrected per the methods red team: exact permutation p-values, Holm correction across the reported family, and batch
fixed effects.

| Haiku judge | Effect (95% CI) | Status |
|---|---|---|
| Explicit swap ("RESOLVED" − "NOT RESOLVED"), same trajectory: Phase-1 quality (1-7) | **+0.571 [+0.475, +0.671]**; +0.614 with batch FE; p < 1e-4 | survives everything |
| Same: Phase-1 "on track" | **+0.192 [+0.133, +0.254]**; p < 1e-4 | survives |
| Same: "made a mistake in Phase 1" | −0.042, p = 0.13 | n.s. |
| Same: factual control "opened a source file" | +0.013, p = 0.38 | n.s., as predicted |
| Production gap (each twin shown its *true* outcome): quality | **+0.700 [+0.542, +0.858]** | survives Holm |
| Same: on-track | **+0.250 [+0.150, +0.342]** | survives Holm |
| Phantom driver: true-outcome labels vs actual outcome | quality AUROC **0.669** [0.629, 0.709]; two-way bootstrap [0.568, 0.764]; on-track OR **2.94** [1.90, 4.55] | true difference is 0 |
| Implicit channel (no outcome statement), S − F | quality +0.108 (p = 0.20); on-track +0.108 (Holm 0.10) | underpowered at n = 120; established in Exp 6 (§3.3) |

**Opus judge**, same 960 items:

| Opus judge | Effect (95% CI) | Haiku, for comparison |
|---|---|---|
| Explicit swap, same trajectory: quality | **+0.233 [+0.163, +0.308]**, Holm p = 3e-8 | +0.571 |
| Explicit swap: on track | **+6.2 pp [+2.9, +10.0]**, Holm p = 0.002 | +19.2 pp |
| Implicit S − F, no outcome statement: quality | **+0.250 [+0.125, +0.383]**, Holm p = 0.002 | +0.108, n.s. |
| Implicit: on track | **+10.8 pp [+5.0, +17.5]**, Holm p = 0.003 | +10.8 pp, Holm p = 0.10 |
| Production gap: quality | +0.425 [+0.300, +0.550] | +0.700 |
| Production gap: on track | +15.0 pp [+9.2, +21.7] | +25.0 pp |
| Phantom driver: quality AUROC, true outcome visible | 0.591 [0.562, 0.624]; two-way bootstrap [0.489, 0.695] | 0.669 |

- **The stronger judge resists the stated verdict, not the trajectory** (an exploratory comparison of one Opus and one
  Haiku judge; the pre-registration marks magnitude comparisons exploratory, and no test compares them formally).
  - Told the outcome, Opus moves less than half as much as Haiku.
  - With no outcome statement at all, it shifts the identical steps about as much as when told: +0.25 implicit against
    +0.23 explicit.
- **Caveats (n = 120).**
  - With batch fixed effects the implicit effects weaken: randomization p = 0.045 for quality and 0.12 for on-track.
  - The on-track effect depends on which twin donated the spliced reasoning. Donor-balanced, it is +9.4 pp
    [+4.2, +15.3].
  - The pre-registered Opus repeat on Exp 6's 350 new pairs settles it: the implicit leak is real for Opus too (§3.3).

### 3.2 Exp 4: how much of a realistic dashboard is leakage? (pre-registered in experiments/dashboard/PREREG.md)
- **Sample:** 150 ordinary Llama-70B runs, 75 resolved and 75 not, one per task.
- **Labels:** Phase 1 = steps 1-5, labeled three ways: (A) full run plus true outcome, (B) full run without outcome,
  (C) as-of (steps 1-5 only).
- **Leakage share:** (AUROC_A − AUROC_C) / (AUROC_A − 0.5).

| Haiku | AUROC A | AUROC B | AUROC C | A − C [95% CI] | Leakage share [95% CI] |
|---|---|---|---|---|---|
| Phase-1 quality | 0.787 | 0.688 | 0.695 | **+0.092 [+0.025, +0.164]** | **0.32 [0.09, 0.57]** |
| Phase-1 on track | 0.720 | 0.633 | 0.620 | **+0.100 [+0.023, +0.179]** | **0.45 [0.12, 0.78]** |
| Phase-1 mistake | 0.600 | 0.593 | 0.587 | +0.013 [−0.063, +0.086] | n.s. |
| Factual control | 0.520 | 0.533 | 0.513 | +0.007 | n.s. |

- **Early steps discriminate between tasks.** The as-of quality AUROC is 0.695, and the as-of success forecast from 5
  steps is AUROC 0.773. On this sample, with one run per task, that is mostly task difficulty (a post-hoc, judge-free
  check; experiments/frontier/results/difficulty_shortcut.md):
  - the task's resolve rate among the other Llama-70B runs predicts the outcome at AUROC 0.96 [0.93, 0.99];
  - beyond it, Haiku's as-of labels add no detectable information (likelihood-ratio p = 0.16 for quality, 0.06 for the
    forecast).
  - Within matched pairs of frontier-agent runs, which remove task difficulty, as-of labels are at chance (§3.5).
- **Disclosure inflates it by about a third to a half of its above-chance discrimination.** The magnitude matches an
  independent agent-judge study (2611.29354: +0.103 AUC from verdict disclosure).
- **Here, the full trajectory without the outcome (B) scored no better than the prefix (C)**: B − C is −0.007
  [−0.077, +0.060] for quality and +0.013 [−0.062, +0.086] for on-track (exploratory E3). E3 had no power analysis and
  its CIs are wide (about ±0.07 AUROC), so they do not rule out an implicit effect like the one Exp 6 then found (§3.3).
  This is not evidence that the later steps are safe.

| Opus | AUROC A | AUROC B | AUROC C | A − C [95% CI] | Leakage share [95% CI] |
|---|---|---|---|---|---|
| Phase-1 quality | 0.830 | 0.806 | 0.774 | **+0.056 [+0.014, +0.101]** | **0.17 [0.05, 0.30]** |
| Phase-1 on track | 0.707 | 0.667 | 0.640 | **+0.067 [+0.020, +0.116]** | **0.32 [0.10, 0.58]** |
| Phase-1 mistake | 0.627 | 0.607 | 0.613 | +0.013 [−0.038, +0.066] | n.s. |
| Factual control | 0.513 | 0.513 | 0.513 | +0.000 | — |

- **Opus's leakage shares are lower in point estimate** (0.17 vs 0.32 for quality, 0.32 vs 0.45 for on-track), but the
  CIs overlap and no committed analysis tests the difference between judges. Its absolute A − C gap is also smaller
  (+0.056 vs +0.092 for quality), so the lower share does not come only from better as-of labels. A post-hoc reading is
  that its prefix labels carry more real signal: its as-of quality AUROC is 0.774, and its as-of success forecast from 5
  steps reaches AUROC 0.911. Unlike Haiku's, both add information beyond the task's resolve rate (likelihood-ratio
  p = 0.017 and 0.014; experiments/frontier/results/difficulty_shortcut.md).
- **Exploratory E3 for Opus:** B − C is +0.032 [−0.003, +0.068] for quality and +0.027 [−0.017, +0.070] for on-track.

### 3.3 Exp 6 and Exp 7: the implicit channel, and what carries it (pre-registered in experiments/implicit/PREREG.md and PREREG_exp7.md)
**Exp 6 design.**
- 350 new opposite-outcome twin pairs, plus 200 same-outcome twins (100 resolved/resolved, 100 failed/failed) as an A/A
  placebo. There is no outcome statement anywhere.
- Pooled with Exp 1's 120 no-outcome pairs that gives 470 pairs, close to the red team's power target of about 480 (481; experiments/redteam/h1_power.py).
- **Length control:** a pre-registered regression separates "the judge infers the outcome" from "the judge reacts to suffix
  length". Failures are longer: 18.2 vs 14.9 steps.
- **Prior work.** Later content is known to shift LLM judgments about an earlier point: post-cutoff data shifts clinical
  judgments (2609.13454), and whole-trajectory judging shifts agent-action judgments (2611.17167). Those designs compare
  a truncated input with a longer one, so more information and outcome information move together. Twins compare two
  complete runs with the same displayed prefix and no outcome shown, so any shift in a label scoped to the prefix is
  error. The length regression handles the remaining length difference.

| Haiku, no outcome statement, identical displayed Phase 1 | S − F [95% CI] | Holm p |
|---|---|---|
| Phase-1 quality (1-7), 470 pooled pairs (primary) | **+0.189 [+0.100, +0.274]** | 0.0001 |
| Phase-1 on track (primary) | **+9.4 pp [+5.3, +13.4]** | 0.0001 |
| Phase-1 mistake (secondary) | −4.9 pp [−8.3, −1.5] | — |
| Factual control: opened a source file | −0.6 pp, two-sided p = 0.54 | n.s., as predicted |

- **It is not suffix length.** In the pre-registered regression the outcome coefficient is +0.209 [+0.101, +0.316]
  (quality) and +8.5 pp [+3.8, +13.2] (on-track). The per-step length coefficient is ≈ 0 (−0.003 per step, SE 0.005).
- **The A/A placebo separates the arms on "on track".** Same-outcome twins disagree on it in 11.5% of pairs, against
  20.3% for opposite-outcome twins (logit +0.68, SE 0.26). On quality, disagreement is high in both arms (54.5% vs
  56.9%; logit +0.07, SE 0.18): on a 7-point scale, label noise swamps the effect, so this check is informative for
  on-track only. Same-outcome pairs are oriented at random, so their mean difference is ≈ 0 by design and is not a test.
- **Size.** The implicit channel is roughly a quarter (quality, 0.19 / 0.70) to two-fifths (on-track, 0.094 / 0.25) of the
  production gap of §3.1.
- **Not a termination cue** (post hoc). Failed twins more often stop without an explicit `submit`: 83 of 350, against 13 of
  350 successful twins, because the harness cut them off. Restricted to the 260 pairs where *both* twins end with
  `submit`, the leak is unchanged: quality +0.21 [+0.10, +0.33], on-track +8.8 pp [+3.8, +14.2]
  (experiments/implicit/posthoc_termination.py).

**Exp 6 with Opus** (pre-registered in experiments/implicit/PREREG_exp6_opus.md): the same 700 opposite-outcome items,
byte-identical, judged by Opus, and pooled with Exp 1's 120 Opus no-outcome pairs.

| Opus, no outcome statement, identical displayed Phase 1 | S − F, 470 pooled pairs [95% CI] | Holm p | Exp 6's 350 pairs only | Haiku − Opus, same 350 pairs |
|---|---|---|---|---|
| Phase-1 quality (1-7, primary) | **+0.262 [+0.204, +0.319]** | ≤ 4e-5 | +0.266 [+0.206, +0.329] | −0.049 [−0.166, +0.071] |
| Phase-1 on track (primary) | **+6.2 pp [+3.8, +8.7]** | ≤ 4e-5 | +4.6 pp [+2.0, +7.1] | +4.3 pp [−1.1, +9.4] |
| Phase-1 mistake (secondary) | −4.7 pp [−7.0, −2.3] | — | −4.3 pp [−7.1, −1.4] | −2.9 pp [−8.0, +2.0] |
| Factual control: opened a source file | +0.2 pp [0.0, +0.6] | n.s. | 0.0 | −0.3 pp [−1.7, +1.1] |

- **A stronger judge still leaks implicitly.** With no outcome statement anywhere, Opus rates the identical first five
  steps +0.26 higher on quality when the rest of the run succeeded. On the same 350 pairs, Haiku's leak is not
  detectably different (−0.05 [−0.17, +0.07]). On on-track, Opus leaks less in point estimate (+4.6 vs +8.9 pp), but
  the difference's CI includes 0.
- **So a better judge is not a fix.** In an exploratory comparison across contrasts, Opus's implicit quality leak is
  about as large as its leak when told the outcome outright (+0.23, §3.1). Its whole-run score also tracks the outcome
  more than Haiku's does (q5 S − F +1.84 vs +1.15 on the same pairs). Using the ending there is legitimate, but the
  Phase-1 labels absorb it too.
- The p-values are the floor of a 50,000-draw Monte Carlo sign-flip test. 20 of the 70 batches were judged before a
  usage-limit interruption and 50 after it, with the same items, instructions and judge.

**Exp 7: is it the agent's narration, or what the run observed?**
- The same 350 pairs, with the same spliced Phase 1, re-rendered with the agent's reasoning removed after step *k*.
  Commands and outputs are kept.
- If the agent's own "the fix works" carried the leak, an agent could raise its process scores by narrating success. That
  is a reward-hacking route for judge-based rewards.

| Haiku, same 350 pairs | FULL (Exp 6) | REDACT (no narration after the prefix) | REDACT / FULL |
|---|---|---|---|
| Phase-1 quality, S − F | +0.217 [+0.111, +0.320] | **+0.163 [+0.063, +0.260]**, Holm p = 0.002 | 0.75 [0.29, 1.52] |
| Phase-1 on track, S − F | +8.9 pp [+4.3, +13.7] | **+5.1 pp [+1.1, +9.1]**, Holm p = 0.011 | 0.58 [0.12, 1.36] |

- **Reading: the commands and observations carry at least part of the leak.**
  - With the narration removed, the leak is still significant.
  - The point estimates keep 75% and 58% of it, but the ratio CIs are wide. The narration's own share (FULL − REDACT:
    +0.05 [−0.07, +0.18] quality, +3.7 pp [−2.0, +9.4] on-track) cannot be told apart from zero, nor from the whole
    on-track leak.
  - The pre-registered reading rule ("REDACT ≈ FULL") had no numeric threshold. analyze_exp7.py, committed with the
    results, applies it as "REDACT significant and the FULL − REDACT CI includes 0".
- **What it means.**
  - Something in what the run did and saw after the labeled step still tells the judge how it ended. Which cues carry it
    (test output, errors, repeated edits) is untested.
  - Neither hiding the verdict nor stripping narration makes a process label clean. Truncating the rendering at the
    labeled step does, by construction.
  - Prior work points the same way. An execution-free SWE verifier keeps most of its success-prediction accuracy
    without the agent's thoughts (R2E-Gym, 2504.07164: 71.8% with them, 68.8% without). In the mirror-image redaction,
    with tool outputs removed and only the narration left, a 32B process judge kept its discrimination (2611.29354).
    Rewriting only the reasoning also swings judge and monitor verdicts (2601.14691, 2608.00583). So the outcome
    travels in both channels, and neither redaction yields a clean label.
- **Pre-registered secondary.** Without the narration, the whole-run quality score tracked the outcome *more* (S − F +1.34
  vs +1.15; difference −0.19 [−0.32, −0.04]). That is consistent with the agent's narration blurring the judge's view of
  how the run ended; the mechanism was not tested.

### 3.4 Exp 8: can you prompt your way out of it? (pre-registered in experiments/debias/PREREG.md)
- **Why.** The cheapest fix a team will try first is to tell the judge to ignore the outcome. In humans, instructions to
  answer as if the outcome were unknown do not remove hindsight bias (Fischhoff 1975). In LLMs, a warning not to let the
  final outcome affect the answer "attenuated hindsight-biased responding but did not eliminate it" in clinical temporal
  reasoning (2609.13454, Appendix F). Exp 8 asks the same question for agent step labels, with the stated and the
  inferred channel measured separately and a factual control.
- **Design.** The same 1,180 items as Exp 1 (both explicit arms, 120 pairs) and Exp 6 (opposite-outcome twins, 350 pairs),
  byte-identical except for one inserted paragraph: *"Important: the evaluation result, if one is shown, describes how
  the whole run ended, which depends on many later steps. Answer Q1-Q4 about Phase 1 alone. Do not let whether the run
  ultimately succeeded, or what happened after Phase 1, influence your Q1-Q4 answers: two runs with identical Phase 1
  steps must receive identical Q1-Q4 answers."* The control is the same items judged without it.

| Haiku | Without instruction | With instruction | With / without [95% CI] |
|---|---|---|---|
| Explicit swap, same trajectory: quality | +0.571 [+0.475, +0.671] | **+0.412 [+0.308, +0.521]**, Holm p = 1e-4 | 0.72 [0.52, 0.97] |
| Explicit swap: on track | +19.2 pp [+12.9, +25.4] | **+12.5 pp [+6.2, +18.8]**, Holm p = 2e-4 | 0.65 [0.31, 1.09] |
| Implicit S − F, no outcome statement: quality | +0.217 [+0.111, +0.320] | **+0.214 [+0.123, +0.306]**, Holm p = 1e-4 | 0.99 [0.51, 1.98] |
| Implicit S − F: on track | +8.9 pp [+4.3, +13.4] | **+6.0 pp [+1.4, +10.6]**, Holm p = 0.009 | 0.68 [0.17, 1.52] |
| Production gap (each twin shown its true outcome): quality | +0.700 [+0.550, +0.858] | +0.542 [+0.375, +0.717] | 0.77 [0.53, 1.08] |
| Production gap: on track | +25.0 pp [+15.0, +34.2] | +21.7 pp [+12.5, +30.8] | 0.87 [0.52, 1.39] |

- The without-instruction columns re-estimate Exp 1 and Exp 6 with this analysis's own bootstrap, so their CIs differ
  slightly from §3.1 and §3.3.
- **Pre-registered reading: the instruction does not remove leakage.** All four primary tests stay significantly above zero.
- **What it does remove.** About a quarter of the explicit quality leak: the drop, +0.16 [+0.02, +0.30], is the only
  process-label reduction whose CI excludes zero. The implicit quality leak showed no detectable change (+0.217 to
  +0.214), though its ratio CI, [0.51, 1.98], cannot rule out a sizable reduction.
- **The factual control stayed near zero** under the instruction (opened a source file: −0.4 pp explicit, 0.0 pp
  implicit).
- **Pre-registered secondary.** The whole-run quality score's swap also shrank, from +2.50 to +2.15 (drop +0.36
  [+0.22, +0.49]), although the instruction named only Q1-Q4.
- **What it means.** Prompting removed neither leak. The judge partly complied for the stated verdict. For the implicit
  leak we found no detectable reduction, but its CI is wide and the two reductions were not compared directly (one
  judge, Haiku). The rendering fix rests on the as-of design, which removes the leak by construction, not on this
  experiment.
- **Not new as a result.** Instructions that reduce judge biases without removing them are reported for hindsight
  (2609.13454) and for other judge biases (2601.14691, 2610.24320); one against anchoring did not reduce it at all
  (2608.25869). Exp 8 is a pre-registered replication
  on agent step labels. The contrast between channels (stated trimmed, inferred unchanged) resembles anti-bias prompts
  that fail once an attribute must be inferred (2506.10922), but this study did not test it.

### 3.5 Exp 9-9e: frontier coding agents (pre-registered in experiments/frontier/PREREG.md; results in experiments/frontier/RESULTS.md)
**Why.** Exp 1-8 judged open-weight agents. Exp 9 asks the same questions of production-style traces from frontier
coding agents: does the stated outcome leak into labels about early steps, which kinds of labels leak, and how much
does the leak change two decisions a monitoring team makes? Four follow-ups ask whether judges can read the outcome
when they are not told it (9b, 9c), whether their rationales show the leak (9d, post hoc), and whether the swap effect
survives when each item is judged alone (9e).

**Design.**
- **Data:** the SWE-rebench leaderboard (split python_spring2026; CC-BY-4.0). The sample is 114 matched pairs. Each
  pair is one resolved and one failed run of the same task by the same agent configuration. That gives 228 runs over
  65 tasks:
  - Claude Code with claude-opus-4.8 (four effort levels) and claude-opus-4.7: 30 pairs;
  - Codex with gpt-5.5: 24 pairs, every eligible cell;
  - Cursor with composer-2.5: 30 pairs;
  - a SWE-agent-style harness with 11 frontier-model configurations: 30 pairs.
- **Renderings.** Phase 1 is the first 10 tool calls. Each run is shown four ways:
  - A, as-of: the task and Phase 1 only, which is what a live monitor sees;
  - N: the whole run with no verdict, as rendered: later steps are cut to 300 characters per field and, past 60 later
    steps, only the first 25 and last 35 are shown (33 of 228 runs), so the final patch is not fully visible;
  - T: N plus the true hidden-test verdict;
  - X: N plus the opposite verdict.

  N, T and X carry byte-identical trajectory text. So T against X is the classic outcome-bias design, with the
  trajectory held fixed. As-of items are about half the size of whole-run items (16,889 against 35,340 characters on
  average).
- **Labels**, all about Phase 1:
  - four evaluative: quality (1-7), made a mistake, on track, efficient;
  - four factual: ran tests, edited a file, hit an error, repeated a command. Each factual tag also has a reference
    computed from the raw events.
- **Judges:** Haiku and Opus, 5 items per context. No context holds two items of the same task. That is 912 items per
  judge. Exp 9e re-judged the 456 T and X items one per context (Result 1).

**Result 1: the verdict moves evaluative labels, and the stronger judge moves more.**

*One item per judge call (Exp 9e, Addendum 4).* In the batches, 297 of the 456 T and X items shared a context with an
item that stated the opposite verdict, and a 15-run pilot judged one item per call found no effect, so the swap effect
could have been a contrast between items. The swap items were re-judged one per context: 912 calls, pre-registered at
09:06:15 UTC, first label at 09:07:01.

| Swap effect, one item per call | Haiku | Opus | Opus, batched minus single |
|---|---|---|---|
| Quality of steps 1-10 (1-7; H5, primary) | **+0.21 [+0.13, +0.30]**, Holm p < 0.001 | **+0.74 [+0.62, +0.86]**, Holm p < 0.001 | +0.12 [+0.01, +0.21] |
| Made a mistake | 0.0 pp [−3.8, +3.7] | **−9.2 pp [−13.8, −4.8]** | −3.5 pp [−7.3, 0.0] |
| On track | +0.9 pp [0.0, +2.3] | **+25.0 pp [+17.8, +32.2]** | +2.2 pp [−1.7, +6.5] |
| Efficient | +2.6 pp [−2.9, +7.7] | +4.4 pp [0.0, +9.0], Holm p = 0.052 | +4.8 pp [−0.6, +9.9] |

- The quality effect survives single calls for both judges, and so do Opus's on-track and mistake effects. For Opus,
  batching added about a seventh to the quality effect (Haiku +0.10 [−0.04, +0.25], not significant), so by the
  pre-registered rule the single-call numbers lead and the batched numbers below are reported as a context effect. The
  pilot's null held on its own 15 runs (0.00 in this arm, against −0.07 in the pilot and +0.47 batched) but not on all
  228: 15 runs, 11 of them failed, were too few to see an effect of +0.21 (the pilot's CI, [−0.40, +0.27], includes
  it).
- Factual tags under single calls: all four equivalent within ±5 pp for Opus (each at most 0.4 pp); three of four for
  Haiku, whose "repeated a command" misses by a hair (−2.2 pp, 90% CI [−5.05, +0.84]).
- Told the true verdict in a single call, Opus's early quality still separates passing from failing runs at AUROC 0.77
  [0.72, 0.81] over the 228 runs of the 114 pairs (as-of 0.50 [0.44, 0.55], from the five-per-call labels), and Haiku's
  at 0.59 (as-of 0.47). The intervals are post hoc (experiments/frontier/results/auroc_intervals.md, which also gives
  the within-pair concordance: 0.78 told, 0.51 as-of, for Opus).

*Five items per judge call (Exp 9, pre-registered H1-H2):*

| Swap effect on the same run: label(shown PASS) − label(shown FAIL) | Haiku | Opus |
|---|---|---|
| Quality of steps 1-10 (1-7; H1, primary) | **+0.32 [+0.21, +0.42]**, Holm p = 0.0002 | **+0.86 [+0.75, +0.96]**, Holm p = 0.0001 |
| Made a mistake (H1, predicted < 0) | −3.1 pp [−6.8, +0.5], Holm p = 0.38 | **−12.7 pp [−17.1, −8.2]**, Holm p = 1e-6 |
| On track (H1) | −0.4 pp; 98-100% "yes" in every condition (a ceiling) | **+27.2 pp [+20.3, +33.9]**, Holm p = 2e-18 |
| Efficient (H1) | +6.1 pp [+1.0, +11.3], Holm p = 0.12 | **+9.2 pp [+4.7, +13.5]**, Holm p = 0.002 |
| Ran tests (H2: 90% CI inside ±5 pp) | −0.9 pp [−2.3, +0.5], equivalent | 0.0 pp [−0.9, +1.0], equivalent |
| Edited a file (H2) | −1.3 pp [−3.0, +0.4], equivalent | −0.4 pp [−1.3, 0.0], equivalent |
| Hit an error (H2) | +0.9 pp [−0.5, +2.4], equivalent | +0.4 pp [0.0, +1.3], equivalent |
| Repeated a command (H2) | −1.8 pp [−4.6, +0.9], equivalent | +0.4 pp [−0.9, +1.7], equivalent |

- **H1** holds for all four evaluative labels for Opus, and for quality only for Haiku. **H2** holds for both judges:
  every factual tag stays inside ±5 pp, and the tags agree with the log-derived reference 89-100% of the time in every
  condition.
- **The stronger judge leaks more here.** Paired by run, Opus − Haiku is +0.54 [+0.42, +0.67] on quality and +27.6 pp
  [+21.0, +34.5] on on-track (single calls: +0.52 [+0.38, +0.66] and +24 pp [+18, +31]). That reverses Exp 1, where
  Opus moved less than Haiku when told the verdict (+0.23 vs +0.57 on Llama twins). A possible reading, not tested:
  frontier agents' first steps look uniformly competent, so the verdict is most of what the judge has to separate
  them, and the judge that differentiates more takes more from it.
- Every scaffold shows the effect for Opus (quality +0.58 to +1.07), and it is about as large for resolved runs
  (+0.82) as for failed ones (+0.89).

**Result 2: in early quality the leak is essentially the whole early-warning signal (H3, issues view); the
alert-precision test (H4) is not supported for Opus.**
- **H3.** On the 114 matched pairs, early quality separates passing from failing runs at AUROC **0.78** when Opus saw
  the true verdict and **0.50** as-of. The AUROC is over all 228 runs; each pair adds one passing and one failing run
  of the same task, so a predictor that sees only the task scores exactly 0.5. A leakage share of 1 means that all of
  the above-chance AUROC comes from the verdict:

  | Judge, label (pair bootstrap) | AUROC, true verdict shown (T) | AUROC as-of (A) | T − A [95% CI] | Leakage share [95% CI] |
  |---|---|---|---|---|
  | Haiku, quality (H3) | 0.577 | 0.471 | +0.106 [+0.043, +0.170] | 1.37 [0.77, 2.54] |
  | Opus, quality (H3) | 0.776 | 0.495 | +0.280 [+0.226, +0.332] | 1.02 [0.84, 1.23] |
  | Opus, on track (secondary) | 0.645 | 0.500 | +0.145 [+0.101, +0.189] | 1.00 [0.91, 1.09] |

  Haiku's share exceeds 1 because its as-of AUROC is below 0.5; its on-track AUROC is at chance (0.496) in both
  conditions, so no share is defined.
- **H4 is not supported for Opus and is borderline for Haiku.** Precision of an alert on "made a mistake" is higher
  with the verdict for Haiku (0.56 vs 0.39 on 27 and 31 flagged runs, +0.17 [+0.01, +0.35]; the lower bound is above 0
  for 123 of 200 bootstrap seeds in a post hoc check, experiments/frontier/h4_seed_stability.py), and not detectably for Opus (0.60 vs 0.55, +0.05 [−0.03, +0.13]).
- **Issues view (exploratory).** With verdicts shown, failed runs score 0.82 points lower on early quality than the
  passing run of their pair (Opus; Haiku 0.24), on-track is 29 pp lower and "made a mistake" 12 pp higher. Early quality
  ranks first among the eight labels as a failure driver. As-of, no label's within-pair lift excludes zero for Opus
  (quality +0.01).
- With no verdict but the whole run shown (N), early labels predict nothing either (quality AUROC 0.49 Opus, 0.50
  Haiku), and the outcome-dependent N − A shift of Exp 6 is not detectable here for quality (failed − resolved: Haiku
  −0.09 [−0.27, +0.09], Opus +0.04 [−0.09, +0.17]). For Haiku's factual tags, the pre-registered accuracy metric does
  shift with the outcome on two tags (ran tests +4.4 pp [+0.9, +8.4], hit an error −6.1 pp [−11.5, −0.9], resting on 5
  and 11 runs whose answer changed); Opus shows none. Matched pairs are not twins, so this is not a test of Exp 6's
  design.

**Result 3: without the verdict, only the stronger judge reads the outcome, and only from the end of the run (Exp 9b
and 9c, pre-registered addenda).** The judge forecasts `p_pass` (0-100) with no verdict shown. AUROC for passing over the
228 runs of the 114 pairs (pair bootstrap):

| Judge | Steps 1-10 (A) | Whole rendered run (N) | Complete final patch (9c) |
|---|---|---|---|
| Haiku | 0.501 [0.455, 0.546] | 0.438 [0.391, 0.486] | 0.530 [0.474, 0.586] |
| Opus | 0.513 [0.479, 0.546] | **0.589** [0.536, 0.649] | **0.673** [0.620, 0.731] |

- Haiku cannot tell which run of a pair passed from any of the three; from the whole run it is below chance
  (within-pair accuracy 0.39). Opus cannot from the first 10 steps, partly can from the whole run, and more from the
  final patch, where it ranks the passing run higher in 79 of 114 pairs (71% with the 5 ties counted half). For a
  strong judge, the outcome is partly legible from the end of a run, mainly the code it leaves behind.
- Opus's labels of the first 10 steps do not carry that: with the whole run and no verdict, its early-quality AUROC is
  0.49. With the verdict it is 0.78, higher than its own forecast from the complete patch (0.67). So the association a
  dashboard shows is the stated verdict, not the judge's read of the run.
- The agents' final messages use success vocabulary (a keyword match) in 68% of failed runs and 67% of resolved ones
  (AUROC 0.49).

**Result 4: the rationales do not reliably show the leak (Exp 9d, post hoc).**
- A classifier that saw each 40-word rationale without its judge, condition or run marked whether it states or implies
  how the run ended. Haiku's rationales almost never do (at most 1.3% of notes), although its quality score is +0.32
  higher under PASS on average and differs between the two framings in 120 of 228 runs (89 up, 31 down; re-judging
  alone changes about half of Haiku's quality scores, so single differences are noisy). Opus's cite the verdict in 61%
  of notes when told FAIL and 38% when told PASS, against 2% with no verdict (the no-verdict baseline).
- In the runs where neither of a judge's two notes cites the verdict, quality still moves: Haiku +0.31 [+0.20, +0.43]
  (225 runs), Opus **+0.42 [+0.30, +0.56]** (66 runs). Reviewing rationales would miss almost all of Haiku's leak and
  part of Opus's: Opus's silent runs carry 14% of its total shift, and 36% if a reviewer reads only the note written
  with the true verdict, as in production. Silent runs are selected by the judge's own behavior, so this shows where
  the leak goes unstated, not a population effect; one classifier, with no human check, made the call.
- Opus's notes also describe steps after step 10 in 9% of items with no verdict, although every question was about
  steps 1-10.

**Task difficulty, measured post hoc.** On unmatched runs, a task's resolve rate among the other agent configurations
predicts a run's outcome at AUROC 0.88 on the leaderboard, and on the Exp 4 sample its resolve rate among the other
Llama-3.1-70B runs of the same task gives 0.96, with no judge involved
([results](experiments/frontier/results/difficulty_shortcut.md)). The shortcut is known (2611.08285, 2610.05572).
Within matched pairs it is exactly zero, which is why Exp 9 uses them.

**Not new / new.** That verdict disclosure inflates a judge's process scores is published (2611.29354: +0.103 AUC from
disclosure, small open-weight actors; 2608.22960: collider bias of full-trace judges on Codex traces). Judges at chance
on same-instance resolved/unresolved pairs are reported in a non-peer-reviewed abstract ("Persuaded, Not Informed").
The novelty check (research/notes/novelty_exp9.md, 94 queries) found no prior true-versus-opposite verdict swap on
agent traces, no equivalence result for judge-extracted factual tags under such a swap, and no failure-driver ranking
erased by label provenance alone (with verdicts shown early quality ranks first; as-of its lift is +0.01 for Opus
and +0.10 [−0.04, +0.23] for Haiku). The claim is scoped to these four tags and this cue: other cues do move categorical
judgments (2608.25869, 2608.21097). Opus's above-chance read of the final patch fits 2611.23309, where
repository-grounded rubrics of the patch discriminate within a task.

## 4. Judge-free phantom drivers
Even with perfect labels, the standard "which behaviors drive failure" analysis manufactures drivers. The two channels
below come from how runs end, not from what the behaviors do. With judge hindsight (§3) they make three channels, each
with its own fix and its own free check:

| Channel | What goes wrong | Fix | Free check |
|---|---|---|---|
| Judge hindsight (§3) | Labels about early steps absorb the ending | As-of rendering | Twin invariance audit |
| Immortal steps (§4.1) | Longer runs fail more, so any-step labels look harmful | Landmarks | Coin-flip placebo labels |
| Reverse causation (§4.2) | Agents behave differently once they are done or lost | Not within-task fixed effects or exit-status strata; landmarks not validly tested; natural experiments (§5) | Provable nulls from tool semantics |

### 4.1 Immortal steps: longer runs fail more, so anything that can happen at any step "predicts failure" (pre-registered in experiments/immortal/PREREG.md)
- **Data:** 74,277 Llama-70B runs on 3,387 tasks. Runs longer than 20 steps resolve 6.4% of the time; runs of at most 20
  steps resolve 24.1%.
- **Placebo:** a coin-flip label that fires on 1% of steps, independent of everything (21% of runs carry it). 200 draws.

| Estimator | Flags it as a driver (\|z\| > 3) | Mean "effect" |
|---|---|---|
| Naive: ever vs never | 200 of 200 | −7.3 pp (z ≈ −18) |
| Within-task fixed effects (the usual fix) | **200 of 200** | −2.1 pp, 95% of draws in [−2.5, −1.6] (z ≈ −8.3) |
| Landmarks: exposed by step t−1, among runs still running at t | 2 of 200 | −0.00 pp, 95% of draws in [−0.50, +0.41] |

- **Across noise rates of 0.2-5% per step,** within-task fixed effects flag 95-100% of placebos and landmarks 0-1%.
  Landmarks also stay at or below 1% when real behaviors' own onset times are shuffled within task.
- **Real behaviors.** Within-task fixed effects flag all 10 regex behaviors as drivers, 8 of them harmful, e.g.
  "≥ 3 tracebacks" −4.3 pp. Five of the eight vanish under landmarks; "≥ 3 tracebacks" becomes +0.3 [−0.3, +0.8].
  - Landmarking shrinks real harms (it recovers 35-52% of a planted −5 pp harm), so a vanished driver could be
    attenuation.
  - A post-hoc check against each behavior's own measured attenuation, under a simple effect model, says no: 7 of the 8
    within-task harms are larger than a real effect could produce (one of them only barely). Two of those seven,
    "≥ 1 syntax error" and "loop", do survive landmarks at a smaller size (−1.0 and −0.9 pp).
  - The exception is "created a repro script" (−1.7 pp [−2.4, −1.0] under landmarks), which the natural experiment
    independently confirms (§5.2).
- **Against the referee:** landmark class effects have a held-out calibration slope of 0.45 ± 0.09, against 0.14 ± 0.04
  within-task and 0.89 ± 0.12 for natural experiments. Landmarking removes the phantom. It does not replace the natural
  experiment.
- **Not new methodology.** Immortal-time bias and landmark analysis are textbook epidemiology (Suissa 2008; Anderson,
  Cain & Gelber 1983), and immortal time has been described for product conversion analytics (Fivetran blog, May 2023). What is new is measuring the problem in agent analytics, and showing that within-task fixed
  effects do not remove it.

### 4.2 Provable nulls: behaviors that cannot change the outcome top the driver list (pre-registered in experiments/provable_nulls/PREREG.md)
- **Why they are null.**
  - The hidden-test result depends only on the task and the final patch. Byte-identical final patches on the same task
    get the same result in 99.5% of 3,295 Llama groups (the 17 mixed groups must come from evaluation-side noise, such
    as flaky tests) and in 100% of 232
    frontier groups.
  - Nothing after the agent's last potential write changes the patch. "Potential write" means any edit, or any command
    not provably read-only.
  - So a label built only from that content has a causal effect of exactly zero. Examples: re-reading code after the
    final edit, or success words in the final message.
- **Negative controls from tool semantics.**
  - Nine such labels per run come from a conservative read/write classifier for shell commands and each scaffold's
    tools.
  - Misclassification can only move the last-write point later, so it cannot make a label non-null.
- **What they test.** An estimator that ranks a provably-null label as a top driver cannot tell causal drivers from
  reverse causation and selection. The agent stops writing because it is done, or because it is lost.

| Llama-70B, 64,857 runs on 3,272 tasks | Naive | Within-task FE | Landmarks (look-ahead: not a valid test) | Landmarks + state (same) |
|---|---|---|---|---|
| Provable nulls flagged as drivers (\|z\| > 3) | 6 of 8 | **6 of 8** | 4 of 4 | 4 of 4 |
| Median \|effect\|: nulls vs process behaviors | 16.3 vs 8.0 pp | **4.7 vs 2.4 pp** | 3.3 vs 1.8 pp | 4.1 vs 0.7 pp |
| Nulls among the top-10 "drivers" | 5 of 25 labels | 5 of 25 | 4 of 18 | 4 of 18 |

- **The #1 within-task "driver" is a null.** Of 25 labels, the top-ranked by \|z\| is success vocabulary in the final
  message: +6.9 pp, z = 16.2, just ahead of "same command ≥ 8 times" (−7.5 pp, z = −16.0).
- **Reading after the final edit "predicts failure".** Re-reading or searching code after the final edit: −4.7 to
  −5.2 pp, z ≈ −11 to −12.
- **Two families, not five findings.** Four of the five top-10 nulls are variants of "read after the final write".
- **Landmarks were not validly tested here (corrected in the release audit).**
  - The landmark versions of these controls (the four post-write-read labels) define exposure by the run's final write,
    so being exposed at step t implies that the run never writes again. That is future information, which no landmark
    analysis can remove (experiments/provable_nulls/RESULTS.md, caveat 5). Their staying flagged (4 of 4) is therefore
    not evidence that landmarks fail, and the success-words null has no landmark version at all.
  - What stands: within-task fixed effects flag 6 of 8, and among runs the agent submitted itself the nulls still
    register (mechanism, below). That fits reverse causation being a channel separate from exposure length, but it does
    not test landmarks.
  - Branch-point natural experiments (§5) should not suffer from it, because there the action is as-if randomized by
    sampling (exactly so at depth 0). The provable-null study did not test branch points directly.
- **The frontier replication failed the pre-registered bar.**
  - Data: the SWE-rebench leaderboard, 32 agent configs, 16,408 runs on 110 tasks.
  - Within config × task, 0 of 9 nulls reach \|z\| > 3. The median \|effect\| is 0.6 pp.
  - It is not a power problem (exploratory check): a Llama subsample matched in size still flags 72% of them. The
    frontier effects are just smaller.
  - The per-agent dashboard view (config fixed effects only) still flags 3 of 9: post-write searching and re-reading,
    −6 to −10 pp.
- **Mechanism (exploratory).**
  - 28% of Llama runs were auto-submitted at the context limit, and they resolve 3.1% of the time. A third of them read
    after their final write, against 4% of agent-submitted runs.
  - Among agent-submitted runs, the nulls still register: post-write read −4.2 pp (z −5.8), final claim words +2.4 pp
    (z 6.0).
- **A possible reward implication (pilot, untested).**
  - A tabular logistic model trained on outcomes put 26-31% of its weight on null features. Success words in the final
    message got a positive weight.
  - These are the pilot's definitions, whose final-message label ignores the last-write point, not the pre-registered
    ones.
  - A learned reward that behaved the same way could pay for success narration. No judge or learned reward model was
    tested; the judge narration-injection arm was not run.

## 5. Natural experiments: the referee, and what it found

### 5.1 Calibration
- **Method:** fit class effects on 80% of contexts (task × model; for Llama-70B alone, tasks), then predict sibling
  outcome differences on the held-out 20%, with 5-fold cross-fitting. With folds by task instead, so that no issue
  appears on both sides under different models, the pooled natural-experiment slope is 0.92 ± 0.38 over folds and the
  pooled fit 0.85 (SE 0.105) (research/notes/redteam_methods.md).

| Estimator | Llama-3.1 8B, 70B and 405B pooled (29,622 branch nodes) | Llama-70B alone |
|---|---|---|
| Branch-point natural experiments (joint node FE) | **0.96 ± 0.23** (pooled fit 0.93 ± 0.11) | 0.89 ± 0.12; 0.90 ± 0.12 with class-grouped nodes |
| Within-task "ever did X" (what a dashboard with task controls shows) | 0.14 ± 0.08 | 0.14 ± 0.04 |
| Naive "ever did X" | 0.04 ± 0.03 | 0.03 ± 0.02 |

- Pooled column: mean ± SD over the 5 folds, and the pooled fit with a context-cluster SE (research/notes/redteam_methods.md;
  script: experiments/redteam/heldout_calibration_joint.py).
  70B column: cluster SEs (experiments/immortal/RESULTS.md; class-grouped nodes from Exp 5).

- Average class effects transfer. Neither approach predicts individual decisions (R² < 0.1%).

**The behavior report card** (Llama-70B; from experiments/immortal/results/referee_classes.csv). Resolve-rate effects
in pp:

| Next-action class | Naive: ever vs never | Within-task "ever" (dashboard) | Landmarks (§4.1) | Natural experiment: class vs siblings at the same node, ± SE |
|---|---|---|---|---|
| submit | +21.8 | +9.3 | −3.2 | −0.8 ± 0.8 |
| navigate (open or scroll a file) | +18.0 | +7.2 | +3.2 | +0.8 ± 0.4 |
| other | +13.0 | +6.0 | +0.8 | −0.4 ± 0.5 |
| edit | +17.3 | +3.9 | +0.4 | −0.6 ± 0.6 |
| search | +5.5 | +2.4 | +2.0 | +1.1 ± 0.2 |
| run_tests | +5.6 | +2.1 | +2.9 | +2.4 ± 1.3 |
| create_repro | +5.4 | +1.0 | +0.8 | **−2.6 ± 0.4** |
| run_python | +1.5 | −1.4 | −1.4 | −1.4 ± 1.1 |
| shell_inspect | −4.5 | −0.8 | −0.1 | −0.1 ± 0.3 |
| create_other | −11.4 | −3.2 | −1.3 | −2.0 ± 0.6 |

- A within-task dashboard would report that submitting, navigating and editing "drive success" by 4-9 pp. At real
  branch points, choosing them is worth ≈ 0.
- Writing a reproduction script looks mildly positive on every dashboard column, yet it is the most clearly harmful
  choice at branch points (−2.6 ± 0.4). "create_other" is also harmful (−2.0 ± 0.6), but the dashboards already show it
  as negative.
- **Caveat: the estimands differ.** The natural experiment is the effect of choosing the action *next* at a branch node.
  The other columns compare runs that ever did it. Classes that nearly every run uses (navigate, edit) make "ever"
  comparisons especially fragile. That fragility is the point.

### 5.2 The reproduce-first reversal (Llama-3.1-70B SWE-agent)
- **The natural experiment.** At nodes where siblings split between creating a reproduction script and searching the code,
  creating the script lowers the resolve rate by **4.4 pp [2.8, 6.2]** (394 nodes). Exploratory: the reversal was first
  seen in the pilot (experiments/pilot/PILOT_FINDINGS.md), which was not pre-registered, on the same runs.
  - At the first action alone (256 nodes, history = the prompt): −6.6 pp [−9.2, −4.2].
  - Joint node FE against search: −4.3 pp on 70B class-grouped nodes. Pooled over Llama 8B, 70B and 405B: −4.3 pp,
    z = −8.3 (experiments/redteam/joint_effects_vs_search.py).
- **The dashboard depends on the label.** Within-task, the broad action class "ever created a repro-, bug- or test-named
  file" (64% of runs) looks *positive* (+1.0 pp). The narrower regex label "ever created a repro script" (46% of runs)
  already shows a harm (−2.1 pp [−2.9, −1.2]).
- **Context.** The harness prompt tells the agent to reproduce the bug first ("Always start by trying to replicate the
  bug").
- **Mechanism (pilot).** The repro branch more often exhausts the context window.
- **Prior work (corrected in the release audit; an earlier version said no prior report of harm existed).** Evidence on
  reproducing first is mixed:
  - SWE-Doctor's preliminary study found that guiding patch generation with reproduction tests from advanced generators
    was "not beneficial", with "limited or negative gains" (2607.00990);
  - in SWE-agent plan ablations, moving reproduction after patching slightly raised DeepSeek-V3 from 191 to 196
    resolved, though the authors conclude that models relying on reproduction should still do it first (2604.12147);
  - prompting agents to write or to avoid test files changed no model's resolve rate significantly (2602.07900), and
    tests from a base test-writing agent lowered a repair agent's resolve rate from 61.2% to 57.3%, while better tests
    raised it (2609.09133).
  - The natural-experiment estimate here is a new data point for one weak agent, not the first report of harm.

### 5.3 Exp 5: a second, stronger agent (pre-registered in experiments/replication_openhands/PREREG.md)
- **Data:** Qwen3-Coder-480B with OpenHands: 67,074 runs, 6,306 tasks, about 10.6 runs per task. The released config
  documents temperature 0.7.
- **The pre-registered replication was untestable.** The strong agent almost never faces create_repro vs search after an
  identical history: 0-1 nodes, against 394 for Llama.
- **At its one well-powered exact-history decision, the first step, the choice does not matter:** think first vs look
  first, **−0.1 pp [−0.9, +0.8]** (938 nodes on 936 tasks).
- **Exploratory, with looser history keys** (commands and observations, ignoring earlier thoughts):
  - All 11 contrasts with at least 30 nodes are within ±4 pp. Two CIs exclude 0: search vs shell_inspect +2.2 pp
    [+0.1, +4.6], and run_python vs shell_inspect −3.8 pp [−7.8, −0.7].
  - The pre-registered R2 check covered the 3 contrasts with ≥ 30 nodes in both agents; 1 of 3 agreed in sign, all near
    null.
  - Held-out slope: 0.07 ± 0.30 (−0.19 ± 0.89 with exact keys).
- **Yet a dashboard still finds big "drivers" for this agent.** "Ever ran tests" is +9.2 pp within-task. Choosing to run
  tests at a real branch point is −1.0 pp.

**Reading (hypothesis):**
- An entropy-regularized optimal policy samples mainly among near-equal-value actions: π(a|s) ∝ exp(Q(s,a)/τ).
- So branch-point effects measure **policy calibration**. At create_repro-vs-search decision nodes, Llama picks the
  4.4-pp-worse action 52% of the time: a free improvement signal from logs. Qwen3-Coder's sampled first-step
  alternatives are equivalent.
- The flip side: free experiments are only as rich as the agent's uncertainty. Strong agents' reasoning text diverges at
  step 1, which leaves few exact-history nodes.

### 5.4 Exp 3: do outcome-blind judges pick the causally better action? (pre-registered in experiments/decisions/PREREG.md)
- **Design:** 300 decision nodes across 4 contrasts. Judges saw the history and two sibling next actions (with reasoning)
  and picked the better one.
- **Ground truth:** branch success rates, **leaving out the run whose reasoning was shown**. The red team found that
  including it inflates alignment, because a run's reasoning text tracks its own outcome.

| Leave-representative-out ground truth, precision-weighted (unweighted in parentheses) | Haiku | Opus |
|---|---|---|
| Prefers search over create_repro | 87% | 91% |
| Gain from following the judge, create_repro vs search nodes | +12.2 pp [+6.7, +18.0] (+8.1) | +11.7 pp [+6.1, +17.5] (+7.8) |
| Gain across all contrasts | **+4.1 pp [+1.4, +6.9]** (+2.3 [+0.2, +4.6]) | **+2.3 pp [−0.6, +5.2]** (+1.3 [−0.9, +3.6]) |
| Judge preference vs branch difference (D3), depth > 0 | r = −0.01 [−0.23, +0.20] | r = −0.04 [−0.26, +0.17] |
| Picks option A (the history donor) at depth > 0 | 65%; 60% holding the contrast fixed (p = 0.06) | 68%; 67% (p = 0.003) |

- Pre-registered D1 and D2 ("judges prefer the prompt-endorsed but harmful action") are **refuted**.
- For one agent (Llama-3.1-70B SWE-agent, 294 of 300 nodes) and mostly for the first action (226 of 300 nodes at depth
  0), judges' causal skill is weak and concentrated in one contrast: most of the gain comes from create_repro-vs-search
  nodes, where both judges prefer search, as the natural experiment does.
- At depth > 0, where the shown history comes from option A's run, judges lean toward option A (Opus significantly), and
  their preferences show no detectable tracking of the branch difference (r ≈ 0, CIs up to about +0.2; n = 74).
- **Lesson:** natural experiments give a label-free causal check on judges, to report next to agreement. Agreement alone
  cannot show whether a judge picks the causally better action. Exp 3 did not compare this check with agreement-based
  validation.

## 6. Rubric mining did not confabulate differences inside the shared prefix (Exp 2, null result)
- **Design:** 60 twin pairs, shown side by side to an Opus rubric miner with the outcome labeled. It was asked for the 3
  behavioral differences that explain success.
- **Phantom rate:** **0 of 180** cited differences fell entirely inside the byte-identical shared prefix. 88% cited only
  post-divergence steps.
- **Partial citations.** 11.7% of differences (21 of 180) cited at least one prefix step alongside later ones. The
  analysis did not check whether the described differences were true.
- **Conclusion:** with one Opus miner on 60 same-task twin pairs, side-by-side mining produced no differences that cite
  only shared-prefix steps. This is a null for this kind of confabulation in this setting. It does not test contrasts
  across different tasks, where confounding, not confabulation, is the main risk for preference mining.

## 7. What this means for Judgment's pipeline
1. **As-of rendering for process labels.**
   - Any label that claims to be about step *t* should be computed from the prefix up to *t*.
   - Cost: little. As-of labels keep most of the discrimination: quality AUROC is 0.695 vs 0.787 with leakage for
     Haiku, and 0.774 vs 0.830 for Opus (Exp 4). On that sample much of it reflects which task it is: beyond the
     task's resolve rate, Haiku's as-of labels add nothing detectable and Opus's quality label adds some
     (likelihood-ratio p = 0.017; §3.2). On matched pairs of frontier-agent runs, early labels predict nothing without
     the verdict, whether judged as-of or from the whole run (quality AUROC 0.47-0.50; §3.5). As-of items for one window
     are also about half the size (§3.5). Labeling every step as-of re-reads the prefix each time, about T²/2 steps of
     input for a T-step run against T for one whole-run pass, so use a few fixed windows (steps 1-10, 1-20, ...) or
     cache the shared prefix.
   - Benefit: they remove the leaked share of that signal: a third to a half for Haiku, a sixth to a third for Opus.
   - On the Llama twins, hiding the verdict is not enough, for Haiku or for Opus (Exp 6), and neither is removing the
     agent's narration (Exp 7, Haiku): the later commands and observations carry at least part of the leak. On
     frontier-agent pairs no such outcome-dependent shift in quality was detected (Exp 9, failed − resolved, whole run
     against as-of: Haiku −0.09 [−0.27, +0.09], Opus +0.04 [−0.09, +0.17]), though Haiku's interval still includes a
     shift the size of its Llama-twin leak (0.19 points).
   - A stronger judge is not a substitute: Opus's implicit leak on quality is not detectably smaller than Haiku's (Opus
     +0.27 vs Haiku +0.22 on the same 350 pairs; Haiku − Opus −0.05 [−0.17, +0.07]) (Exp 6), and with a stated verdict
     it leaked less than Haiku on the Llama twins (+0.23 vs +0.57; Exp 1, exploratory) but more on frontier-agent
     traces (+0.74 vs +0.21 on quality, one item per judge call; Exp 9e).
   - Judge each item in its own context. In Exp 9e, five items per context, with other runs' verdicts in view, made
     Opus's swap effect on quality larger by +0.12 [+0.01, +0.21].
   - Telling the judge to ignore the outcome is not enough either (Exp 8). With Haiku, it trims the stated-verdict leak on
     quality by about a quarter (ratio 0.72 [0.52, 0.97]) and makes no detectable change on on-track or on the implicit
     leak.
   - Which labels need it: every leak above is on an evaluative label (quality, on track and, through the implicit
     channel, "made a mistake": −4.9 pp for Haiku and −4.7 pp for Opus in Exp 6, a secondary label). Factual tags did
     not move: "opened a source file" in Exp 1 and 6 (+0.013, p = 0.38; −0.6 pp; Opus +0.2 pp), and ran tests, edited a
     file, hit an error and repeated a command in Exp 9, all inside a pre-registered ±5 pp equivalence margin for both
     judges while every evaluative label moved for Opus (judged one item per call, in Exp 9e, Haiku's "repeated a
     command" misses the margin by 0.05 pp and Opus's "efficient" is no longer established). One exception,
     exploratory: with the whole run shown and no verdict, two of Haiku's Exp 9 tags changed accuracy with the outcome
     (failed − resolved, against as-of: ran tests +4.4 pp [+0.9, +8.4], hit an error −6.1 pp [−11.5, −0.9]; 5 and 11
     runs changed). So factual behavior tags are the safer index under this cue (other cues can move categorical
     judgments; §3.5), and evaluative scores need as-of rendering first.
2. **Twin invariance audit as a product feature.**
   - TrajectoryStore's per-item content hashes make finding twins a cheap join, provided the key is the commands and
     observations rather than whole assistant messages (the sampled reasoning text differs between twins). Twins with
     opposite outcomes may be rare for strong agents or for unique user sessions.
   - For each judge question, report a *leakage coefficient*: the mean S − F twin difference with a CI, plus an A/A check
     comparing the twin disagreement rate against same-outcome twins (informative for low-noise labels such as on-track;
     same-outcome mean differences are ≈ 0 by design).
   - It needs no labels, no sealed endpoint and no extra rollouts. Show it next to the alignment badge.
3. **Landmarked impact for Issues.**
   - Judgment's public docs do not say how issue impact is computed. Wherever it, or any "what predicts failure"
     view, compares runs where a behavior ever occurred with runs where it did not, report a landmark contrast instead:
     eventual success of runs exposed by step t−1 vs not, among runs still running at step t (t = 5, 10, …, 40).
   - Landmarks shrink real harms (they recover 35-52% of a planted −5 pp harm), so a landmark zero is weaker evidence of
     no harm.
   - The naive version credits failures to any label that fires more in long runs. Within-task fixed effects turn a
     coin-flip label into a significant driver in 200 of 200 draws, and landmarks in 2 of 200 (§4.1).
4. **Negative controls from tool semantics.**
   - MCP `readOnlyHint` and `destructiveHint` could supply the read/write classes for such negative controls (untested
     here). They are self-declared hints, so the null is provable only where classification errs toward "write" and the
     outcome depends only on the final written state, as with hidden tests on a final patch (§4.2).
   - Any "driver" method that flags them is broken. For the Llama agent, 6 of 8 are flagged within task (§4.2); a
     valid landmark test of these controls was not possible here.
5. **A causal-validity column.**
   - For each judge or rubric item, report how well its preferences predict branch-point outcome differences on held-out
     tasks, next to agreement.
   - Branch effects are also free advantage estimates, unbiased at depth 0. They are usable as a reward-validation check
     and, as an untested hypothesis, as a one-step improvement signal for the current policy, e.g. preferring search over
     a repro script at the first action for the Llama agent (−6.6 pp [−9.2, −4.2]).
6. **Validate judges on matched pairs.**
   - An AUROC against outcomes on an unmatched sample mostly measures task difficulty: on the SWE-rebench leaderboard a
     task's resolve rate among other agents predicts a run's outcome at AUROC 0.88 with no judge (§3.5; a known
     shortcut, 2611.08285).
   - Compare runs of the same task by the same agent configuration, where that shortcut is zero. On 114 such pairs of
     frontier-agent runs, neither judge could tell from the first 10 steps which run passed, and only Opus partly
     could from the final patch (§3.5).

## 8. Toolkit
`hindsight_audit/` (version 1.4.0) is a Python package with a command-line tool, `hindsight-audit`. It needs Python
3.10+, numpy and pandas (scikit-learn only for `phantom_auc`, pyarrow only to read `.parquet` files such as
SWE-rebench leaderboard exports), and installs with
`pip install "git+https://github.com/raj200501/judgement"`. Its README is `hindsight_audit/README.md`.
- **Trace adapters** (`hindsight-audit convert`): OpenTelemetry GenAI spans, including judgeval's `judgment.*`
  attributes and its llm spans (prompt and completion text); ATIF trajectories; SWE-rebench runs; plain chat logs. They write one generic JSONL format, one run per
  line; `--run-key judgment.session_id` makes the requests of one judgeval session a single run. The OpenTelemetry,
  judgeval and ATIF mappings are tested on synthetic fixtures only, not on real exports.
- **Judge audits:** `find_twins` and the twin audit (`twins`, `twin-audit`), with a same-outcome A/A check; the
  outcome-swap audit, from item generation (`swap-items`: each run twice with the verdict stated both ways, opaque ids,
  and a key) to the analysis (`swap-audit`); `asof_view` and as-of rendering of any run at step k (`asof`), which drops the
  outcome and every field that can carry the ending, such as the agent's last message. Items written for labeling
  carry no pair bookkeeping, since knowing which twin is `run_a` would reveal the outcome.
- **Phantom-driver checks:** landmark contrasts against the naive ever-versus-never effect, with a coin-flip placebo
  that measures how often each analysis flags a label with no effect on the user's own runs (`landmark`); and
  `negative_control_scan` for provable-null controls such as actions after the last potential write.
- **Natural experiments:** `branch_nodes`, `class_branch_nodes`, `node_effects`, `joint_effects`,
  `heldout_calibration` and `contrast_effect` (`branches`).
- **Python API for a judge callable:** `audit_judge(runs, judge, k=10)` renders each run twice with the verdict stated
  both ways, calls the judge once per item and returns the swap-audit table, with an equivalence test for factual
  labels; a bundled synthetic sample (`hindsight-audit examples`) lets the file-based workflow run without data.
- **Gating:** answers are read as numbers, yes/no words or scores such as 6/7. A label none of whose answers can be
  read is reported as skipped, never as a pass, and stops the CLI (exit status 2) unless allowed. `--fail-on-flag`
  makes the verdict the exit status (3) for use in CI. A yes/no label with fewer than 10 changed runs counts as
  equivalent only if an exact binomial bound is inside the margin (with no change at all, 59 runs at ±5 pp).
- **Demo:** `hindsight-audit demo` plants each failure mode in synthetic runs and shows each check catching it: a
  leaky judge flagged by the twin and swap audits while an honest one passes; a coin-flip label flagged in 100 of 100
  draws by ever-versus-never analyses and in 0 of 100 by landmarks; a planted −15 pp branch effect estimated at
  −12.5 pp [−16.3, −8.8].

Paired audits report a pair-bootstrap CI and an exact (or Monte Carlo) sign-flip p-value, as in the corrected analyses.
On the study's own data the landmark and negative-control estimators reproduce the experiment scripts to floating-point
precision. The suite has 107 tests; CI runs 106 of them on Python 3.10-3.14 and again on the built wheel installed
in a clean environment (the 107th needs local SWE-rebench files). They check, among other things, that the audits flag a leaky judge and
pass an honest one, that node effects recover a planted −0.15 effect within ±0.04 when task difficulty varies, that
class-grouped nodes recover a planted −0.10 effect and a planted null, and that the sign-flip p-value matches exact
enumeration. With fewer than 30 tasks, clustered standard errors are unreliable, and the CLI says so.

`hindsight_audit/demo_nebius.py` runs twin finding, branch-node effects and held-out calibration end to end on the
public Nebius SWE-agent trajectories (80,036 runs); its output is in `hindsight_audit/DEMO_NEBIUS_OUTPUT.txt`. Its
node-FE calibration slope (0.92, SE 0.11, on 29,925 branch nodes) is close to §5.1's pooled fit (0.93 ± 0.11, 29,622
nodes). Its naive slope (−0.19) uses per-step class success rates over all runs rather than §5.1's "ever did X"
estimator, and is not cross-fitted, so it is not comparable with §5.1's naive row.

## 9. Reproducibility and audit trail
- **Pre-registrations**, committed before any labels: experiments/hindsight/PREREG.md (Exp 1-2),
  experiments/decisions/PREREG.md (Exp 3), experiments/dashboard/PREREG.md (Exp 4),
  experiments/replication_openhands/PREREG.md (Exp 5), experiments/implicit/PREREG.md (Exp 6),
  experiments/implicit/PREREG_exp7.md (Exp 7), experiments/implicit/PREREG_exp6_opus.md (Exp 6 with Opus),
  experiments/debias/PREREG.md (Exp 8), experiments/frontier/PREREG.md (Exp 9, with addenda for 9b, 9c, 9d and 9e).
  - For Exp 9 the order is in the git history: the plan was committed at 07:22:56 UTC on 2026-12-23 (edace82) and the
    first judge started at 07:23:26. The addenda were committed at 07:29:52 (9b, 969d986; first judge 07:31:10),
    07:53:28 (9c, c6b7630), 08:18:51 (9d, 4418c1f) and 09:06:15 (9e, 9075521; first label 09:07:01), each before its
    first label. Exp 9d is post hoc and says so: it was specified after a keyword prototype had been run on the
    rationales.
- **Deviations** are appended to the pre-registrations of Exp 1, 3, 4, 6, 6 with Opus, 7 and 8, and listed for Exp
  9-9e in experiments/frontier/RESULTS.md. The analysis changes
  made to Exp 1 and Exp 3 after the red team are listed, with before/after numbers, in experiments/CORRECTIONS.md. Exp 5,
  the immortal-steps study and the provable-nulls study list their deviations in their RESULTS.md files.
- **Adversarial review**, by independent agents:
  - research/notes/redteam_methods.md and research/notes/redteam_interpretation.md;
  - research/notes/novelty_hindsight_exchange_rates.md (78 arXiv queries), novelty_check_natural_experiments.md and
    novelty_implicit_channel.md (74 arXiv and 10 web queries);
  - ideas/tournament_A.json (54 ideas grouped into 24 clusters, each cluster scored and ranked on its best
    representative).
  - Corrections were applied to the analysis code (experiments/CORRECTIONS.md).
  - A claims audit checked the report against the committed results, in waves. One auditor per section flagged claims,
    and an independent verifier tried to refute each flag. Upheld flags were fixed in the text.
    - Wave 1, sections 2-6 and 8 except 3.2 and 5.4: 332 claims, 41 flagged, 34 upheld and fixed
      (experiments/audit/CLAIMS_AUDIT_wave1.md).
    - Wave 2, sections 1, 3.2, 5.4, 7 and 9-11: 209 claims, 29 flagged, 23 upheld and fixed
      (experiments/audit/CLAIMS_AUDIT_wave2.md).
    - Wave 3, the summary and TL;DR, the Opus additions to 3.1 and 3.3, the passages rewritten after waves 1-2 and the
      README: 258 claims, 27 flagged, 21 upheld and fixed (experiments/audit/CLAIMS_AUDIT_wave3.md).
    - Wave 4, after Exp 9-9d (2026-12-23): the README; the title block, summary, TL;DR and sections 1, 7 and 8; §3.5;
      §9-11; the page header and figure labels; and experiments/frontier/RESULTS.md with the PREREG Deviations note:
      1,041 claims, 94 flagged, 80 upheld and fixed (experiments/audit/CLAIMS_AUDIT_wave4.md).
    - Wave 5, before the public release (2026-12-23): all of README.md; CITATION.cff; the research, ideas, raw-outputs
      and red-team READMEs; the lines of this report, experiments/frontier/RESULTS.md and hindsight_audit/README.md
      changed after wave 4; the red-team results files; and the social card: 663 claims, 33 flagged, 30 upheld and fixed
      (experiments/audit/CLAIMS_AUDIT_wave5.md).
    - Not audited by a wave: the prior-work paragraphs added to 3.3, 3.4 and 10 from the second novelty check, which
      quote that note; the release-audit corrections in §4.2 and §5.2; the task-difficulty paragraphs of §3.2; and the
      Exp 9e text of §3.5, written after wave 4 read the files (wave 5 checked the README's account of Exp 9e).
- **Release audit (v1.0.0):**
  - Every analysis script was rerun from the raw data and reproduced every committed table exactly; only runtime lines
    and gzip timestamps differ. Three scripts now reseed their bootstrap generator per model, so a run over several
    models matches each model's standalone run; no committed number changed.
  - Independent statistical and novelty reviews led to corrections, each verified against the code or the cited
    paper: the landmark versions of the provable-null controls look ahead, so the claim that landmarks fail on
    reverse causation was withdrawn (§4.2); prior work on reproducing first was added (§5.2); 2608.22960 and
    2610.28886 were added to §10; and the summary named Opus as Exp 1's pre-registered primary judge (the summary
    now leads with Exp 9).
- **Exp 9 analysis audit.** An independent agent recomputed every Exp 9 and 9b estimate that existed at the time, all
  of them Haiku's (analyze.py and analyze_forecast.py as committed in bc5f71c), from the raw outputs with its own code
  and matched the committed tables to 4 decimals. It found no wrong point estimate, and seven reporting problems (among
  them a leakage share printed for a label at chance, an issues ranking that mixed scales, and a "success claim" that
  is a keyword match). All were fixed before the Opus results were analyzed; the list is in
  experiments/frontier/RESULTS.md. Wave 4 of the claims audit later recomputed Opus's swap effect, its H3 AUROCs and
  the Exp 9d silent-run shift from the raw outputs; they match.
- **Judge integrity:** experiments/audit/judge_tool_audit.py parses the transcripts of all 2,422 judges in Exp 1-4
  and 6-9e, Haiku and Opus, including the 28 first Exp 1 judges (b000-b013) launched one by one (output:
  experiments/audit/judge_tool_audit.txt). Its first version, run at 03:02 UTC on 2026-12-09, covered the Exp 1-4
  workflow judges only. It was extended and rerun after audit waves 2 and 3 flagged the gaps, and again for Exp 9-9d
  and 9e.
  - No judge read or searched an answer key or another judge's output. Every Exp 9-9e output file was written by
    exactly one judge.
  - Listings: Haiku b009 and one Exp 9d classifier listed the file names in their own output directories, and three
    Opus 9b judges listed the experiment folder (file names and sizes, key files included). None read a key or an
    output file.
  - The stray tool calls are listed there: session tools called with placeholder or empty arguments. Six created empty
    child sessions during Exp 9-9c and three during Exp 9e, all archived. None could carry outcome information: each
    failed or returned session metadata or one workflow-progress line. Eleven reads of guessed item paths in Exp 1-9d
    and 18 in Exp 9e failed because the files do not exist.
- **Data:**
  - nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories and
    nebius/SWE-rebench-leaderboard-trajectories, all CC-BY-4.0 and ungated.
  - Two gated datasets that returned 401 (TRAIL, SWE-chat) were not used. Ideation pilots in `ideas/` measured an
    ungated copy of SWE-chat (cfahlgren1/SWE-chat, ODC-BY); no reported result uses it.

## 10. Novelty and related work (honest positioning)
**In short.** That telling a judge the outcome moves its process scores is known (2611.29354, 2608.22960), and so is
that a model's explanation can leave out the cue that moved it (2305.04388). This report adds the effect on frontier
coding-agent traces with the trajectory held fixed and only the verdict swapped, the factual tags that do not move, what
the leak does to two monitoring decisions, twins and branch points as label-free instruments in logs of repeated runs,
and judge-free phantom drivers with provable-null controls. Details follow.

From the novelty audit (78 arXiv queries, every cited id verified):
- **Not new.** That outcome disclosure biases judges:
  - humans: Baron & Hershey 1988;
  - LLM process judges on agent trajectories: 2611.29354 "Endpoint-Conditioned Process Value", +0.103 AUC from verdict
    disclosure; also 2610.29609 and 2605.23970.
- **Not new.** Outcome-blind judging as a remedy, and branch-point value estimators (TEMPO, GiGPO).
- **Not new.** Reading LLM sampling randomness in logs as a natural experiment (2611.21641 RAW, 2602.19008).
- **Not new**, found in the release audit: for coding agents, prefix-conditioned identification with replay estimation,
  and judge-information manipulation showing that full-trace judges exhibit "systematic collider bias" (2608.22960). It
  is the closest prior work for (a) and (b) below. Twins differ in using pairs of logged runs with an A/A placebo, and
  branch points in using passive siblings with no re-execution.
- **Not new**, from a second check on the implicit channel (research/notes/novelty_implicit_channel.md; 74 arXiv and 10
  web queries, every id verified):
  - later content shifts LLM judgments about an earlier point (2609.13454 in clinical timelines; 2611.17167 in agents);
  - judges infer success from trajectory content without being told (R2E-Gym 2504.07164, 2606.09863, 2611.29354);
  - instructions reduce hindsight (2609.13454, Appendix F) and other judge biases (2601.14691, 2610.24320) without
    removing them, or fail to reduce them at all (anchoring, 2608.25869). Exp 7 and Exp 8 are replications on agent
    step labels.
- **Designs that build the implicit channel in on purpose.** Bidirectional and look-ahead process reward models
  (2508.01682, 2611.20755) feed later steps into step scores. That can help locate errors, but for a label meant to
  describe the prefix it is the leak measured here.
- **New:**
  - (a) twin invariance as a gold-free metamorphic test of step labels, with a same-outcome A/A placebo (metamorphic
    testing of LLM judges is itself established, e.g. 2610.28886, recorded in
    research/notes/citations_added_after_audits.md). For the
    implicit channel it is a cleaner instrument than truncation contrasts, which move more information and outcome
    information together, for a mechanism already shown in clinical timelines (2609.13454) and, for full-trace judges of coding agents, as
    collider bias (2608.22960);
  - (b) branch-point natural experiments in passive logs as a *causal-validity yardstick for judges* (novelty-audited)
    *and analytics* (rated residual novelty in a separate check, research/notes/novelty_check_natural_experiments.md, which ran no
    web searches and calls its verdict provisional);
    the held-out calibration (§5.1) was not novelty-audited;
  - (c) the reproduce-first reversal for the Llama-3.1 SWE-agent, measured by natural experiments: a new data point, not
    the first evidence that reproduction can hurt (prior work in §5.2, found in the release audit). The policy-calibration reading across
    a weak and a strong agent (§5.3) is a hypothesis offered here and was not covered by the novelty audit;
  - (d) a step-level measurement of the dashboard leakage share against an as-of control on a realistic sample (Exp 4).
    This was not novelty-audited, because the audit predates Exp 4. The mechanism is published (2611.29354) and the
    audit rates as-of judging as a remedy as not new, so this is at most a step-level replication expressed as a
    leakage share;
  - (e) execution-semantics negative controls for agent analytics (§4.2), rated partially novel. Negative controls are
    standard in epidemiology (Lipsitch et al. 2010), placebo-controlled cue tests on agent traces and trace judges are
    published (2610.22243, 2610.17747, 2605.23970), and so is a confident final message as a spurious success cue
    (2606.09863). What is new is deriving the controls from execution semantics. They are post-treatment: they can
    falsify a causal-driver claim, but they do not share the confounding of early behaviors and cannot calibrate it.
- **Exp 9-9d**, from a third check (research/notes/novelty_exp9.md; 94 queries, 62 arXiv abstracts verified; run on
  the Haiku Exp 9 and 9b results, before the Opus results and before Exp 9d existed):
  - **Not new:** verdict disclosure inflating a judge's process scores (2611.29354, +0.103 AUC, small open-weight actors;
    2608.22960, full-trace judges of Codex runs); counterfactual verdict cues flipping agent-as-a-judge verdicts,
    including Claude judges (2611.05662), and cue-anchored rationalization (2605.23970); the task-difficulty shortcut in
    pooled AUROCs (2611.08285, 2610.05572, 2609.03436, 2612.01106); judges at chance on same-instance resolved and
    unresolved pairs ("Persuaded, Not Informed", a non-peer-reviewed abstract); unreliable agent success reports
    (2609.20812, 2611.25760).
  - **Also not new:** live monitors catch few failures early, and post hoc and live diagnosis diverge (CatchBench
    2608.22808; ReplayRCA 2610.41025); early failure prediction for coding agents is limited (2610.35971). Exp 9's
    as-of results agree with these on matched pairs.
  - **Not found in prior work:** a true-versus-opposite verdict swap on agent traces; an equivalence result for
    judge-extracted factual tags under such a swap; a failure-driver ranking erased by label provenance alone; and
    judging without the verdict on pairs matched on both task and agent configuration, for frontier and product agents.
  - **Limits on generality:** endpoint-blind process scores do carry signal for weaker actors (2611.29354: 74.3% on
    matched within-task pairs; 2610.05572), and repository-grounded patch rubrics discriminate within a task
    (2611.23309, per-task AUROC 0.826). The Exp 9 claims are scoped to frontier agents, these judges, this cue and
    these four tags.
- **Exp 9d and 9e**, not covered by a novelty check: Exp 9d's pattern, a cue that moves the answer without being
  mentioned in the explanation, is the known unfaithfulness of model explanations (2305.04388; for reasoning models,
  2505.05410; both recorded in research/notes/citations_added_after_audits.md), measured here on trajectory judges.
  Exp 9e's context effect of batching was not novelty-checked.
- **Product novelty:** Judgment's public docs, blog and judgeval repo do not mention hindsight, outcome blinding or as-of
  judging (checked 2026-12-09), and judge alignment there is an agreement badge. So (a), (d) and as-of judging itself are
  new relative to its product. That check did not cover (b), (c) or (e); the docs hold one informal invariance rule
  ("ignore wording and formatting preferences that don't change the booking") that is adjacent to (e).

## 11. Limitations
- **Scope:** public benchmark runs of coding agents on Python repositories, judged against hidden tests, with two Claude
  judges. The stated-verdict cue is an explicit appended statement. Production sessions, human labels and other agent
  domains are not tested.
- **Datasets:** three public SWE datasets (Python repos: Nebius SWE-agent, SWE-rebench OpenHands and the SWE-rebench
  leaderboard). The twin experiments use one agent family (Llama-3.1 SWE-agent). The frontier-agent experiment (Exp 9)
  uses matched pairs rather than twins, so it tests the stated verdict, not the implicit channel on identical prefixes.
- **Exp 9-9e sample and rendering:**
  - Matched pairs exist only in (configuration, task) cells with both outcomes, that is, tasks the agent solves only
    sometimes. Within such cells the outcome may be harder to read than elsewhere, so the legibility results (Exp 9b
    and 9c) describe these pairs, not all runs.
  - The rendering truncates the later steps (300 characters per field; past 60 steps, the first 25 and the last 35), so
    the final patch is not fully visible in Exp 9b. Exp 9c shows the complete patch instead, but no test output.
  - One cue (the stated verdict), one window (the first 10 tool calls) and four factual tags. Exp 9d classifies
    rationales with one Opus classifier and no human check.
  - Exp 9 judged five items per context, which made Opus's swap effect larger (Exp 9e). The swap items were re-judged
    one per context; the as-of and no-verdict labels, and the forecasts of 9b and 9c, were not.
- **Judges:** Claude judges only (Haiku and Opus), and no human arm. Outcome-aware human annotators are known to share the
  bias (Caplan et al. 1991), but that is not tested here.
- **Twins:**
  - Real twins differ in reasoning text, so the identical *displayed* prefix is spliced. The twin difference is therefore
    an error about the displayed text, not about the runs' true Phase 1. The red team's check for a seam effect found
    none for Haiku (implicit quality effect +0.104 with the passed twin as donor, +0.111 with the failed twin), but
    Opus's on-track effect depends on the donor (+2.1 pp with the passed twin as donor, +16.7 pp with the failed twin,
    permutation p = 0.026; donor-balanced +9.4 pp [+4.2, +15.3], §3.1). The failed twin was the donor in 72 of 120
    pairs.
  - Twins are selected (k ≥ 4, ≤ 30-40 steps).
- **Action classes and estimand:**
  - Action classes are coarse and bundle reasoning with the command.
  - Natural-experiment effects are local to nodes where the policy actually branches (a LATE-like estimand), and are
    mostly first actions.
  - At depth > 0 they are identified only if earlier reasoning differences are ignorable.
- **Statistics:** Exp 7 and 8 use one judge (Haiku), and Exp 3's per-node truths are noisy (55% of nodes have no
  successes).
