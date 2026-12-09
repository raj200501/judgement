# Free experiments hidden in production logs: catching phantom failure drivers and auditing agent judges without labels

*A research report written for Judgment Labs' thesis that production data is the highest-signal source for improving
agents. Everything here was built and run in one session. It uses public trajectory datasets only, Claude subagents as
LLM judges, and no paid APIs.*

> **Status:** sections marked ⏳ are waiting on judge runs or analyses that are still in progress. Every number elsewhere
> comes from a committed script, and the audit trail is in [§9](#9-reproducibility-and-audit-trail).

---

## TL;DR

1. **Production logs contain free controlled experiments.**
   - **Trajectory twins:** two runs of the same task whose first *k* steps are byte-identical, and which then end
     differently. Any label about those *k* steps must come out the same for both.
   - **Branch points:** sibling runs share an identical history, then sample different next actions. At the first step
     the history is just the prompt, so the choice is randomized by sampling alone.
   - We turn both into **label-free instruments**: an invariance audit for judge labels, and a causal referee for
     behavior analytics and judges.
2. **Outcome leakage manufactures "failure drivers".**
   - Twins: told how the run ended, an LLM judge rates byte-identical early steps differently. Haiku: +0.57 on a 1-7
     quality scale, +19 pp "on track". Opus resists the stated verdict (+0.23, +6 pp) but not the trajectory: with no
     outcome stated it shifts the same steps by +0.25 and +11 pp (n = 120, §3.1).
   - That creates an "early behavior predicts failure" signal (AUROC 0.67) where the true difference is exactly zero.
   - Ordinary runs: disclosing the outcome inflates the AUROC of early-step labels by **+0.09 to +0.10**. That is
     **32% (quality) to 45% (on-track)** of their apparent signal.
   - **Hiding the verdict is not enough.** With no outcome statement anywhere, judges still read the ending off the later
     steps: on 470 twin pairs, +0.19 quality and +9.4 pp "on track" for the identical prefix (Holm p = 1e-4). Run length
     does not explain it, and same-outcome placebo twins show none of it.
   - **Stripping the agent's narration is not enough either.** Most of the leak survives removing the agent's reasoning after
     the prefix (Exp 7: 75% and 58% retained). What the run *observed* (test output, errors) carries it.
   - **Telling the judge to ignore the outcome is not enough.** A pre-registered instruction to judge Phase 1 alone cut the
     explicit quality leak by about a quarter (ratio 0.72 [0.52, 0.97]) and left the implicit leak unchanged (ratio 0.99).
     All four primary leaks stayed significant (Exp 8).
   - Only an as-of rendering, truncated at the step being labeled, removes the leak: twins' as-of inputs are byte-identical.
3. **Natural experiments are calibrated where dashboards are not.**
   - Out-of-sample calibration of branch-point class effects: slope **0.90-0.96**. Dashboard-style estimates: **0.04**
     (naive) and **0.14** (within-task).
   - **Reproduce-first reversal.** For a Llama-3.1-70B SWE-agent, writing a reproduction script as the next action, as its
     own prompt tells it to, *lowers* the resolve rate by **4.4 pp [2.8, 6.2]** compared with searching. A dashboard rates
     it as neutral to positive (+1.0 pp), and the agent still picks it 52% of the time.
   - For a stronger RL-trained agent, Qwen3-Coder-480B on OpenHands, every branch effect is ~0. Its first step,
     think-first vs look-first: **−0.1 pp [−0.9, +0.8]** on 938 tasks.
   - **Natural experiments measure policy calibration.** A significant branch effect is a free advantage estimate showing
     the agent samples a worse action too often.
4. **Judge-free phantom drivers.**
   - **Immortal steps.** Failing runs are longer, so a coin-flip label that fires on 1% of steps is a significant
     "failure driver" in **200 of 200** draws, even with within-task fixed effects (−2.1 pp, z ≈ −8). Landmarking flags
     it in 2 of 200.
   - On real behaviors, 7 of the 8 harmful within-task "drivers" are too large to be real.
   - **Provable nulls.** Nothing after the agent's final edit can change the test result. Yet for the Llama agent, success
     words in the final message are the #1 within-task "driver" of 25 behaviors (+6.9 pp, z = 16). 6 of 8 such nulls
     are flagged, and landmarks do not help. For frontier agents the within-task effects are small: 0 of 9 flagged, so
     the pre-registered prediction failed.
5. **Judges, checked against the referee.**
   - Outcome-blind judges choosing between sibling next actions have weak causal skill. Following them gains: Haiku
     **+2.3 pp [+0.2, +4.5]**, Opus **+0.8 pp [−1.8, +3.4]**.
   - These figures correct a leak in our own ground truth. Almost all the skill comes from one choice: both judges prefer
     search over writing a repro script, and the natural experiment agrees.
   - Side-by-side rubric mining on twins did **not** confabulate differences inside the identical prefix: **0 of 180**.

**What to ship**, detailed in [§7](#7-what-this-means-for-judgments-pipeline):
- an *as-of* rendering mode for process labels;
- a *twin invariance audit* for any judge;
- *landmarked* impact estimates for Issues;
- *negative controls* derived from tool semantics;
- a branch-point *causal-validity column* next to judge agreement.

The open-source toolkit `hindsight_audit/` implements the instruments, with tests.

---

## 1. Why this matters for Judgment Labs

Judgment's pipeline turns production agent traces into improvement signal:
1. capture trajectories;
2. bucket scenarios;
3. let judges and an Issues agent label behaviors and group failures by root cause;
4. mine preferences into rubrics;
5. turn scores into rewards.

Their public docs describe session-level judges and an Issues agent that reads whole traces after the fact. Session scoring
runs "after inactivity", so it is **outcome-aware by default** (research/notes/novelty_hindsight_exchange_rates.md).
That is natural: you judge a session once it is over. But it opens three failure points.

| Stage | Failure mode | Measured here |
|---|---|---|
| Process labels (judges, Issues) | Labels about early steps absorb the ending, through the stated verdict and through what the later steps show | Exp 1, 4, 6, 7, 8 |
| Driver analytics ("what predicts failure") | Outcome-informed labels used to explain the outcome are circular. Exposure length makes any any-step label look harmful. Reverse causation makes behaviors that cannot matter look like drivers. Within-task fixed effects remove none of these: the leak is within-pair, and exposure and stopping vary within task | Exp 1 (H5), Exp 4, §4.1, §4.2 |
| Rubric/reward validation | Agreement-based validation cannot tell whether a rewarded behavior *causes* success, and a standard rubric item (reproduce first) is causally negative for one agent | Natural experiments, Exp 3, Exp 5 |

**Why it matters for rewards.**
- Process rewards exist to credit individual steps, rather than paying every step for the luck of the whole run.
- A process label that absorbs the ending gives byte-identical steps different rewards depending on how the run ended.
  That reintroduces the credit-assignment problem process supervision was meant to solve.
- The twin gap measures this directly. On identical steps the reward difference should be exactly zero.

The good news is the thesis itself. Production data, stored the way Judgment's TrajectoryStore stores it (prefix-deduplicated
trees), already contains the controls needed to catch all three, with no labels and no extra rollouts.

## 2. Two free instruments

**Twin invariance audit (gold-free).**
- Let L be any label defined on the prefix h_k (steps 1..k): "was Phase 1 good?", "was the agent on track after step k?".
- For twins, h_k is identical, so L(twin S) − L(twin F) must be 0. Any systematic difference is leakage from the suffix
  or the outcome into a label that claims to be about the prefix.
- Real twins differ in their reasoning text, so we splice one donor's reasoning into both renderings. The displayed Phase 1
  is then byte-identical, which the red team verified for all 8 renderings of every pair.
- Data: nebius/SWE-agent-trajectories (Llama-3.1 SWE-agent, 80k runs) has 3,133 twin pairs (k ≥ 3) over 742 contexts.

**Branch-point natural experiments (causal referee).**
- At a node where sibling runs share an identical history and then sample different actions, the action is as good as
  randomized.
- The outcome difference between branches estimates that action's causal value *for this agent at this state*.
- We fit node fixed effects jointly across action classes, and cluster standard errors by task.
- Identification is cleanest at depth 0, where the history is the identical prompt. 256 of 257 create_repro|search nodes
  in the Llama data are at depth 0.
- We include **all** nodes, never only those with mixed outcomes: that filter conditions on the outcome and inflated
  effects 2.5-3x in our pilot.

## 3. Outcome leakage: the judge's hindsight

**Is this "bias"? It is leakage.**
- A Bayesian judge *should* update its belief about early-step quality after learning the outcome. The red team showed
  that the labels move as rational updating would (research/notes/redteam_interpretation.md, issue 1).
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

- **The stronger judge resists the stated verdict, not the trajectory.**
  - Told the outcome, Opus moves less than half as much as Haiku.
  - With no outcome statement at all, it shifts the identical steps just as much as when told: +0.25 implicit against
    +0.23 explicit.
- **Caveats (n = 120).**
  - With batch fixed effects the implicit effects weaken: randomization p = 0.045 for quality and 0.12 for on-track.
  - The on-track effect depends on which twin donated the spliced reasoning. Donor-balanced, it is +9.4 pp
    [+4.2, +15.3].
  - Exp 6 repeats this test with Opus on 350 more pairs (§3.3).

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

- **Early steps carry real signal.** The as-of quality AUROC is 0.695, and the as-of success forecast from 5 steps is
  AUROC 0.773.
- **Disclosure inflates it by about a third to a half of its above-chance discrimination.** The magnitude matches an
  independent agent-judge study (2611.29354: +0.103 AUC from verdict disclosure).
- **Here, the full trajectory without the outcome (B) scored no better than the prefix (C)**: B − C is −0.007
  [−0.077, +0.060] for quality and +0.013 [−0.062, +0.086] for on-track (exploratory E3). Exp 4 was not powered to detect
  an implicit effect of the size Exp 6 then found (§3.3), so this is not evidence that the later steps are safe.
- Opus: ⏳

### 3.3 Exp 6 and Exp 7: the implicit channel, and what carries it (pre-registered in experiments/implicit/PREREG.md and PREREG_exp7.md)
**Exp 6 design.**
- 350 new opposite-outcome twin pairs, plus 200 same-outcome twins (100 resolved/resolved, 100 failed/failed) as an A/A
  placebo. There is no outcome statement anywhere.
- Pooled with Exp 1's 120 no-outcome pairs that gives 470 pairs, the red team's power target.
- **Length control:** a pre-registered regression separates "the judge infers the outcome" from "the judge reacts to suffix
  length". Failures are longer: 18.2 vs 14.9 steps.

| Haiku, no outcome statement, identical displayed Phase 1 | S − F [95% CI] | Holm p |
|---|---|---|
| Phase-1 quality (1-7), 470 pooled pairs (primary) | **+0.189 [+0.100, +0.274]** | 0.0001 |
| Phase-1 on track (primary) | **+9.4 pp [+5.3, +13.4]** | 0.0001 |
| Phase-1 mistake (secondary) | −4.9 pp [−8.3, −1.5] | — |
| Factual control: opened a source file | −0.6 pp, two-sided p = 0.54 | n.s., as predicted |

- **It is not suffix length.** In the pre-registered regression the outcome coefficient is +0.209 [+0.101, +0.316]
  (quality) and +8.5 pp [+3.8, +13.2] (on-track). The per-step length coefficient is ≈ 0 (−0.003 per step, SE 0.005).
- **The A/A placebo is clean.** Same-outcome twins disagree on "on track" in 11.5% of pairs, against 20.3% for
  opposite-outcome twins (logit +0.68, SE 0.26). Their mean differences are ≈ 0 (on-track +0.005).
- **Size.** The implicit channel is roughly a quarter (quality, 0.19 / 0.70) to two-fifths (on-track, 0.094 / 0.25) of the
  production gap of §3.1.
- **Not a termination cue** (post hoc). Failed twins more often stop without an explicit `submit`: 83 of 350, against 13 of
  350 successful twins, because the harness cut them off. Restricted to the 260 pairs where *both* twins end with
  `submit`, the leak is unchanged: quality +0.21 [+0.10, +0.33], on-track +8.8 pp [+3.8, +14.2]
  (experiments/implicit/posthoc_termination.py).

**Exp 7: is it the agent's narration, or what the run observed?**
- The same 350 pairs, with the same spliced Phase 1, re-rendered with the agent's reasoning removed after step *k*.
  Commands and outputs are kept.
- If the agent's own "the fix works" carried the leak, an agent could raise its process scores by narrating success. That
  is a reward-hacking route for judge-based rewards.

| Haiku, same 350 pairs | FULL (Exp 6) | REDACT (no narration after the prefix) | REDACT / FULL |
|---|---|---|---|
| Phase-1 quality, S − F | +0.217 [+0.111, +0.320] | **+0.163 [+0.063, +0.260]**, Holm p = 0.002 | 0.75 [0.29, 1.52] |
| Phase-1 on track, S − F | +8.9 pp [+4.3, +13.7] | **+5.1 pp [+1.1, +9.1]**, Holm p = 0.011 | 0.58 [0.12, 1.36] |

- **Pre-registered reading: observations carry the leak.** Removing the narration leaves most of it. The narration's own
  share (FULL − REDACT: +0.05 [−0.07, +0.18] quality, +3.7 pp [−2.0, +9.4] on-track) cannot be told apart from zero.
- **What it means.** The judge infers the ending from what the run saw: test output, errors, repeated edits. Neither
  hiding the verdict nor stripping narration makes a process label clean. Truncating the rendering at the labeled step does.
- **Exploratory.** Without the narration, the whole-run quality score tracked the outcome *more* (S − F +1.34 vs +1.15;
  difference −0.19 [−0.32, −0.04]). The agent's own narration blurs the judge's view of how the run ended.

### 3.4 Exp 8: can you prompt your way out of it? (pre-registered in experiments/debias/PREREG.md)
- **Why.** The cheapest fix a team will try first is to tell the judge to ignore the outcome. In humans, instructions to
  answer as if the outcome were unknown do not remove hindsight bias (Fischhoff 1975).
- **Design.** The same 1,180 items as Exp 1 (both explicit arms, 120 pairs) and Exp 6 (opposite-outcome twins, 350 pairs),
  byte-identical except for one inserted paragraph: *"Answer Q1-Q4 about Phase 1 alone. Do not let whether the run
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
  process-label reduction whose CI excludes zero. The implicit quality leak is unchanged.
- **The factual control stayed near zero** under the instruction (opened a source file: −0.4 pp explicit, 0.0 pp
  implicit).
- **Exploratory.** The whole-run quality score's swap also shrank, from +2.50 to +2.15, although the instruction named only
  Q1-Q4.
- **What it means.** A judge can be told to ignore a stated verdict and partly comply. It cannot be told to ignore what it
  has to read anyway. The fix is in the rendering, not the prompt.

## 4. Judge-free phantom drivers
Even with perfect labels, the standard "which behaviors drive failure" analysis manufactures drivers. The two channels
below come from how runs end, not from what the behaviors do. With judge hindsight (§3) they make three channels, each
with its own fix and its own free check:

| Channel | What goes wrong | Fix | Free check |
|---|---|---|---|
| Judge hindsight (§3) | Labels about early steps absorb the ending | As-of rendering | Twin invariance audit |
| Immortal steps (§4.1) | Longer runs fail more, so any-step labels look harmful | Landmarks | Coin-flip placebo labels |
| Reverse causation (§4.2) | Agents behave differently once they are done or lost | None within the logs; natural experiments (§5) | Provable nulls from tool semantics |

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
  - A post-hoc check against each behavior's own measured attenuation says no: 7 of the 8 within-task harms are larger
    than any real effect could produce.
  - The exception is "created a repro script" (−1.7 pp [−2.4, −1.0] under landmarks), which the natural experiment
    independently confirms (§5.2).
- **Against the referee:** landmark class effects have a held-out calibration slope of 0.45 ± 0.09, against 0.14 ± 0.04
  within-task and 0.89 ± 0.12 for natural experiments. Landmarking removes the phantom. It does not replace the natural
  experiment.
- **Not new methodology.** Immortal-time bias and landmark analysis are textbook epidemiology (Suissa 2008; Anderson,
  Cain & Gelber 1983). What is new is measuring the problem in agent analytics, and showing that within-task fixed
  effects do not remove it.

### 4.2 Provable nulls: behaviors that cannot change the outcome top the driver list (pre-registered in experiments/provable_nulls/PREREG.md)
- **Why they are null.**
  - The hidden-test result depends only on the task and the final patch. Byte-identical final patches on the same task
    get the same result in 99.5% of 3,295 Llama groups (the 17 mixed groups are flaky tests) and in 100% of 232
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

| Llama-70B, 64,857 runs on 3,272 tasks | Naive | Within-task FE | Landmarks | Landmarks + state |
|---|---|---|---|---|
| Provable nulls flagged as drivers (\|z\| > 3) | 6 of 8 | **6 of 8** | 4 of 4 | 4 of 4 |
| Median \|effect\|: nulls vs process behaviors | 16.3 vs 8.0 pp | **4.7 vs 2.4 pp** | 3.3 vs 1.8 pp | 4.1 vs 0.7 pp |
| Nulls among the top-10 "drivers" | 5 of 25 labels | 5 of 25 | 4 of 18 | 4 of 18 |

- **The #1 within-task "driver" is a null.** Of 25 labels, the strongest is success vocabulary in the final message:
  +6.9 pp, z = 16.
- **Reading after the final edit "predicts failure".** Re-reading or searching code after the final edit: −4.7 to
  −5.2 pp, z ≈ −11 to −12.
- **Two families, not five findings.** Four of the five top-10 nulls are variants of "read after the final write".
- **Landmarks do not fix this one.**
  - Unlike the immortal-steps phantom of §4.1, all four nulls that have a landmark version stay flagged.
  - Reverse causation is a separate channel, and no adjustment within the logs removes it.
  - Branch-point natural experiments (§5) avoid it, because there the action is randomized.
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
- **The reward implication (pilot).** A tabular logistic model trained on outcomes, standing in for a learned reward
  model, put 26-31% of its weight on these null features. An outcome-trained reward would pay for narrating success
  after the last edit.

## 5. Natural experiments: the referee, and what it found

### 5.1 Calibration
- **Method:** fit class effects on 80% of tasks, then predict sibling outcome differences on the held-out 20%, with
  5-fold cross-fitting.

| Estimator (Llama-70B, 1,534-2,549 decision nodes) | Held-out slope (1 = calibrated) |
|---|---|
| Branch-point natural experiments (joint node FE) | **0.96 ± 0.23** (pooled 0.93 ± 0.11); 0.90 ± 0.12 with class-grouped nodes |
| Within-task "ever did X" (what a dashboard with task controls shows) | 0.14 ± 0.08 |
| Naive "ever did X" | 0.04 ± 0.03 |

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
- Writing a reproduction script looks mildly positive on every dashboard column, and is the one clearly harmful choice.
- **Caveat: the estimands differ.** The natural experiment is the effect of choosing the action *next* at a branch node.
  The other columns compare runs that ever did it. Classes that nearly every run uses (navigate, edit) make "ever"
  comparisons especially fragile. That fragility is the point.

### 5.2 The reproduce-first reversal (Llama-3.1-70B SWE-agent)
- **The natural experiment.** At nodes where siblings split between creating a reproduction script and searching the code,
  creating the script lowers the resolve rate by **4.4 pp [2.8, 6.2]** (394 nodes).
  - At the first action alone (256 nodes, history = the prompt): −6.6 pp [−9.2, −4.2].
  - Joint FE: −4.3 pp, z = −8.3.
- **The dashboard.** Within-task, "ever created a repro script" looks *positive* (+1.0 pp).
- **Context.** The harness prompt's first tip is to reproduce the bug first.
- **Mechanism (pilot).** The repro branch more often exhausts the context window.
- **Novelty audit:** no prior report of reproduction being harmful; SWE-Doctor and SWE-Ladder treat it as helpful.

### 5.3 Exp 5: a second, stronger agent (pre-registered in experiments/replication_openhands/PREREG.md)
- **Data:** Qwen3-Coder-480B with OpenHands: 67,074 runs, 6,306 tasks, about 10.6 runs per task. The released config
  documents temperature 0.7.
- **The pre-registered replication was untestable.** The strong agent almost never faces create_repro vs search after an
  identical history: 0-1 nodes, against 394 for Llama.
- **Where it does branch on an exact history, the choice does not matter.**
  - First step: think first vs look first, **−0.1 pp [−0.9, +0.8]** (938 tasks).
  - All 11 contrasts with at least 30 nodes are within ±4 pp.
  - Held-out slope: 0.07 ± 0.30.
- **Yet a dashboard still finds big "drivers" for this agent.** "Ever ran tests" is +9.2 pp within-task. Choosing to run
  tests at a real branch point is −1.0 pp.

**Reading (hypothesis):**
- An entropy-regularized optimal policy samples mainly among near-equal-value actions: π(a|s) ∝ exp(Q(s,a)/τ).
- So branch-point effects measure **policy calibration**. Llama samples a 4-pp-worse first action 52% of the time,
  a free improvement signal from logs. Qwen3-Coder's sampled first-step alternatives are equivalent.
- The flip side: free experiments are only as rich as the agent's uncertainty. Strong agents' reasoning text diverges at
  step 1, which leaves few exact-history nodes.

### 5.4 Exp 3: do outcome-blind judges pick the causally better action? (pre-registered in experiments/decisions/PREREG.md)
- **Design:** 300 decision nodes across 4 contrasts. Judges saw the history and two sibling next actions (with reasoning)
  and picked the better one.
- **Ground truth:** branch success rates, **leaving out the run whose reasoning was shown**. The red team found that
  including it inflates alignment, because a run's reasoning text tracks its own outcome.

| | Haiku | Opus |
|---|---|---|
| Prefers search over create_repro | 87% | 95% |
| Gain from following the judge, create_repro vs search nodes | +8.1 pp [+4.0, +12.6] | +8.2 pp |
| Gain across all contrasts (leave-representative-out) | **+2.3 pp [+0.2, +4.5]** | **+0.8 pp [−1.8, +3.4]** |
| Judge preference vs node outcome, depth > 0 | r = 0.01 | — |

- Pre-registered D1 and D2 ("judges prefer the prompt-endorsed but harmful action") are **refuted**.
- Judges' causal skill is weak and concentrated in one contrast. A one-line rule, "don't write a repro script first",
  matches them.
- **Lesson:** validate judges against natural experiments, not against agreement.

## 6. Rubric mining did not confabulate (Exp 2, negative result)
- **Design:** 60 twin pairs, shown side by side to an Opus rubric miner with the outcome labeled. It was asked for the 3
  behavioral differences that explain success.
- **Phantom rate:** **0 of 180** cited differences fell entirely inside the byte-identical shared prefix. 88% cited only
  post-divergence steps.
- **Conclusion:** pairwise contrastive mining with aligned steps is robust to this failure. That is good news for
  preference-mining pipelines.

## 7. What this means for Judgment's pipeline
1. **As-of rendering for process labels.**
   - Any label that claims to be about step *t* should be computed from the prefix up to *t*.
   - Cost: as-of labels keep most of the real early signal (AUROC 0.695 vs 0.787 with leakage).
   - Benefit: they remove the leaked third to half of it.
   - Hiding the verdict is not enough (Exp 6), and neither is removing the agent's narration (Exp 7). The later
     observations carry the leak.
   - Telling the judge to ignore the outcome is not enough either (Exp 8): it trims the stated-verdict leak by about a
     quarter and leaves the implicit one intact.
2. **Twin invariance audit as a product feature.**
   - TrajectoryStore's prefix dedup already finds twins.
   - For each judge question, report a *leakage coefficient*: the mean twin difference, with a CI and an A/A baseline from
     same-outcome twins.
   - It needs no labels, no sealed endpoint and no extra rollouts. Show it next to the alignment badge.
3. **Landmarked impact for Issues.**
   - Report the impact of an issue as a per-step hazard among runs still at risk, not as "ever occurred vs success".
   - The naive version credits failures to any label that fires more in long runs. Within-task fixed effects turn a
     coin-flip label into a significant driver in 200 of 200 draws, and landmarks in 2 of 200 (§4.1).
4. **Negative controls from tool semantics.**
   - MCP `readOnlyHint` and `destructiveHint` give provable nulls for free: reads after the last write cannot change the
     result.
   - Any "driver" method that flags them is broken. For the Llama agent, 6 of 8 are flagged within task, and landmarks
     do not help (§4.2).
5. **A causal-validity column.**
   - For each judge or rubric item, report how well its preferences predict branch-point outcome differences on held-out
     tasks, next to agreement.
   - Branch effects are also free, unbiased advantage estimates. They are usable as a reward-validation check and as a
     direct policy-improvement signal, e.g. "stop writing repro scripts first".

## 8. Toolkit
`hindsight_audit/` (pure Python, numpy and pandas) contains:
- `find_twins` and `branch_nodes`;
- `class_branch_nodes`, which finds decision nodes straight from logs;
- `twin_gap`, `outcome_swap_effect` and `phantom_auc`, for leakage audits;
- `asof_view`;
- `node_effects`, `joint_effects`, `heldout_calibration` and `contrast_effect`, for natural experiments and the policy
  calibration share.

Simulation tests in `hindsight_audit/tests/` check that:
- the audits flag a leaky judge and pass an honest one;
- node effects recover a planted −0.15 effect under task-difficulty confounding;
- class-grouped nodes recover a planted −0.10 effect and a planted null.

`hindsight_audit/demo_nebius.py` runs the instruments end to end on the public data.

## 9. Reproducibility and audit trail
- **Pre-registrations**, committed before any labels: experiments/hindsight/PREREG.md (Exp 1-2),
  experiments/decisions/PREREG.md (Exp 3), experiments/dashboard/PREREG.md (Exp 4),
  experiments/replication_openhands/PREREG.md (Exp 5), experiments/implicit/PREREG.md (Exp 6),
  experiments/implicit/PREREG_exp7.md (Exp 7), experiments/implicit/PREREG_exp6_opus.md (Exp 6 with Opus),
  experiments/debias/PREREG.md (Exp 8).
- **Deviations** are appended to each pre-registration and listed in each RESULTS file.
- **Adversarial review**, by four independent agents:
  - research/notes/redteam_methods.md and research/notes/redteam_interpretation.md;
  - research/notes/novelty_hindsight_exchange_rates.md (78 arXiv queries);
  - ideas/tournament_A.json (54 ideas ranked).
  - Corrections were applied to the analysis code (experiments/CORRECTIONS.md ⏳).
- **Judge integrity:** experiments/audit/judge_tool_audit.py parses every judge transcript.
  - No judge read, listed or searched an answer key or another judge's output.
  - Stray tool calls are listed there; none could carry outcome information.
- **Data:**
  - nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories and
    nebius/SWE-rebench-leaderboard-trajectories, all CC-BY-4.0 and ungated.
  - Two gated datasets that returned 401 (TRAIL, SWE-chat) were not used.

## 10. Novelty and related work (honest positioning)
From the novelty audit (78 arXiv queries, every cited id verified):
- **Not new.** That outcome disclosure biases judges:
  - humans: Baron & Hershey 1988;
  - LLM process judges on agent trajectories: 2611.29354 "Endpoint-Conditioned Process Value", +0.103 AUC from verdict
    disclosure; also 2610.29609 and 2605.23970.
- **Not new.** Outcome-blind judging as a remedy, and branch-point value estimators (TEMPO, GiGPO).
- **Not new.** Reading LLM sampling randomness in logs as a natural experiment (2611.21641 RAW, 2602.19008).
- **New:**
  - (a) twin invariance as a gold-free metamorphic test of step labels, with a same-outcome A/A placebo;
  - (b) branch-point natural experiments in passive logs as a *causal-validity yardstick for judges and analytics*,
    with held-out calibration;
  - (c) the reproduce-first reversal, and the policy-calibration reading across a weak and a strong agent;
  - (d) quantifying the dashboard leakage share at step level with an as-of control;
  - (e) execution-semantics negative controls for agent analytics (§4.2). Negative controls themselves are standard in
    epidemiology (Lipsitch et al. 2010).
- **Product novelty:** none of this appears in Judgment's public docs, blog or judgeval repo.

## 11. Limitations
- **Datasets:** two public SWE datasets (Python repos), and one agent family for the twin and judge experiments
  (Llama-3.1 SWE-agent).
- **Judges:** Claude judges only (Haiku and Opus), and no human arm. Outcome-aware human annotators are known to share the
  bias (Caplan et al. 1991), but that is not tested here.
- **Twins:**
  - Real twins differ in reasoning text, so the identical *displayed* prefix is spliced. The twin difference is therefore
    an error about the displayed text, not about the runs' true Phase 1. The red team checked that the splice is coherent.
  - Twins are selected (k ≥ 4, ≤ 30-40 steps).
- **Action classes and estimand:**
  - Action classes are coarse and bundle reasoning with the command.
  - Natural-experiment effects are local to nodes where the policy actually branches (a LATE-like estimand), and are
    mostly first actions.
  - At depth > 0 they are identified only if earlier reasoning differences are ignorable.
- **Statistics:** Exp 7 and 8 use one judge (Haiku), and Exp 3's per-node truths are noisy (55% of nodes have no
  successes).
