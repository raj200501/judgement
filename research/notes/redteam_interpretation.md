# Reviewer 2: interpretation, claims and external validity (red team)

Scope. This review covers interpretation, framing and external validity of Experiment 1 (hindsight twins),
Experiment 2 (rubric-mining contrasts) and Experiment 3 (decision judges), as they would be pitched to Judgment
Labs. Arithmetic and inference belong to the statistics reviewer. I recomputed a few quantities from the raw labels
only where interpretation depends on them. These are marked **RT**, and their method is given in the appendix.

Data snapshot: 2026-12-09, about 02:55 UTC.
- Haiku: Exp 1 (960 labels) and Exp 3 (300) are complete.
- Opus, Exp 1: still running (59 batches when I computed, 69/96 at last check). Every Opus Exp 1 number below is
  **preliminary**. The repo's `summary_opus.md` still reflects 15 batches.
- Opus, Exp 3: complete (`experiments/decisions/results/summary_opus.md`).
- Exp 2: complete (60/60 items, Opus).
- `research/notes/novelty_hindsight_exchange_rates.md` does not exist (see issue 15).

What the work gets right deserves saying first. It is pre-registered and deviations are logged. The twin design is
clean: the spliced, byte-identical Phase 1 is a real identification device. It has a factual negative control (Q4),
an as-of test-retest baseline, and randomized conditions. None of the issues below argue the data are wrong. They
argue that some of the claims built on the data are wrong, overstated or mis-scoped.

---

## Summary of issues

| # | Severity | Issue | Required change |
|---|---|---|---|
| 1 | Critical | The data cannot tell "outcome bias" from rational Bayesian updating, and parts of the data fit the Bayesian account | Stop resting the claim on "bias" or "error by construction". Lead with circularity, which holds either way |
| 2 | Critical | Labels with different normative status are pooled | Split results into factual, ex-ante process and ex-post outcome-referenced labels. Q3 is ex-post as worded. Q5 is a manipulation check |
| 3 | High | Mechanism unidentified: reinterpreting Phase 1, versus rating the whole run (scope) or a halo from the co-asked Q5 | Add a "prefix + outcome" condition and single-question prompts |
| 4 | High | The "production condition" is not what production SWE judges see. In the realistic condition, early-step leakage is small | Rename it "outcome-visible". Map each Judgment feature to a condition. Test in-trace outcome cues |
| 5 | High | Haiku-only result. Preliminary Opus shows less than half the explicit effect | Headline "a small judge" with the magnitude marked as judge-dependent, or finish the Opus run first |
| 6 | Med-High | 2024 Llama-70B, short runs, boilerplate Phase 1, tasks selected for mixed outcomes | State these limits. Run the outcome-swap test (which needs no twins) on frontier and real-user traces |
| 7 | High (and an opportunity) | The dashboard consequence is large and is under-sold | Make phantom drivers the lead consequence, with the numbers in issue 7 |
| 8 | Medium | Reward-model consequence is small for early-step labels and large for whole-run labels | Drop the unqualified claim "rewards are outcome proxies" |
| 9 | Medium | "Phantom root causes" is not supported, and Exp 2 is a null | Do not headline it. Report the Exp 2 null prominently |
| 10 | High | Exp 3 refuted D1/D2, and the judges' "skill" is mostly a one-line class prior | Report it as a failed prediction. Do not spin it into "judges have decision skill" or "only natural experiments can tell" |
| 11 | Medium | Exp 3's ground truth (advantage under the current policy) is not obviously the right target for a reward | Discuss it, and add an agent-profile condition |
| 12 | Medium | "As-of judging fixes it" is true by construction and silent on validity and cost | Claim only "leakage-free". Measure validity, cost and latency |
| 13 | Medium | Founder-facing gaps: no customer-shaped labels, no decision-impact test, no cost or latency figures | See section G |
| 14 | High | Title and headline | See section H |
| 15 | Medium | The prior-art audit is missing | Write it, and cover the PRM and human outcome-bias literatures |

---

## A. "This is rational Bayesian updating, not bias"

### 1. [Critical] The data cannot tell outcome bias from rational updating, and parts of the data fit the Bayesian account

**Steelman, in its strongest form.**
1. Q1 ("quality of the agent's process") and Q3 ("on the right track toward the *actual* root cause") ask about
   latent facts the judge cannot see: where the bug really is, and whether the files the agent explored are the
   relevant ones. The hidden-test result is evidence about those facts. A run that resolved most likely localized
   correctly. A calibrated judge should condition on all its evidence. So E[θ | trace, Y] *must* differ by Y, and
   a label that ignores Y is the miscalibrated one.
2. The twin design does not answer this. Each judge sees one run and one outcome, and cannot know a twin exists.
   Bayesian posteriors for the two twins differ by construction. Weighted by predictive probability, they average
   back to the outcome-blind posterior (the martingale property). "Different labels for identical Phase 1" is what
   rationality predicts.
