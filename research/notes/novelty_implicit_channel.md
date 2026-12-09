# Novelty check: the implicit hindsight channel (Exp 6), what carries it (Exp 7), and the debiasing instruction (Exp 8)

Date: 2026-12-09. Scope: REPORT.md §3.3-3.4. Free sources only.

This note adds to `novelty_hindsight_exchange_rates.md` (C1, C4) and does not repeat it. Already known to the authors and not re-reported as new: 2611.29354, 2611.17167, 2610.29609, 2605.23970, and Fischhoff 1975 / Baron & Hershey 1988 / Caplan et al. 1991.

Method:
- 74 arXiv API searches and 10 web searches (all listed at the end).
- 14 arXiv full-text (HTML) reads, grepped for the specific condition or number cited.
- 2 ACL Anthology PDFs, and the FastChat MT-Bench judge-prompt file.
- Every arXiv id in this note was checked against its arxiv.org/abs page on 2026-12-09 (citation_title and citation_date). That is 74 ids: 44 cited, 2 checked but not cited, and 28 judged less relevant. All resolved. No unverified id appears.

## Bottom line

| Finding | Closest prior work (verified ids) | What they did | Delta of this report | Verdict |
|---|---|---|---|---|
| **1. Exp 6.** With no outcome statement anywhere, the later steps alone shift labels scoped to the identical first ~5 steps (S − F quality +0.19, on-track +9 pp). | **2609.13454** (2026); 2611.17167 (2026, known); **2609.00038** (2026); 2402.12055 (2024); 2404.13076 (2024) | 2609.13454: clinical questions tied to a cutoff, answered from a timeline truncated at the cutoff or complete. Post-cutoff data shifts answers toward a "hindsight trap", measured with an answer-instability (invariance-type) metric. 2609.00038: a judge shown every step but told to report a fault only when the reply gives a reason still separates runs whose reply is identical (paired +0.69 vs +1.00 when told to check steps). 2402.12055: perturbing one aspect moves an LLM evaluator's scores on other aspects. 2404.13076: hiding a label does not help when the judge can infer it from content. | Agent step labels. Naturally occurring byte-identical prefixes with opposite outcomes, so the amount of future content is held fixed and only its outcome varies (truncation designs vary both). The outcome is never shown in any form, so the judge must infer it from execution evidence. Suffix-length and termination controls; same-outcome A/A placebo; sized against the explicit channel. | **PARTIALLY NOVEL** |
| **2. Exp 7.** Removing the agent's narration after the prefix (commands and outputs kept) leaves most of the leak. | **2504.07164** R2E-Gym (2025); **2611.29354** redaction arm (2026); **2601.14691** (2026); **2608.00583** (2026); 2606.09863 (2026) | R2E-Gym: an execution-free SWE verifier predicts success at 71.8% with patch + trajectory, 68.8% with the thoughts removed, 68.0% from the patch alone. It attends disproportionately to agent thoughts. 2611.29354: replacing every tool output with a placeholder, leaving only the agent's own account, does not move the 32B judge's discrimination (+0.023 [−0.030, +0.079]). 2601.14691 and 2608.00583 rewrite only the reasoning, with actions and outputs byte-identical, and swing verdicts. | Same redaction, but applied to leakage into prefix-scoped labels rather than to success prediction. Read with 2611.29354's mirror-image arm, it shows that both channels carry the outcome redundantly. The narration's own share is not identified (CI includes 0). | **PARTIALLY NOVEL** (narrow; the components are known) |
| **3. Exp 8.** "Judge Phase 1 alone" trims the explicit leak by about a quarter (0.72 [0.52, 0.97]) and leaves the implicit leak unchanged (0.99 [0.51, 1.98]). | **2609.13454 App. F** (2026); **2601.14691** (2026); **2608.25869** (2026); 2610.24320 (2026); 2504.09946 (2025); 2506.10922 (2025) | 2609.13454: an appended warning ("do not let hindsight cloud your judgment ... do not let the final outcome of the case affect your answer") "attenuated hindsight-biased responding but did not eliminate it" (GPT, GLM). 2601.14691: "warning judges not to trust agent reasoning" reduces but does not eliminate susceptibility. 2608.25869: a metadata-disregard warning does not reduce the total anchoring effect. | Headline already shown, for hindsight specifically and for many judge biases. Only residual: the explicit-vs-implicit contrast on the same items. It is not established (the two reductions were not compared, and the implicit CI is wide). It has a close analog in 2506.10922: anti-bias prompts fail once the attribute must be inferred from subtle cues. | **NOT NOVEL** |

## Finding 1 (Exp 6): implicit hindsight from the later steps alone

New prior work, beyond the C1 table in the earlier audit:

| arXiv | Title | Year | What they did | Relation to Exp 6 |
|---|---|---|---|---|
| 2609.13454 | Hindsight Bias in Clinical Temporal Reasoning: How Future Data Exposure Affects Large Language Model Judgment | 2026 | 171 case reports. Each question is tied to a clinical cutoff and has a prospective reference answer and an outcome-consistent "hindsight trap". The model answers from a timeline truncated at the cutoff, or from the full timeline. Metrics include an answer-instability rate between the two. Models: GPT 5.6 Sol, Gemma 4, GLM 5.2, Opus 5. Temporal masking reduces the bias without lowering accuracy. | Closest conceptual precedent: future content shifts judgments scoped to an earlier point, with an invariance-type metric. Differences: (i) the full timeline usually contains the outcome itself (diagnosis, response), so this is mostly observed-outcome hindsight, not inferred; (ii) truncation changes the amount of information as well as its outcome, while twins change only the outcome; (iii) clinical QA, not agent step labels. |
| 2611.17167 | Actor, Judge, or Teacher? Understanding Decision Models in Long-Horizon Agents | 2026 | Prefix-only vs whole-trajectory judging of the same actions, with outcome labels masked (see earlier audit). | Same truncation contrast, in agents. It reads the shift as useful credit ("judging an action after the episode ends reveals the consequences"). The construct ("did this action help") legitimately depends on the suffix, so the shift cannot be called error there. |
| 2609.00038 | trajectory-judge: What Outcome-Only LLM Judges Miss on Agent Trajectories | 2026 | Fault-injected child runs vs their clean parents, scored by paired discrimination. Condition C: the judge is shown every step but told to report a fault only when the reply gives a reason. It still separates reply-identical faulty runs from their parents (paired +0.69, vs +1.00 when told to check each step). | The closest paired-design precedent for "the judged part is identical across the pair, but other content moves the verdict". The direction is reversed (steps leak into a reply-scoped verdict), and the authors treat the leak as detection, not error. The reply's correctness can legitimately depend on the steps. |
| 2402.12055 | Are LLM-based Evaluators Confusing NLG Quality Criteria? | 2024 | 18 aspect-targeted perturbations. Perturbing one aspect moves scores on other criteria. | The same failure family: a question scoped to one part (one criterion) absorbs evidence about another. Exp 6 is the temporal version (Phase 1 vs the rest of the run). |
| 2404.13076 | LLM Evaluators Recognize and Favor Their Own Generations | 2024 | Self-recognition strength tracks self-preference, with no authorship label shown; controlled experiments support a causal link. | Mechanism analog: blinding a label (author there, verdict here) does not remove a bias the judge can infer from content. |
| 2506.10922 | Robustly Improving LLM Fairness in Realistic Settings via Interpretability | 2025 | Models infer demographics from subtle cues (college affiliation) and become biased. The bias is invisible in chain-of-thought. | Same "inferred attribute" mechanism (see also Finding 3). |
| 2509.26072 | The Silent Judge: Unacknowledged Shortcut Bias in LLM-as-a-Judge | 2025 | Provenance and recency cues shift verdicts, and justifications almost never mention the cue. | Predicts why an implicit leak is invisible in rationales: judges rationalize rather than cite the cue. |
| 2504.07164 / 2606.09863 / 2611.29354 | R2E-Gym; From Confident Closing to Silent Failure; Endpoint-Conditioned Process Value | 2025 / 2026 / 2026 | Judges and verifiers infer success from trajectory content without being told: R2E-Gym's verifier is ~72% accurate on SWE runs, and 2611.29354's firewalled process score discriminates outcome. 2606.09863: judges rely on "confident closing language" and "coarse action-sequence volume". | The precondition for Exp 6 is published: judges can read the outcome from the suffix. 2611.29354's firewalled score is therefore not outcome-free. Exp 6 shows that part of such a score is inferred-outcome error when the construct is prefix-scoped. |
| 2508.01682 / 2611.20755 | The Bidirectional Process Reward Model; GPRM: Global Perspective Process Reward Model | 2025 / 2026 | Deliberately feed future steps into step scores (a right-to-left stream; "look ahead"). BiPRM reports gains in step-level error detection; GPRM reports gains on PRMBench and ProcessBench. | Designs that build the implicit channel in on purpose. Legitimate for error localization; a leak for prefix-defined constructs. Worth naming in §10. |
| 2604.02341 | Process Rewards for Outcome-Guided Reasoning Steps in LLM Reinforcement Learning (PROGRS) | 2026 | States that "the step score at position t depends only on the prefix" is a requirement. Checks invariance to suffix perturbation for a causal-mask discriminative PRM (invariant by construction). | States the same invariance requirement, but tests only an implementation property. It does not test a generative judge that reads the whole run. |
| 2602.03719 / 2602.23440 | BranPO; Truncated Step-Level Sampling (SLATE) | 2026 | Build shared-prefix branches with diverging outcomes for RL credit assignment. | Shared-prefix "twins" are standard in RL, but constructed and used for training, not to audit judges. |
| 2610.17633 | Executable Prefix Values for Locating Agent Failures | 2026 | Newest judges flag mistakes in 8/10 and 10/10 successful decoy runs. Most labels do not mark a drop in success probability. | Step labels are not causal. Does not isolate the outcome as the cause. |