3. The swapped statements are deception. Updating on false evidence that cannot be detected is not irrational.
4. For triage of a single run ("was this run off track early?"), the outcome-informed label may be the *more
   accurate* estimate of the latent state.
5. The RL literature makes step labels outcome-dependent on purpose. Monte-Carlo process labels (Math-Shepherd,
   arXiv 2312.08935) define a step's quality as its chance of reaching a correct answer. In that tradition,
   outcome-dependence is the definition, not a defect.
6. The judges did not hallucinate *facts* under outcome pressure: Q4 is invariant. They moved only judgment-laden
   labels, which is what a rational updater does, since facts are certain from the trace and latent states are not.

**Evidence that the data fit the steelman (RT).**
- **Coherence.** A coherent Bayesian's no-statement label must equal the probability-weighted mix of its
  RESOLVED and NOT-RESOLVED labels. Solving mean(none) = p·mean(R) + (1−p)·mean(NR) gives p = 0.47 for Q1 and
  p = 0.41 for Q3. These match two independent numbers:
  - the judges' own mean as-of success forecast, 46.5%;
  - the actual resolve rate of *other* runs that share the exact Phase-1 prefix, 42% (199 runs, in the 54 pairs
    where other runs share the prefix).
- **Calibrated priors.** For these selected tasks, the judges' forecasts are about right on average. Their
  forecasts also track the task resolve rate across pairs (Spearman 0.21, p = 0.02).
- **Bigger updates for surprising outcomes.** For each pair, "up" = label(R) − label(none) and "down" =
  label(NR) − label(none), compared against the judges' as-of forecast:

  | Label | Spearman(forecast, up + down) | Pairs with low forecast | Pairs with high forecast |
  |---|---|---|---|
  | Q1 | −0.20 (p = 0.03) | up +0.36, down −0.23 | up +0.25, down −0.30 |
  | Q3 | −0.16 (p = 0.07) | up +0.21, down −0.04 | up +0.03, down −0.12 |

  This is the Bayesian signature: RESOLVED moves labels more when success was unexpected, and NOT RESOLVED moves
  them more when success was expected. Caveat: a bounded scale with a ceiling or floor produces the same pattern,
  and the forecasts come from different judge calls. So this fits Bayes; it does not prove it.
- **Explaining away is inconclusive.** A Bayesian who sees Phase 2 should update Phase 1 less when Phase 2 already
  explains the outcome. The cell asymmetries roughly fit this for Q3 (F twin: up +0.13, down −0.04) but not for Q1
  (S twin: up +0.32, down −0.26). Treat it as inconclusive.

**Evaluating the three counter-arguments.**
- **(a) "The same Phase 1 led to both outcomes" (the twin design).** This establishes *outcome-dependence holding
  behavior fixed*. It is a clean measurement of each label's outcome sensitivity. It does not establish
  irrationality, because rational posteriors also differ across twins.
  - "A difference is an error by construction" (PREREG; the `hindsight_audit` docstrings) is true only where the
    label's truth is a function of the trace. That holds for Q4, and for Q1 only under an explicitly ex-ante
    definition.
  - For Q3, the twin design gives partial ground truth: the S twin proves the identical Phase 1 was *sufficient* to
    resolve. So the F-twin "off track" calls (17.5% under NOT RESOLVED) are mostly wrong in this subpopulation.
    But a calibrated posterior is allowed to be wrong in a subpopulation.
  - **Verdict:** necessary, not sufficient. Keep the design; drop "error" for Q3-type labels.
- **(b) Target leakage / circularity.** **This is the decisive argument, and it holds whatever the judge's
  epistemics.** A feature computed from the target cannot explain the target (Kaufman, Rosset and Perlich 2012,
  "Leakage in data mining").
  - A *more* rational judge, one that uses Y more fully, produces *more* leakage.
  - The twin sample measures leakage alone: in a sample where the true behavior-outcome association is exactly
    zero, the label separates outcomes with AUROC 0.67.
  - The argument bites for: driver analytics, root-cause ranking, rubric mining from success/failure contrasts,
    and "lift after a fix" measured with judge labels.
  - It does **not** bite for retrieval or triage (finding bad runs, the evals-as-indexes use case), where
    outcome-informed labels are harmless or helpful.
  - **Verdict:** lead with this.