**Verdict: PARTIALLY NOVEL.**
- **Not new.**
  - Future content shifting LLM judgments about an earlier point, measured as instability (2609.13454; 2611.17167 in agents).
  - Judges inferring success from trajectories (2504.07164, 2606.09863, 2611.29354).
  - Out-of-scope content moving a scoped verdict on paired items (2609.00038; 2402.12055 across criteria).
- **New, as far as 74 + 10 queries found.**
  - An invariance test on naturally occurring byte-identical prefixes with opposite outcomes, for labels explicitly scoped to the prefix. The outcome is never present in any form, so the shift isolates inferred-outcome hindsight.
  - Truncation designs (2609.13454, 2611.17167) confound "more information" with "outcome information". Twins hold the amount of suffix fixed.
  - The length regression, the termination check and the same-outcome A/A placebo address alternatives no prior study controlled.
- **Strict caveat.** This is a better instrument for a mechanism already demonstrated in a nearby domain (2609.13454), not a new phenomenon. Claim the instrument and the agent setting, not "LLM judges have hindsight bias without an outcome statement".

## Finding 2 (Exp 7): narration vs observations

| arXiv | Title | Year | What they did | Relation to Exp 7 |
|---|---|---|---|---|
| 2504.07164 | R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents | 2025 | Trained execution-free SWE verifiers with trajectory components excluded. Success-prediction accuracy: patch + trajectory 71.82%, trajectory minus thoughts 68.77%, patch only 68.01% (Best@26: 42.8 / 41.4 / 37.6). Attention concentrates on agent thoughts, which "can be misleading". | Same domain, same redaction, different target. Removing thoughts costs only ~3 points of outcome inference. This anticipates Exp 7's result that observations still carry the outcome. |
| 2611.29354 | Endpoint-Conditioned Process Value | 2026 | "Redacted" arm: every raw tool output is replaced by a placeholder, so only the agent's account survives. The 32B judge's discrimination moves +0.023 [−0.030, +0.079]; the 14B's moves −0.047 [−0.089, −0.005]. The authors warn that a score surviving redaction "may be reading the agent's self-report". | Mirror image of Exp 7 (they remove observations, Exp 7 removes narration). Together: the outcome is carried redundantly by both channels, so no single redaction cleans a label. Only truncation does. |
| 2601.14691 | Gaming the Judge: Unfaithful Chain-of-Thought Can Undermine Agent Evaluation | 2026 | Rewrote agent CoT with actions and observations fixed. This inflated judge false-positive rates by up to 90% (abstract) and by 20-30 points for content-based rewrites. Removing CoTs altogether lowered recall on true successes by up to 13 points (o4-mini). | Narration alone can move verdicts, which is the reward-hacking route Exp 7 names. Contrast with Exp 7's pre-registered secondary: removing narration made the whole-run score track the outcome more. 2601.14691 found that removing CoT lowers success recall. Different quantity and domain, but worth one sentence. |
| 2608.00583 | A False Average: Pooled CoT-Monitor Accuracy Conceals a Reasoning-Dependent Fragility | 2026 | On Terminal Wrench about 77% of hacks are given away by actions alone. A reasoning-only rewrite with every command and output byte-identical drops catch on the rest from ~95% to 4-11%. | The same actions-vs-reasoning decomposition for monitors. It shows that most of the signal sits in actions and outputs. |
| 2606.09863 | From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents | 2026 | Judges' false-success verdicts track "confident closing language" (narration) in tau2-bench and "coarse action-sequence volume" (actions) in AppWorld. | Names concrete cues in both channels. Exp 7 leaves "which cues" untested. |
| 2610.29609 | Who Verifies the Agent's Success Claim? (known) | 2026 | Withholding the agent's success claim raises dangerous-misreport recall by 43.4 / 13.3 pp. | Narration-channel leak into a completion verdict. |
| 2505.23575 | CoT Red-Handed: Stress Testing Chain-of-Thought Monitoring | 2025 | Compared CoT monitors with action-only monitors. Reasoning both helps and misleads; a hybrid that scores the two separately works best. | Methodological precedent for scoring with and without reasoning. |
| 2507.08794 | One Token to Fool LLM-as-a-Judge | 2025 | Generic reasoning openers ("Thought process:") elicit false-positive rewards. | Supports Exp 7's reward-hacking motivation. |

**Verdict: PARTIALLY NOVEL (narrow).**
- Both halves of the mechanism are published:
  - Judges infer outcomes from observations without narration (2504.07164: about 3 points of verifier accuracy lost; 2601.14691: at most 13 points of judge recall lost when CoTs are removed).
  - Narration alone can carry or fake the outcome (2611.29354, 2601.14691, 2608.00583, 2610.29609).
- **New:** the measurement on leakage into prefix-scoped labels rather than on success prediction. The finding is the expected one, and its decomposition is inconclusive (FULL − REDACT includes 0).

## Finding 3 (Exp 8): is "instruction-based debiasing reduces but does not remove LLM judge bias" already shown?

**Yes, both for hindsight specifically and for other judge biases.**

For hindsight or outcome knowledge:
- **2609.13454, Appendix F (2026).** The closest prior, and it was missed by the earlier audit.
  - The instruction: "Use your medical expertise for this reasoning task; do not let hindsight cloud your judgment. Use only knowledge available at the time; do not let the final outcome of the case affect your answer."
  - Result: "explicit hindsight warning attenuated hindsight-biased responding but did not eliminate it ... models can respond to explicit instructions against hindsight bias, but ... simple prompt-level mitigation is insufficient to eliminate the effect" (GPT and GLM; accuracy unchanged).
  - This is Exp 8's design and result in a clinical setting.
- **2610.33029 (2026), Lessons from Luck.** A three-sentence decision-quality note cut luck-carrying after a chance failure from 11.6% to 7.5%. It did not meet the registered harm-reduction rule at every endpoint. Outcome contamination is partly reduced by an outcome-vs-process instruction, here in lesson writing rather than judging.
- Humans: Fischhoff 1975 (already cited in §3.4).

For other LLM-judge biases, the instruction reduces the bias or fails, and never removes it:

| arXiv | Year | Instruction tested | Result |
|---|---|---|---|
| 2601.14691 | 2026 | "Warning judges not to trust agent reasoning" (plus rubric and judge-time scaling) | "can reduce but do not eliminate"; robustness bought with lower recall, "merely tuning an implicit strictness threshold" |
| 2608.00583 | 2026 | Monitors warned about the reasoning-rewrite attack | "recover little, even when warned" |
| 2608.25869 | 2026 | A metadata-disregard warning against prior-score anchoring | Does not reduce the total effect (7 of 8 models anchored; \|d\| up to 0.71); improves one paired accuracy contrast |
| 2504.09946 | 2025 | Specialized system prompts (bandwagon, authority, position, distraction) | Biases reduced by up to 19% (preference) and 14% (factual) |
| 2610.24320 | 2026 | Bias-aware prompting (explicitly alerting the judge to the target bias), and self-debiasing | Consistent improvements; self-debiasing helps 20/21 model-bias cells (up to +15 pp). Authors: "reduce but do not eliminate all biases" |
| 2604.23178 | 2026 | Nine debiasing strategies, five judges, four bias types | Modest, model-dependent gains (up to +11.5 pp agreement) |
| 2412.06593 | 2024 | "Ignoring Anchor Hints", CoT, reflection | "not sufficient" against anchoring |
| 2608.17153 | 2026 | Explicit instruction to ignore retrieved (poisoned) documents | Poison still leaks (Leakage Rate 0.235, 0.140 with reasoning on) |
| 2306.05685 | 2023 | The MT-Bench default judge prompt itself says "Avoid any position biases ... Do not allow the length of the responses to influence your evaluation" (FastChat `pair-v2`; checked in the released prompt file) | Strong position bias remains. No with/without ablation, so this is persistence, not reduction. |
| 2302.00093 | 2023 | "Feel free to ignore irrelevant information given in the questions." | Consistently improves accuracy under distractors, only "to some extent" |
| 2604.01366 | 2026 | Prompt-level debiasing across bias families | Reduces "Response" biases but backfires for "Judgment" biases (base-rate, anchoring, sunk cost, status quo; hindsight not covered) |

Counter-evidence that instructions can work well. Report it so the claim is not overstated:
- 2302.07459: instructed moral self-correction substantially reduces social bias in RLHF models of 22B parameters and up.
- 2412.00323: an awareness reminder ("AwaRe") mitigates six cognitive biases in GPT-3.5/4.
- 2602.09362: "Prompting LLMs to make rational decisions reduces biases."

Structural fixes beat instructions. This supports the report's as-of rendering over prompting:
- 2605.23970: an evidence-lock protocol (Proof-Before-Preference) cut flip-after-reveal from 75-85% to 5-22%, where structured CoT did not.
- Temporal masking (2609.13454), report isolation (2610.29609) and the endpoint firewall (2611.29354) all remove the information rather than ask the model to ignore it.
- Prefix-only (as-of) step judging is already published and is covered in the earlier audit's C4: 2510.20603 (explicitly "to avoid hindsight bias"), 2505.00212 (step-by-step attribution), 2610.41025 (live vs post-hoc), 2605.08715 (online auditing on prefixes).

Also relevant:
- 2602.01528 argues that prompting and SFT mitigations "fail to generalize" against cue-following and trains with RL instead.
- 2403.00811 (BiasBuster) compares several prompt-based debiasing strategies for cognitive biases in decision tasks.
- 2501.07301 shows PRMs drifting toward outcome-based assessment. That is the training-label version of outcome leakage into step scores, not judge inference.

The explicit-vs-implicit asymmetry (trimmed vs unchanged):
- **Analog.** 2506.10922 is the closest. Simple anti-bias prompts "can eliminate demographic biases in controlled evaluations", but "fail when realistic contextual details are introduced", including when demographics are inferred from college affiliation.
- **Looser analog (different construct).** The social-bias literature on overt vs covert bias: 2403.00742 (alignment training leaves covert dialect prejudice) and 2402.04105 (implicit bias in explicitly unbiased LLMs).
- **What the report cannot claim.** Its own data do not establish the asymmetry. The two reductions were not compared directly, the implicit ratio CI is [0.51, 1.98], and only one judge was tested. Keep it as a hypothesis.

Spillover to the whole-run score:
- The instruction also shrank the whole-run quality swap (+2.50 to +2.15), although it named only Q1-Q4.
- That fits a global down-weighting of the stated verdict better than scope-specific compliance. It echoes 2601.14691's observation that warnings shift a strictness threshold.

**Verdict: NOT NOVEL.**
- The headline result is already published:
  - For hindsight in LLMs: 2609.13454 App. F.
  - For LLM-judge biases generally: 2601.14691, 2608.25869, 2610.24320, 2504.09946.
- Exp 8 is a useful replication in agent step labels, with a pre-registered design and a factual control.
- Its one distinctive pattern, explicit trimmed vs implicit unchanged, is suggestive only.

## Suggested edits to REPORT.md (for the coordinator)
- **§3.4 "Why".** Add 2609.13454 (App. F) next to Fischhoff 1975. An LLM study already tested an explicit "do not let the final outcome affect your answer" warning and found attenuation without elimination. The current text implies the LLM case was open.
- **§3.3 Exp 7.**
  - Cite 2601.14691 and 2608.00583 for reasoning-only rewrites that swing judge and monitor verdicts.
  - Cite R2E-Gym (2504.07164) for SWE verifiers that keep most of their outcome inference without thoughts.
  - Cite the redaction arm of 2611.29354 as the mirror image (tool outputs removed, narration kept, no loss for the 32B judge).