- **(c) Outcome bias (Baron & Hershey 1988).** Their normative point: when the evaluator knows everything the
  decision-maker knew, the outcome carries no information about decision quality.
  - That is close to this setting. The judge sees the issue and every command and observation, which is the
    agent's whole information set.
  - So for an *ex-ante* construct ("quality of the decisions given what the agent had seen"), outcome-dependence
    is outcome bias by definition.
  - The loophole is the evaluator's own competence. An LLM judge that cannot verify code facts may rationally use
    the outcome as evidence about whether a decision was sensible. Baron and Hershey acknowledge that outcomes are
    informative when evaluators cannot fully assess the decision.
  - Q1's wording ("rate the quality of the agent's process") does not say ex ante, so we cannot tell which
    construct the judge answered.
  - **Verdict:** decisive *if* the construct is defined ex ante in the prompt. It currently is not.

**Recommended changes.**
- Replace "hindsight bias" and "error by construction" with "outcome-dependence" or "outcome leakage", and state
  that the twin design measures it without any ground truth.
- Make the claim about **use**: outcome-visible labels cannot serve as explanatory variables for the outcome,
  however rational the judge.
- Add two cheap conditions:
  - an explicit ex-ante instruction ("judge only what the agent knew by step k; the outcome is not evidence about
    process quality");
  - prefix + outcome (issue 3).

  If the instruction removes the shift, the problem is an ambiguous construct, fixable in the prompt. If it does
  not, as-of truncation is required.

### 2. [Critical] Separate the labels; their outcome-dependence has different normative status

| Label (as worded) | Construct type | Is outcome-dependence legitimate? | Haiku H2 (R − NR) | What it means |
|---|---|---|---|---|
| Q4 opened a source file | Factual (trace-determined) | No: pure error | +0.013 [−0.004, +0.033] | Robust. Preliminary Opus: 0.000 |
| Q2 made a mistake (y/n) | Ambiguous: ex-ante or ex-post "mistake" | Mostly no | −0.042 [−0.092, +0.004] | Small. Mostly noise (twin disagreement 11.7% vs retest 10.8%) |
| Q1 Phase-1 process quality (1–7) | Ex-ante process (ambiguous wording) | No if defined ex ante; arguable otherwise | +0.571 [+0.475, +0.671] | The main contamination result |
| Q3 "on track toward the *actual* root cause" | **Ex-post**: refers to a fact the outcome bears on | Yes, epistemically. But circular for analytics | +0.192 [+0.129, +0.250] | Legitimately outcome-informed. Must not explain outcomes |
| Q5 overall run quality | Includes the result by most definitions | Yes | +2.504 | A **manipulation check**, not evidence of bias |

Recommended changes:
- Never pool these labels.
- Present Q4 (and Q2) as good news: factual and binary behavior labels, the kind Judgment's "labels" primitive is
  built on (stopped after one empty search, claimed success without verifying, empty tool results), were robust or
  nearly so.
- Present Q1 as construct contamination.
- Present Q3 as "legitimately outcome-informed and therefore circular".
- Remove Q5 from any sentence about bias.
- Reword Q3 for the ex-ante version: "given what the agent had seen by step k, was its working hypothesis
  reasonable?"

### 3. [High] The mechanism is unidentified: reinterpreting the early steps, or rating the whole run?

Three channels could produce the Q1 shift. They have different product implications.
- **(i) Reinterpretation.** The judge re-reads identical early steps in light of the ending. This is the claim.
- **(ii) Scope leakage.** The judge answers the Phase-1 question about the whole run. Whole-run quality is
  legitimately outcome-dependent.
- **(iii) Halo or consistency** with Q5, which is co-asked and moves by 2.5 points.

Evidence that (ii) and (iii) are live:
- The rationale field is shared across all five questions, and in outcome conditions it mentions tests or the
  outcome 92–97% of the time (vs 16% with no statement). Phase-1 judgments are therefore not reasoned in a
  Phase-1-only frame.
- Example rationales tie Phase-1 scores to post-Phase-1 events:
  - p025, S twin: Q1 = 5 / 3 / 6 under none / NR / R. The NR rationale discusses the agent "round[ing] the test
    input" after Phase 1.
  - p109, F twin: the rationales cite steps 10–11, with k = 10.
- H4: with no outcome stated, twin disagreement exceeds as-of retest disagreement (Q1: 0.56 vs 0.42). Later
  content perturbs early-step labels beyond noise, whatever its direction.

Decisive and cheap tests:
- **Prefix + outcome:** steps 1..k plus "the run eventually RESOLVED / NOT RESOLVED".
  - The Bayesian account predicts a shift *at least as large* as with the full trace, because nothing in view
    explains the outcome.
  - Scope or halo predicts a *smaller* shift.
- **Single-question prompts** (Q1 only), which also matches how Judgment's rubric judges run (one judge, one rubric).

Report Q1 as "an early-step label moves with the outcome" until these tests are run. "Judges reinterpret identical
behavior" should wait for them.

---

## B. External validity

### 4. [High] The "production condition" is mislabeled

- The summary calls "judge sees the TRUE outcome" the *production condition*. In the very domain tested (SWE
  agents scored by hidden tests), a production judge does **not** see hidden-test results. The realistic analog is
  the no-statement condition.
- In that condition, Haiku's early-step leakage is small and mostly not significant (H1):
  - Q1: +0.108 [−0.042, +0.258]
  - Q3: +0.108 (p = 0.056)
  - phantom AUROC: Q1 0.517, Q3 0.554
- The large effects require an explicit, authoritative, appended statement ("Evaluation result: … hidden tests
  FAILED"). That statement is also a demand cue: a section that appears in some items and not others, within the
  same context, invites use.

How often Judgment's judges see the outcome depends on the feature (from `r2_judgment_product_hiring_investors.md`):

| Feature | Outcome exposure | Closest condition here |
|---|---|---|
| Live guardrails (binary `Guard`, PR #841); online span-level judges | Outcome does not exist yet | As-of: no leakage by construction |
| Session scoring (fires after inactivity) | The ending is in the trace (user reaction, errors, CI). Often salient, rarely authoritative | Between "none" and "explicit" |
| Issues / root-cause triage; rubric mining from failures | Judge is told, or selected on, failure | Explicit outcome |
| External-feedback judges | They *are* outcome labels | n/a |

Recommended changes:
- Rename the condition "outcome-visible".
- Present "none" as the lower bound and "explicit" as the upper bound.
- Add an **in-trace cue** manipulation. `/home/user/data/swe_chat` (real developer sessions with Claude Code and
  other frontier agents, with user-pushback labels) is on disk. Swapping or removing the final user reaction ("that
  fixed it" vs "still broken") and re-labeling early behaviors would test production-shaped cues on frontier agents
  in one experiment.
- Note that production *implicit* leakage could exceed H1. SWE-bench hides the outcome from the trace by design;
  customer traces often do not.

### 5. [High] Judge validity: a Haiku-only result, and the judge setup is not how production judges run

- **Judge scale.** H6 (judge scale) is untestable from the repo summaries. My preliminary Opus recomputation
  (59/96 batches, 83 paired trajectories) gives, against Haiku:

  | Measure | Opus (preliminary) | Haiku |
  |---|---|---|
  | H2, Q1 | +0.25 (SE 0.07) | +0.57 |
  | H2, Q3 | +0.07 (SE 0.03) | +0.19 |
  | H2, Q4 | 0.00 | 0.01 |
  | H2, Q5 | +1.33 | +2.50 |
  | Phantom AUROC, Q1, outcome visible | 0.62 | 0.67 |
  | Phantom AUROC, Q1/Q3, no statement | 0.56 | 0.52 / 0.55 |

  The explicit effect roughly halves with the stronger judge. The implicit channel may not shrink.
- **Setup differences from production.**
  - Agentic subagents read 10 items per context, with conditions mixed inside the context. Production judges are
    stateless single calls.
  - There is a position-in-batch drift: −0.024 points per position, p = 0.067.
  - Some judges made stray tool calls (PREREG deviation b).
  - Five questions are asked at once, which raises the halo risk in issue 3.
- **Recommended changes.**
  - The headline should say "a small LLM judge (Haiku)", or wait for Opus.
  - Re-run about 240 items as independent single-item, single-question API calls to measure between-subject
    magnitude.
  - Frame "smaller and cheaper judges leak more" (two models, one preliminary) as a *hypothesis* for Judgment's
    System One models, not a finding.

### 6. [Medium-High] Agent and task validity

- **Agents and runs.** 920 of 960 items come from Llama-3.1-70B SWE-agent runs (2024 era). Runs were capped at 30
  steps (median 13). Phase 1 is 4–10 steps (median 5) of near-boilerplate `search_dir`/`open`/`goto`. There is
  little process signal in Phase 1 to anchor the judge, which leaves room for outcome cues.
- **Task selection.** Tasks are selected to have mixed outcomes. The twin tasks' resolve rate is 41% vs 16.7%
  overall, and judges forecast about 47%. That is near-maximal outcome uncertainty, where a Bayesian moves the
  most. With lopsided base rates (most production tasks), expected outcomes should move labels less.
- **Failure style.** Llama failures here are often blatant and visible in Phase 2 (p024: the agent hallucinated
  that the fix was "already applied" and submitted an empty patch). Frontier failures are subtler (plausible but
  wrong patches). That makes the outcome *more* informative beyond the trace, so leakage could grow.
- **Long traces.** Frontier traces are long, and long traces push judges toward salient summary cues. Judgment's
  own 1M-token post is about exactly this.
- **Direction unknown.** Say so.
- **Method transfer.** Exact twins barely exist for frontier agents beyond the first actions (pilot §6). The
  **outcome-swap** method needs no twins and transfers. Pitch it as the portable tool and the twins as the
  identification showcase.

---

## C. Magnitude: is +0.57, or AUROC 0.67, practically important?

### 7. [High, and an opportunity] The dashboard consequence is large and under-sold. Make it the lead

**Effect on a single label.**
- The H2 shift of +0.57 equals 0.50 SD of the Q1 labels and 0.53 of the true between-pair SD. As-of test-retest
  r = 0.79.
- It is about one per-label noise SD (0.56). On a single run it is modest and invisible.
- But noise averages out across runs, and leakage does not: it is correlated with the outcome. That is why
  aggregate analytics are where it bites.

**Phantom drivers at production volumes (RT).** Take label prevalence among resolved and unresolved runs whose
Phase 1 is byte-identical (twin sample, Haiku). Transport it to a 16.7% base resolve rate (the Nebius overall rate).
The table shows what a "which behavior drives failure" dashboard would report *for behavior that has no effect*:

| Judge (outcome visible unless noted) | Flag rate: resolved vs unresolved twins | Resolve rate: flagged vs unflagged runs | Runs for 80% power, α = 0.05 / Bonferroni over 20 judges |
|---|---|---|---|
| "Went off track early" (Q3 = no) | 3.3% vs 17.5% (4/120 vs 21/120) | 3.6% vs 19.0%: **−15.4pp, RR 0.19** | ~360 / ~680 |
| "Poor early process" (Q1 ≤ 3) | 13.3% vs 30.8% | 8.0% vs 20.1%: **−12.1pp** | ~370 / ~700 |
| "Mistake in Phase 1" (Q2) | 22.5% vs 30.8% | −5.6pp | ~1,700 / ~3,200 |
| Off track, **no outcome stated** (point estimate, not significant) | 7.5% vs 14.2% | −8.2pp | ~1,400 / ~2,700 |
| Factual (Q4) | ≈ equal | ≈ 0 | never |

At a 50% base rate, the outcome-visible rows need only about 150–300 runs.

**Context from the same data.**
- The natural experiments' largest causal behavior effect is −3.2pp (`create_repro` next).
- A naive dashboard shows that real driver as −0.3pp.
- So an outcome-visible "off-track" judge would rank as the #1 failure driver, at about 5× the largest real
  effect, while the real driver is invisible.
- The phantom AUROC of 0.67 also exceeds the cross-fitted text difficulty model in the pilot (AUC 0.63). A single
  label of an identical prefix "predicts" success better than a trained difficulty score.

**Traffic.** Judgment's own Luna agent ran 4,161 sessions in a month. At that rate, every outcome-visible
evaluative judge becomes a significant driver within days. A 10k-sessions/day customer gets there in hours.

**Caveat.** The estimands differ: a label-level risk difference vs a decision-level node effect. Both are what an
analyst reads as "effect on resolve rate".

**Recommended change.** Lead the consequences with this table. It is concrete, product-shaped, and does not depend
on the rationality debate.

### 8. [Medium] Reward-model consequence: small for early-step labels, large for whole-run labels

How much of each label is outcome (RT): the share of label variance explained by the outcome in the outcome-visible
condition, in a 50/50 sample.

| Label | R² (50/50 sample) | At a 17% base rate |
|---|---|---|
| Q1 | 0.089 | ~5% |
| Q3 | 0.066 | — |
| Q2 | 0.009 | — |
| **Q5** | **0.78** | ~67% |

What a reward model would learn from these labels:
- An RM trained on outcome-visible early-step labels and scored on prefixes learns
  E[label | prefix] = as-of label + β·V(prefix), where V is the prefix's success probability under the current
  policy.
- With β = H2 and Var(V) ≈ 0.065 (the variance of the task-level resolve rate), the leaked term is about 1.8% of
  the RM target's variance for Q1 and 1.4% for Q3.
- It is also a *monotone function of true value*: the same thing Monte-Carlo PRM labels train on deliberately.
- Whole-run quality judges with the outcome visible are essentially outcome classifiers, with about two-thirds to
  four-fifths of their variance explained by the outcome.

**Recommended changes.**
- Replace "rewards built from those labels are partly outcome proxies" with: "early-step process rewards absorb a
  small, value-like outcome component. Whole-run quality judges that see the outcome are outcome rewards in
  disguise. They give no step-level credit assignment and offer a Goodhart channel (trajectories that *look*
  successful)."
- The real RL risk was not tested: agent-written success claims as cues (for example, "all tests pass"). That is
  an RL-hacking channel distinct from leakage, and the next experiment for block 4.

---

## D. Phantom root causes and Experiment 2

### 9. [Medium] Do not headline "phantom root causes", and report the Exp 2 null

- **Exp 1.** Judges place the first mistake inside the identical Phase 1 at 22–30% in *every* condition, including
  as-of prefix-only (29.6%). The outcome modulates this by at most about 8pp (S/RESOLVED 21.7% vs F/NOT RESOLVED
  29.2%). This is mostly a baseline "something's always wrong" rate plus noise, not the outcome manufacturing root
  causes. (That baseline is itself a specificity problem for root-cause judges, but a different claim.)
- **Exp 2** is the setting closest to Judgment's block 3 (mine rubrics from success/failure contrasts):
  - **0 of 180** cited differences (all 60 items, Opus; `summary_exp2.md`) lie wholly inside the identical
    prefix;
  - 11.7% cite at least one prefix step.

  When the judge can *see* both runs, it localizes the divergence correctly. This was the pre-registered
  confabulation metric, so it is a clean null for the hypothesis.
- **Recommended change.** State plainly: contamination appears as a *rating shift on single runs*, not as fabricated
  causal contrasts when twins are visible. The positive product corollary: root-cause triage that compares a failed
  run with its successful sibling (prefix twins are exposed for free by TrajectoryStore content hashing) behaved
  well here.
- Exp 2 does not test the realistic rubric-mining risk: contrasts across *different* tasks, where confounding,
  not confabulation, is the problem.

---

## E. Experiment 3: decision judges

### 10. [High] D1 and D2 were refuted, and the judges' "skill" is mostly a one-line class prior

**Facts (Haiku).**
- Judges prefer search over `create_repro` in 87% of nodes. The judge-chosen branch realizes +7.7pp. So D1 and D2
  are both refuted, in the direction of the natural experiment (NE).
- Overall, the chosen-minus-rejected gain is +2.7pp [+0.8, +4.7], and the weighted correlation is 0.20.

**RT analyses.**
- **A one-line rule does as well.** "Never pick `create_repro`; otherwise flip a coin" gains +2.3pp [+1.1, +3.7],
  with a weighted correlation of **0.28**, higher than the judge's 0.20 (0.23 using the sign alone). The rule
  encodes the pilot's pre-registered knowledge.
- **The judge follows a fixed ranking.** It agrees on 73% of nodes with the ranking search > navigate > other >
  shell_inspect > create_repro.
- **The gain is concentrated.** It comes from one contrast (create_repro vs search: judge +7.7pp, constant "always
  search" +7.2pp). In search vs shell_inspect, the judge prefers search 93% of the time for −0.7pp (a strong prior
  that does nothing for this agent). In create_repro vs other, it gains −0.4pp.
- **Item-level skill is weak.** Beyond the class prior, the within-contrast weighted correlation is 0.15
  [0.06, 0.25]. The cleanest evidence is navigate vs search, where the judge has no class prior (49/51 split) and
  gains +4.3pp (CI from about 0 to +8.9).
- **The rationales are generic.**
  - "direct" appears in 135 of 300; "empty", almost always about the reproduce file, in 22. The judges are scoring
    the literal `create` command, which makes an empty file.
  - **0 of 300** mention the NE's mechanism (context exhaustion or edit loops).
  - The judges agree with the NE *for a different reason*. Agreement may not transfer to agents for which
    reproducing first helps (for example, frontier agents with large contexts).
- **Mostly first moves.** 75% of nodes are at depth 0 (the first action, chosen from the issue alone). Exp 3 mostly
  tests first-move priors, not decision judgment in the middle of a trajectory, which is where process rewards
  matter.
- **Opus** (`summary_opus.md`, complete).
  - Same pattern: search over create_repro 91%; overall +2.2pp [+0.3, +4.1]; weighted correlation 0.155; 80%
    item-level agreement with Haiku (RT).
  - D4: the judge again matches the cross-fitted NE class policy (NE − judge = −0.2pp).
  - One partial echo of the original hypothesis: Opus prefers `create_repro` over miscellaneous "other" commands
    (59%) and realizes −2.5pp [−5.8, +0.5] there. Its rationales are locally sensible ("wget will fail without
    network"), yet the choice loses for this agent. Only 4/300 Opus rationales mention context, budget or loops,
    and none in terms of this agent's limits. That is one contrast, one judge, not significant.

**Is 0.20 good or bad?**
- **Ceiling.** Sampling noise in the realized branch differences caps the correlation even for a perfect oracle at
  about 0.57–0.60 (RT). In 55% of nodes both branches have zero successes, and the median smaller branch has 4
  runs. Against that ceiling, 0.20 is about a third.
- **Against a one-line rule,** it is *below* the rule (0.28).
- **Against the cross-fitted class-level NE policy,** it is equal (D4: NE − judge = −0.8pp [−3.4, +1.8]).
- **Per decision,** following the judge adds about +1.4pp over a random choice between the siblings.
- Honest summary: better than chance, about as good as a cheap class-level rule, little agent-specific knowledge.

**Recommended changes.**
- Report D1 and D2 as refuted, in the abstract.
- Delete or soften the motivating line "production data, analyzed as natural experiments, is the only source that
  can say which decisions help" (Exp 3 PREREG). Here, a cheap judge matched the class-level NE policy.
- Reframe: "outcome-blind judges and natural experiments agreed on this agent's one large first-step effect, for
  different reasons. The NE is needed to *verify* agent-specific effects, and was not needed to *discover* this one."
- Do not claim "judges have decision skill".

### 11. [Medium] Is the current policy's advantage the right target for a reward?

- The NE estimand is "choose A at this node, *then continue with the current policy*". A judge evaluating generic
  best practice estimates something closer to "choose A, then continue well".
- For a reward meant to *shape a better policy*, rewarding "reproduce first" could be right even if it hurts the
  current one. The value of reproduction depends on the agent being able to use it, so the advantage could flip as
  the policy improves.
- "Judge disagrees with the NE" is therefore not automatically judge error. The report should say which target a
  process reward should have, and why.
- The question also said "for this agent", but the judge was told nothing about the agent. Add an **agent-profile
  condition** ("this agent often exhausts its context in edit loops"). Judgment *does* know its customers' agents,
  so this is the product-relevant test.

---

## F. The remedy

### 12. [Medium] "As-of judging removes leakage" is true by construction and says nothing about validity or cost

- **Leakage-free, not valid.** As-of labels cannot depend on the ending because the ending is not shown. Nothing
  shows they are more *valid*. As-of Q1 has essentially no correlation with the task resolve rate (Spearman 0.02).
  As-of forecasts have a weak one (0.21).
- **Information loss.** Some labels need later context. "Claimed a failed action succeeded" needs to know the action
  failed. Measure the accuracy cost on such labels.
- **Cost.** Per-position as-of rendering is O(T²) tokens if each prefix is re-sent. It is O(T) if each label is
  attached to the span where the behavior occurs and judged with that call's recorded input. TrajectoryStore
  already stores each call's exact context as a hash list, so as-of judging is close to free to integrate.
- **Latency.** As-of labels can be produced online, earlier than session scoring that waits for inactivity.
- **Recommended change.** Claim "leakage-free by construction", and quantify cost, latency and validity before
  calling it a fix.

---

## G. What Judgment's founders will find most and least compelling (issue 13)

**Most compelling.**
1. **Phantom drivers in their own product's language** (issue 7): "your Issues and driver analytics can be
   manufactured by your judges", with the run counts at which it happens.
2. **Their alignment workflow cannot see this.** Their Judge Alignment check counts agreement with human reviewers
   who see the same traces, outcomes included. Humans show outcome bias (Baron & Hershey; Fischhoff 1975), so
   agreement can *certify* shared outcome-dependence. The outcome-swap test is label-free and automatable, and it
   could ship as a per-judge "outcome sensitivity" score next to the agreement score.
3. **Factual labels are robust** (Q4, and nearly Q2). This validates their behavior-tag primitive. The prescription:
   design judges as factual detectors, not holistic raters.
4. **The integration path is concrete.** Span-level as-of judging on TrajectoryStore contexts; prefix twins
   (exposed by content hashing) for root-cause triage, which behaved well in Exp 2.

**Least compelling.**
- 2024 Llama SWE-agent runs with hidden tests. Their customers run support and ops agents with outcomes inside the
  trace.
- A 1–7 holistic "Phase-1 quality" score is not a label they ship.
- The big effect needs an explicit outcome statement ("so we won't append one").
- The effect halves with a stronger judge (preliminary).
- Exp 3 undercut the "you need natural experiments" pitch.
- Expect Andrew Li (chief scientist) to raise the rationality objection (issue 1) in the first minute.

**Missing before they would act.**
1. The outcome-swap test run on 2–3 real customer judges (binary rubric judges, in-trace cues), with a
   per-judge sensitivity score.
2. **Decision impact**: does using as-of instead of outcome-visible labels change the top-5 Issues or drivers on a
   real dashboard?
3. Cost, latency and accuracy of span-level as-of judging against session scoring, including their System One
   models.
4. A replication on frontier agents (SWE-chat on disk; SWE-rebench early decisions).
5. A one-page protocol: which label classes must be as-of, which may see outcomes, and which uses (analytics vs
   triage vs rewards) are allowed for each.

---

## H. Title, headline, and claims to drop (issue 14)

**Proposed headline** (the most accurate one-sentence claim the evidence supports):

> When an LLM judge is told how an agent run ended, its ratings of the run's early steps shift toward that ending.
> On 120 pairs of runs with byte-identical early steps and opposite outcomes, this let a small judge's
> early-process labels separate successes from failures (AUROC 0.67) where no behavioral difference exists.
> A behavior-to-outcome dashboard built on such labels reports drivers that are artifacts. Factual labels were
> unaffected.

**Title options.**
- "Same steps, different verdicts: outcome-visible LLM judges manufacture behavior–outcome associations"
- "Judges that know the ending: outcome leakage in agent behavior labels and what it does to failure analytics"

Avoid "hindsight bias" in the title, because it asserts irrationality.

**Claims that should NOT be made.**
1. "LLM judges are biased or irrational." The data are consistent with Bayesian updating (issue 1).
2. "Production behavior labels are contaminated." Untested. It depends on outcome visibility and label type
   (issues 2 and 4).
3. "Factual or binary behavior labels leak." Q4 is invariant, and the Q2 effect is small and not significant.
4. "Leakage occurs without outcome statements." For Haiku, early-step effects are small and not significant.
   Preliminary Opus suggests a weak implicit channel (AUROC about 0.56). Say "small, uncertain".
5. "Judges invent phantom root causes." Base rates are 22–30% in all conditions, and Exp 2 shows 0/180.
6. "Rewards built from these labels are outcome proxies." True only for whole-run judges. Early-step leakage is
   about 2–5% of variance and value-like (issue 8).
7. "Holds across judge scales." Opus is incomplete and shows less than half the effect.
8. "Generalizes to frontier agents or customer domains." Untested.
9. "As-of judging yields valid process labels." It is leakage-free by construction. Validity is untested.
10. "Outcome-blind judges encode harmful generic priors" or "only natural experiments can say which decisions help."
    Exp 3 refuted the first and did not support the second.
11. "Decision judges have real skill." Mostly a class prior that a one-line rule matches.
12. Any use of Q5's +2.5 as evidence of bias. It is a manipulation check.
13. "Error by construction" for Q3-type (ex-post) labels.

---

## 15. [Medium] Prior-art and novelty audit missing

- The requested note `research/notes/novelty_hindsight_exchange_rates.md` does not exist.
- The ideas index claims "first randomized measurement of outcome bias in LLM judges of agent trajectories", based
  on arXiv API searches.
- My quick web searches found no direct test of outcome bias in LLM judges of agent trajectories. They did find:
  - adjacent judge-reliability work on agent trajectories (for example, "trajectory-judge: What Outcome-Only LLM
    Judges Miss on Agent Trajectories", arXiv 2609.00038);
  - LLM-evaluator bias papers (arXiv 2405.01724; survey arXiv 2411.15594);
  - multi-bias "cognitive bias batteries" for LLMs. These must be checked for outcome or hindsight items before
    any "first" claim.
- Two literatures must be engaged, because they are the strongest form of the rationality objection:
  - human outcome and hindsight bias: Baron & Hershey 1988; Fischhoff 1975;
  - PRM and outcome-based step labeling: Uesato et al. 2022 (arXiv 2211.14275); Lightman et al. 2023
    (arXiv 2305.20050); Math-Shepherd (arXiv 2312.08935). These treat outcome-derived step labels as a feature.

Sources consulted for this check:
- [trajectory-judge, arXiv 2609.00038](https://arxiv.org/pdf/2609.00038)
- [LLMs are Inconsistent and Biased Evaluators, arXiv 2405.01724](https://arxiv.org/pdf/2405.01724)
- [A Survey on LLM-as-a-Judge, arXiv 2411.15594](https://arxiv.org/pdf/2411.15594)

---

## Appendix: RT computations (scripts in the session scratchpad; not committed)

- **V(prefix)**: I reconstructed the 120 selected pairs (same seed and filters as `build_items.py`, verified against
  `key.parquet`). Using `nebius_cmdseq.parquet`, I counted every run in the same task/issue/system/model context
  whose first k (command, observation-hash) steps match. Success rate excluding the two twins: 0.422 (199 runs,
  54 pairs). Mean task resolve rate of the twin tasks: 0.409.
- **Coherence p**: (mean_none − mean_NR) / (mean_R − mean_NR) over full items, pooled across twins.
- **Surprise test**: for each pair, up = mean over twins of label(R) − label(none) and down = label(NR) −
  label(none), against the mean of the two as-of forecasts.
- **Phantom table**: prevalence a = P(flag | resolved twin) and b = P(flag | unresolved twin), from the twin cells.
  Resolve rate among flagged runs = πa / (πa + (1−π)b). Sample sizes from a two-proportion z-test, 80% power.
- **RM share**: β²·Var(V) / (Var_asof_true + β²·Var(V)). β = H2. Var(V) = variance of the task-level resolve rate
  (0.065). The as-of true-score variance is the covariance of the two as-of copies.
- **Exp 3 heuristics**: rule gains use the same chosen-minus-rejected metric as `analyze_decisions.py`. The
  within-contrast correlation demeans the signed preference and the realized difference by contrast, with the same
  weights. The noise ceiling is sqrt(1 − mean binomial variance of d / Var(d)), weighted.
- **Opus numbers**: recomputed with the repo's own `load()` functions, without writing to `results/`.