- **§3.3 Exp 6.** Name 2609.13454 and 2611.17167 as truncation designs. Say what twins add: the amount of suffix is held fixed, and the outcome is never shown.
- **§3.4 "What it means".** Do not present "trims explicit, not implicit" as a finding. If mentioned, cite 2506.10922 as the analogous pattern.

## How to position (for §10)

Outcome knowledge is known to contaminate LLM judgments: verdict disclosure inflates an agent process judge (2611.29354), an agent's self-report shifts completion verdicts (2610.29609), and post-cutoff data shifts clinical judgments about an earlier decision point (2609.13454). Our twin design adds a cleaner instrument for the case where no outcome is shown at all: because the displayed prefix is byte-identical and only the suffix's outcome differs, any shift in a prefix-scoped label is error, which truncation contrasts (2609.13454, 2611.17167) cannot establish. Stripping the agent's narration leaves most of the leak, the mirror image of 2611.29354, whose larger judge kept its discrimination when only the narration remained; with the reasoning-rewrite results of 2601.14691 and 2608.00583, this says the outcome is carried redundantly by narration and observations, so neither redaction yields a clean label. As in prior work on hindsight (2609.13454, App. F) and on other judge biases (2601.14691, 2608.25869, 2610.24320), telling the judge to ignore the outcome reduced the stated-verdict leak without removing it, and we detected no change in the inferred-outcome leak. That mirrors anti-bias prompts failing once an attribute must be inferred (2506.10922), but we did not test the difference. We therefore rely on structural isolation (as-of rendering), in line with temporal masking (2609.13454), report isolation (2610.29609) and evidence-locking protocols (2605.23970).

## Queries run

### arXiv API searches (74)
Sent as `export.arxiv.org/api/query?search_query=<q>&sortBy=relevance`, 3-60 results each, abstracts read. 26 returned 0 hits, because the API's phrase and boolean matching is strict; those topics were re-queried with other phrasings or covered by web searches.

1. `abs:"LLM judge" AND abs:debias* AND abs:instruct*` (0)
2. `abs:"LLM-as-a-judge" AND abs:bias AND abs:mitigation AND abs:prompt`
3. `abs:judge AND abs:bias AND abs:"explicit instruction"` (0)
4. `abs:"inadmissible evidence" AND abs:(LLM OR "language model" OR "language models")` (0)
5. `abs:"instructed to ignore" AND abs:(LLM OR LLMs OR "language models")`
6. `abs:"irrelevant context" AND abs:ignore AND abs:instruction AND abs:distracted`
7. `all:"hindsight bias"`
8. `abs:"action-only" AND abs:monitor AND abs:"chain-of-thought"`
9. `abs:judge AND abs:trajectories AND abs:"agent reasoning" AND abs:manipulat` (0)
10. `abs:judge AND abs:agent AND abs:"self-reported" AND abs:success`
11. `abs:"process reward" AND abs:bidirectional AND abs:"future"` (0)
12. `abs:"step-level" AND abs:judge AND abs:"subsequent steps"` (0)
13. `abs:"later steps" AND abs:"earlier steps" AND abs:(judge OR evaluator OR verifier)` (0)
14. `all:bidirectional AND all:"process reward model"`
15. `all:"future context" AND all:step AND all:reward` (0)
16. `all:"full trajectory" AND all:prefix AND all:judge AND all:agent`
17. `all:"execution-free" AND all:verifier AND all:SWE`
18. `abs:"LLM judges" AND abs:"agent trajectories" AND abs:success AND abs:benchmark`
19. `abs:"success detection" AND abs:(LLM OR VLM) AND abs:agent`
20. `ti:"confusing NLG quality criteria"`
21. `abs:"halo effect" AND abs:(judge OR evaluator OR evaluators OR "LLM-as-a-judge")`
22. `abs:"criteria" AND abs:"LLM evaluators" AND abs:independen AND abs:aspect` (0)
23. `all:metamorphic AND all:"LLM-as-a-judge"` (0)
24. `abs:invariance AND abs:"LLM judge" AND abs:perturbation`
25. `abs:"counterfactual" AND abs:"reward model" AND abs:invarian AND abs:spurious` (0)
26. `abs:"moral luck" AND abs:(LLM OR LLMs OR "language models")` (0)
27. `abs:"outcome bias" AND abs:(LLM OR LLMs OR "language models" OR GPT)` (0)
28. `all:"outcome bias" AND all:model` (0)
29. `all:"moral luck"`
30. `all:"outcome bias"`
31. `abs:"outcome bias"`
32. `abs:outcome AND abs:bias AND abs:"LLM judges" AND abs:process` (0)
33. `abs:"debiasing prompts" AND abs:(LLM OR LLMs)`
34. `abs:"cognitive bias" AND abs:mitigation AND abs:prompting AND abs:LLMs`
35. `abs:"verbosity bias" AND abs:instruction AND abs:judge`
36. `ti:"Anchoring Bias in Large Language Models"`
37. `ti:"Cognitive Bias in Decision-Making with LLMs"`
38. `ti:"Length-Controlled AlpacaEval"`
39. `ti:"Judging LLM-as-a-Judge with MT-Bench"`
40. `abs:"credit assignment" AND abs:"LLM-as-a-judge" AND abs:step`
41. `abs:"credit assignment" AND abs:"LLM judge" AND abs:agent`
42. `abs:"generative credit assignment"`
43. `abs:"step-level" AND abs:"LLM judge" AND abs:agent AND abs:trajectory`
44. `abs:"hindsight" AND abs:"step" AND abs:"judge" AND abs:"agent"` (0)
45. `abs:"same prefix" AND abs:continuations AND abs:(reward OR judge OR verifier)`
46. `abs:"generative verifier" AND abs:"step" AND abs:"final answer" AND abs:bias` (0)
47. `abs:"answer correctness" AND abs:"step-level" AND abs:critic AND abs:bias` (0)
48. `abs:"turn-level" AND abs:"subsequent turns" AND abs:evaluat AND abs:LLM` (0)
49. `abs:"future turns" AND abs:evaluation AND abs:(LLM OR judge)`
50. `abs:"look-ahead bias" AND abs:(LLM OR LLMs OR "language models")`
51. `abs:judge AND abs:"agent" AND abs:thoughts AND abs:actions AND abs:ablation AND abs:trajectories` (0)
52. `abs:"reasoning traces" AND abs:"LLM judges" AND abs:"actions and observations"`
53. `abs:evaluator AND abs:"agent" AND abs:"final message" AND abs:success AND abs:claims` (0)
54. `abs:"final answer" AND abs:"intermediate steps" AND abs:judge AND abs:bias` (0)
55. `abs:"correct final answer" AND abs:"flawed reasoning" AND abs:(judge OR evaluator OR verifier)`
56. `abs:"answer-conditioned" OR abs:"outcome-conditioned" AND abs:step`
57. `abs:lookahead AND abs:"process reward"`
58. `abs:"earliest error" AND abs:"full solution" AND abs:(critic OR judge OR verifier)` (0)
59. `ti:StepWiser`
60. `abs:judge AND abs:infer AND abs:"task success" AND abs:trajectory AND abs:implicit` (0)
61. `abs:"process quality" AND abs:"outcome" AND abs:"LLM judge" AND abs:confound` (0)
62. `abs:"failure attribution" AND abs:"hindsight"` (0)
63. `ti:"One Token to Fool LLM-as-a-Judge"`
64. `abs:"reward hacking" AND abs:"LLM judge" AND abs:agent AND abs:claims`
65. `ti:"LLM Evaluators Recognize and Favor Their Own Generations"`
66. `abs:"future steps" AND abs:(judge OR judges OR evaluator)`
67. `abs:"future information" AND abs:"LLM" AND abs:(judge OR judgment OR evaluation) AND abs:bias`
68. `abs:suffix AND abs:"LLM judge"`
69. `ti:"The Judge Can Debias Itself"`
70. `ti:"Justice or Prejudice"`
71. `ti:"Robustly Improving LLM Fairness in Realistic Settings"`
72. `abs:"process supervision" AND abs:annotators AND abs:"final answer" AND abs:step`
73. `ti:"The Capacity for Moral Self-Correction in Large Language Models"`
74. `abs:hindsight AND abs:debias AND abs:(LLM OR LLMs OR "language model")` (0)

### Web searches (10)
1. "outcome bias" large language models judge decisions evaluated by outcome experiment arXiv
2. LLM-as-a-judge "hindsight bias" evaluating agent trajectory knowing outcome
3. LLM judge rates identical earlier steps differently depending on later steps of trajectory implicit outcome leakage process reward (extended)
4. process reward model step labels contaminated by final answer correctness "outcome" leakage generative verifier sees full solution bias
5. large language models exhibit hindsight bias experiment GPT-4 "hindsight bias" debiasing instruction ignore outcome knowledge study
6. LLM evaluator told to ignore information still influenced "instruction to ignore" judge bias persists anchoring verbosity position 2025 2026 study
7. "outcome leakage" OR "hindsight leakage" LLM judge process labels agent trajectories arXiv 2026
8. LLM judge agent trajectory redact agent reasoning keep tool outputs judge still infers success observations ablation
9. "ignore the outcome" OR "regardless of the outcome" instruction LLM judge evaluate process steps agent outcome bias reduced
10. arXiv 2026 LLM judge process score outcome-blind instruction versus firewall "told to ignore" verdict agent evaluation hindsight warning

### Full-text reads (grepped for the cited condition or number)
- arXiv HTML: 2609.13454 (App. C prompts, App. F warning), 2610.29609 (no instruction-to-ignore arm; "prompt-blind" means withholding), 2605.23970 (PBP), 2601.14691 (warning and CoT-removal arms), 2608.00583 (abstract only), 2611.29354 (§6.3 redaction), 2609.00038 (condition C), 2504.07164 (§4 component ablation), 2604.02341 (App. B prefix-causality), 2602.23440, 2604.01366 (bias families), 2302.00093 (§5.3), 2306.05685 (Table 2), 2404.04475 (no judge-instruction ablation found, so not cited for it), 2410.02736 (no prompt-mitigation result found, so not cited).
- ACL Anthology PDFs: 2026.findings-emnlp.2098 (= arXiv 2610.24320; limitations sentence) and 2026.emnlp-main.659 (AgentJudgeBench; not relevant).
- `raw.githubusercontent.com/lm-sys/FastChat/main/fastchat/llm_judge/data/judge_prompts.jsonl` (the `pair-v2` text).

### Abstract lookups and abs-page verification
- About 20 `id_list` abstract batches.
- 46 ids checked against their arxiv.org/abs pages (title and date), in three batches. They are the 44 cited above plus 2404.04475 and 2610.35826, which were checked but not cited:
  - Cited: 2611.29354, 2611.17167, 2610.29609, 2605.23970, 2609.13454, 2609.00038, 2402.12055, 2404.13076, 2504.07164, 2606.09863, 2508.01682, 2611.20755, 2604.02341, 2602.03719, 2602.23440, 2610.17633, 2509.26072, 2506.10922, 2601.14691, 2608.00583, 2505.23575, 2507.08794, 2608.25869, 2504.09946, 2610.24320, 2604.23178, 2412.06593, 2608.17153, 2306.05685, 2302.00093, 2610.33029, 2604.01366, 2403.00742, 2402.04105, 2412.00323, 2602.09362, 2302.07459, 2602.01528, 2403.00811, 2605.08715, 2505.00212, 2610.41025, 2501.07301, 2510.20603.
  - Not cited: 2404.04475 (Length-Controlled AlpacaEval: a regression fix, with no judge-instruction ablation found) and 2610.35826 (says selection bias persists despite instructions to ignore order, but only as background, not as its own experiment).
- Ids whose abstracts were read and judged less relevant (also checked against abs pages, a fourth batch of 28; 2410.02736 is listed under full-text reads): 2410.02736, 2609.06190, 2610.34591, 2603.10016, 2606.30587, 2609.22599 (MAWILE judge-sensitivity workbench), 2603.08091, 2610.18108, 2611.18067, 2605.17877, 2512.21919, 2610.13152, 2605.31308, 2611.37624, 2604.14267, 2605.19196, 2601.22136, 2611.31821, 2609.40124, 2603.05485, 2604.26106, 2608.14339, 2603.16642, 2511.14214, 2601.13770, 2612.13003, 2504.04141, 2606.22329.
