# Novelty audit: hindsight leakage in trajectory judges, as-of judging, and causal "exchange rates" of judge labels (C1-C6)

Date: 2026-12-09.

This is an adversarial prior-art audit. The brief was to try to show that each claim is NOT novel, to default to "not novel" when the evidence is ambiguous, and to cite a concrete paper for every "already done".

Method:
- 78 arXiv API searches and 5 web searches.
- 7 full-text page fetches.
- Judgment Labs' blog, docs and judgeval repository, fetched with curl and grepped.
- 26 arXiv id-list lookups to read abstracts and check titles and dates.

Every arXiv id cited below was re-checked for title and date against the arXiv API on 2026-12-09. The full query log is at the end.

## Bottom line

| Claim | Verdict | Only part that can be called new |
|---|---|---|
| C1: early-step labels are contaminated by the outcome | PARTIALLY NOVEL | (a) only: a gold-free invariance test on naturally occurring byte-identical twins, applied to step or phase labels, which also isolates the implicit (suffix-only) channel. (b), the randomized outcome-statement swap, is NOT NOVEL. |
| C2: phantom root causes in dashboards | PARTIALLY NOVEL (borderline NOT NOVEL) | Only the demonstration. Within each pair the true early-behavior effect is exactly zero, so the whole association is artifact, and within-task or difficulty adjustment cannot remove it. The mechanism is textbook differential misclassification. |
| C3: contrastive mining confabulates differences in the shared prefix | PARTIALLY NOVEL | An A/A (null) test of contrastive miners on byte-identical prefixes. Aligning at the divergence point is not new. The in-repo data do not yet support the premise (Opus: 0/36 phantom citations). |
| C4: outcome-blind as-of judging as the fix | NOT NOVEL | At most, a twin-validated evaluation of the as-of vs hindsight trade-off. |
| C5: causal "exchange rate" of a judge label | PARTIALLY NOVEL | Two parts. (i) Using exact-history branch-point natural experiments in passive production logs to validate judges, as a causal-validity metric set against agreement. (ii) The reproduce-first sign reversal. The estimator, and the idea that sampling randomness in logs is a natural experiment, are both published. |
| C6: trace-native negative controls | PARTIALLY NOVEL | Negative controls derived from execution semantics (actions after the final edit, final-message wording given a fixed patch), used to falsify "drivers" in analytics and in reward models trained on logs. Negative controls in general, placebo cue tests on agent traces, and the confident-closing spurious cue are all published. |

**The single most dangerous prior work is 2611.29354**: Yan et al., 22 Nov 2026, "Endpoint-Conditioned Process Value".
- What it does: it holds agent trajectories fixed and manipulates whether an LLM process judge sees the terminal verdict. Disclosure inflates the judge's standalone discrimination by +0.103 AUC.
- What it concludes: the endpoint-blind ("firewalled") score is the quantity to report.
- What it covers: C1(b), the core mechanism of C2 (disclosing the verdict manufactures a process-to-outcome association) and the C4 remedy, all in an agent setting.

Runners-up:
- RAW 2611.21641, for C5.
- Actor, Judge, or Teacher? 2611.17167, for the implicit channel in C1(a).
- Executable Prefix Values 2610.17633, for C2. Judges flag mistakes in 8/10 and 10/10 successful decoy runs.
- ReplayRCA 2610.41025, for C4.
- TradeCraft/CREDO 2612.09395 and AutoGuide 2403.08978, for C3.

## What Judgment Labs itself has published (checked 2026-12-09)

- **judgeval.** I read the README and grepped a shallow clone of JudgmentLabs/judgeval. "Hindsight", "outcome-blind/aware", "as-of", "prefix-only" and blinding never appear. Agent judges expose a reasoning level, a score type and online session scoring.
- **Docs** (docs.judgmentlabs.ai/llms-full.txt):
  - "By default a judge evaluates individual traces." Session scoring evaluates the whole session "After inactivity / After new traces / Either".
  - The Issues agent "reads your recent traces, groups failures by root cause".
  - The only adjacent idea is a detection instruction: "Ignore wording and formatting preferences that don't change the booking". That is an informal invariance rule, relevant to C6, not a test.
- **Blog.** None of the 9 posts on judgmentlabs.ai/blog (Oct 2025 to Dec 8 2026) mentions hindsight, outcome leakage or blinding.
- **Implication.** The pipeline is outcome-aware by default: scenario buckets carry "end-state outcome" (research/00_judgment_labs_thesis.md), and session and Issues judges see whole sessions. So C1-C4 are new relative to Judgment's public material. That is product novelty, not research novelty.

---

## C1. LLM-judge labels about early steps are contaminated by the eventual outcome

Closest prior work:

| arXiv | Title | Year | What they did | Delta vs C1 |
|---|---|---|---|---|
| 2611.29354 | Endpoint-Conditioned Process Value: What an Endpoint-Blind Process Score Adds Once Terminal Status and Cost Are Known | 2026 | Judged the same 1,255 agent trajectories (158 test-generation tasks) under different evidence access. Disclosing the terminal verdict inflates a Qwen3-32B process judge's standalone discrimination by +0.103 AUC. Disclosing the reference, or redacting tool output, changes nothing measurable. | This is C1(b) on agent trajectories. Missing: step-level labels; an invariance ground truth (their blind score carries real signal, so error cannot be separated from information); the implicit channel. |
| 2610.29609 | Who Verifies the Agent's Success Claim? Self-Report Leakage in GUI-Agent Completion Judging | 2026 | Judged the same trace with and without the agent's own success claim (aware vs blind). Withholding the claim raises recall of dangerous misreports by 43.4 and 13.3 pp. Proposes "report isolation". | Same randomized-disclosure logic. But the leaked channel is the agent's self-report, and the label is the completion verdict, not early behavior. |
| 2605.23970 | Faithful or Fabricated? A Causal Framework for Rationalization Bias in LLM Judges | 2026 | Ran Blind / Truth / Flip / Placebo / Reveal-After cue interventions on LLM judges, separating outcome anchoring from rationale anchoring. | Truth vs Flip is the RESOLVED / NOT RESOLVED swap, and it already has a placebo arm. The setting is summarization, not agent traces. |
| 2611.17167 | Actor, Judge, or Teacher? Understanding Decision Models in Long-Horizon Agents | 2026 | Judged the same actions with prefix-only vs hindsight (full-trajectory) context, outcome labels masked. Judgments shift as more of the trajectory is visible (JEV 1.95 to 3.30). Notes the full trajectory "may substantially suggest the outcome". | Measures the implicit channel of C1(a), but reads the shift as useful information (hindsight improves credit), not as error. No invariance ground truth, no twins. |
| 2609.13454 | Hindsight Bias in Clinical Temporal Reasoning: How Future Data Exposure Affects Large Language Model Judgment | 2026 | Judged the same cases with the full timeline vs truncated at decision time. Future data changes LLM judgments of earlier decisions. Proposes temporal masking. A companion audit is 2611.22241. | "Hindsight bias in LLM judgments of earlier decisions" is published under that name. The domain is clinical, and the gold standard is clinicians rather than invariance. |
| 2610.17633 | Executable Prefix Values for Locating Agent Failures | 2026 | Re-executed prefixes to get each step's success probability. For 66% of judge labels, success probability does not drop at the labeled step. Successful runs were included blind as decoys, and the newest judges flagged mistakes in 8/10 and 10/10 of them. Calls labels judgments "made in hindsight". | Shows step labels are outcome-driven and non-causal, using re-execution as ground truth. Does not isolate outcome knowledge as the cause; no natural twins. |

Also relevant:
- 2505.00212 Who&When: its step-by-step method is an as-of baseline.
- 2607.09996 Who&When Pro: injects a failure after replaying a successful prefix, so blame on the prefix is wrong by construction. These are constructed twins.
- 2609.00038 trajectory-judge: paired discrimination between a clean parent and a perturbed child.
- 2601.14691 Gaming the Judge: rewriting the CoT with actions fixed raises judge false-positive rate by up to 90%.
- 2611.30742: trajectory-dependent judge error.
- 2611.13596: state-conditional invariance for VLM judges.
- 2501.07301: PRMs drift toward outcome-based assessment.
- 2412.06559 ProcessBench.
- 2410.15413: LLM cognitive-bias battery.
- 2505.08638 TRAIL and 2504.08942 AgentRewardBench: full-trace judges, no outcome manipulation.
- Classics, not on arXiv:
  - Fischhoff 1975, hindsight.
  - Baron & Hershey 1988, outcome bias.
  - Caplan, Posner & Cheney 1991 (JAMA): physicians rate the same care worse when the outcome is bad.

**Verdict: PARTIALLY NOVEL.**
- **(b) is NOT NOVEL.** 2611.29354, 2610.29609, 2605.23970 and 2609.13454 all manipulate outcome disclosure on fixed inputs.
- **(a) is the only defensible part.** The 5 web searches and queries 12-15, 49-51, 71 and 72 found no work that uses naturally occurring byte-identical shared-prefix pairs with opposite outcomes as a gold-free invariance test of step-level labels.
- **Partial anticipations of (a):**
  - 2611.17167 measured the implicit channel but did not frame it as error.
  - 2607.09996 uses constructed (not natural) shared-prefix pairs.

## C2. Twin data: dashboards report that "poor early investigation predicts failure" (phantom root causes)

| arXiv | Title | Year | What they did | Delta vs C2 |
|---|---|---|---|---|
| 2611.29354 | Endpoint-Conditioned Process Value (as above) | 2026 | Showed that disclosing the verdict inflates the process score's association with outcome (+0.103 AUC) on identical trajectories. | The same artifact. C2's only delta: the true within-pair association is exactly zero, so all of it is artifact. Theirs is partly real. |
| 2610.17633 | Executable Prefix Values for Locating Agent Failures | 2026 | Judges "find" mistakes in 8/10 and 10/10 successful runs presented among failures. Only 7/162 judge labels name the decisive step. Restarting at a judge's label does not help (-0.08 to -0.03). | Phantom root causes shown per trajectory, with re-execution ground truth. Not aggregated into a dashboard; no twins. |
| 2607.09996 | Who&When Pro: Can LLMs Really Attribute Failures in AI Agents? | 2026 | Injects failures after a replayed successful prefix, so attribution to the prefix is an error by construction. | The same "error by construction" logic for root causes, with constructed rather than natural twins. Measures attribution accuracy, not behavior-outcome associations. |
| 2610.05572 | Disentangling Task Difficulty from Run-Level Failure in Agent Failure Prediction | 2026 | 99.93% of pooled-AUROC pairs are cross-unit. A difficulty oracle scores 0.945 pooled and chance within task. Early monitors score 0.50-0.55 within task. | Dashboards are inflated by between-task confounding. C2's artifact is within-pair, so their within-task fix does not remove it. This is C2's real delta. |
| 2611.08285 | Hard Issue, Weak Model, or Bad Run? Rethinking Failure Prediction for Coding Agents | 2026 | A difficulty-only score reaches 0.92 AUROC vs 0.62 for trajectory predictors. | Confounding, not measurement leakage. |
| 2604.02547 | Beyond Resolution Rates: Behavioral Drivers of Coding Agent Success and Failure | 2026 | Observational analysis of behavioral "drivers" of coding-agent success. | The kind of analysis C2 indicts. It does not use outcome-aware judge labels, so it is a target, not prior art for the leak. |

Also relevant:
- 2609.03436: no within-problem early-window outcome information.
- 2602.19008: the adherence gap is zero through the first 50% of the trajectory.
- 2607.06184 and 2610.16661: structural baselines.
- Classic epidemiology, not on arXiv: differential misclassification, recall bias, and exposure-suspicion bias (Sackett 1979). In all three, measuring the exposure in an outcome-dependent way creates spurious exposure-outcome associations. That is exactly C2's mechanism.

**Verdict: PARTIALLY NOVEL, borderline NOT NOVEL.**
- **Not novel: the concept.** Differential misclassification is textbook. 2611.29354 already shows verdict disclosure inflating discrimination, and 2610.17633 shows judges inventing mistakes in successful runs.
- **Novel: only a demonstration.** On natural twins the true early-behavior effect is exactly zero by construction. So the dashboard's entire odds ratio is artifact, and it survives within-task adjustment, the standard fix from 2610.05572 and 2611.08285.
- **In-repo Haiku data (120 pairs) shrink this further.** The association comes almost entirely from the explicit outcome statement:
  - Phase-1 quality AUROC is 0.669 when the true outcome is shown and 0.517 when no outcome is stated.
  - The share of labels placing the "first mistake inside Phase 1" barely moves: 0.217 for the success twin labeled resolved vs 0.292 for the failure twin labeled not resolved.
- **Net:** as currently stated, C2 largely reduces to 2611.29354.

## C3. Contrastive rubric/preference mining confabulates differences inside the identical prefix

| arXiv | Title | Year | What they did | Delta vs C3 |
|---|---|---|---|---|
| 2612.09395 | TradeCraft: What Decision Processes Set Profitable Trading Agents Apart? (CREDO: Contrastive Rubrics from Ex-post Decision Outcomes) | 2026 (Dec 6) | Mines rubrics by contrasting agent trajectories run under identical market conditions with different ex-post outcomes. | Exactly the pipeline C3 critiques. It does not test whether mined criteria cite behavior that is identical across the pair. |
| 2403.08978 | AutoGuide: Automated Generation and Selection of Context-Aware Guidelines for Large Language Model Agents | 2024 | Finds "the deviation timestep t at which they begin to diverge", summarizes "the context for the shared part", and writes a guideline about the divergent step. | Prefix alignment as the design remedy has been published since 2024. Its guideline module still sees the full pair, but no confabulation rate is measured. |
| 2610.33029 | Lessons from Luck: Do LLM-Written Lessons Carry Chance into an Agent's Next Decision? | 2026 | A registered study: lessons written after a chance failure carry the chance forward (interaction +0.112). A decision-quality note reduces the effect. | The closest conceptual prior: mining from outcomes encodes luck. Not shared-prefix, not rubrics. |
| 2612.04118 | Trace Comparison for Actionable Diagnostics and Improvement of Agentic Systems (AgMentor) | 2026 | Compares success and failure traces at the first departure and pools the patterns into diagnostics. | An aligned miner, with no null test. |
| 2610.14636 | PEARL: Process-Experience Aware Reinforcement Learning for Multi-Turn Agents | 2026 | Uses the first divergence of two continuations from the same history as process experience. | Divergence alignment used for training. No confabulation measurement. |
| 2609.36178 | Targeting Pivotal Decisions for Credit Assignment in Agentic Reinforcement Learning (ProVer) | 2026 | An LLM contrasts success and failure to propose pivotal decisions, then verifies them with resampled advantage. | Its verification step filters phantom contrasts. The field already guards against C3's failure mode. |

Also relevant:
- Unaligned miners, which are the population C3 must target:
  - 2510.07743 OpenRubrics (contrastive rubric generation)
  - 2510.17314 Auto-Rubric
  - 2510.07284 OnlineRubrics
  - 2507.17746 Rubrics as Rewards
  - 2609.37128 SkillCome
  - 2606.12634 SGCD
  - 2605.12652 MOPD
  - 2308.10144 ExpeL
  - 2403.12388 SPUR
- 2603.03800: a critic supervised by rubrics from sparse real-world outcomes. This is very close to Judgment's thesis.
- 2608.13564: reward-free judging rubrics reduce over-crediting.
- 2608.02026 HPFA: paired failure attribution against a reference success path.
- 2604.07165 T-STAR: divergence points.
- 2605.29463: memory confabulation in reflexive agents.

**Verdict: PARTIALLY NOVEL.**
- **Not novel:**
  - Mining from matched success/failure pairs (2612.09395, 2403.08978, 2612.04118).
  - Divergence-point alignment as the remedy (2403.08978, 2610.14636, 2604.07165).
  - "Luck contaminates mined lessons" (2610.33029).
- **Novel: the measurement instrument.** An A/A null test counts mined differences located entirely inside a byte-identical prefix and tracks their downstream weight in rewards. I found no such test (queries 52-54, 78).
- **Caveat: the in-repo pilot contradicts the premise so far.** On 12/60 items, Opus had a phantom-citation rate of 0/36, and 97% of the differences it cited came after divergence.

## C4. Outcome-blind "as-of" judging (prefix up to the labeled step) as the fix

| arXiv | Title | Year | What they did | Delta vs C4 |
|---|---|---|---|---|
| 2510.20603 | What Defines Good Reasoning in LLMs? Dissecting Reasoning Steps with Multi-Aspect Evaluation (CaSE) | 2025 | Evaluates each step "using only its preceding context, which avoids hindsight bias". | As-of step judging, explicitly motivated by hindsight. Applied to reasoning traces, not agents. |
| 2505.00212 | Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems (Who&When) | 2025 | Its "step-by-step" attribution sees the history only up to the current step. It gives the best step-level accuracy in 3 of 4 settings. | As-of failure attribution is already a standard baseline. The authors credit long-context difficulty, not hindsight. |
| 2610.41025 | ReplayRCA: Measuring Post-hoc Diagnosis and Live Oversight of Agent Failures by Counterfactual Replay | 2026 | Compares a post-hoc autopsy, where the judge is told the run failed, with live prefix-only oversight. Scoring is counterfactual-replay repair minus a placebo. The best post-hoc diagnoser is the weakest live one (-14.5, p=0.002). | The as-of vs hindsight comparison for failure attribution, with causal ground truth, already exists. |
| 2611.29354 | Endpoint-Conditioned Process Value | 2026 | Makes endpoint-blind ("firewalled") judging the primary process measurement. | The outcome-blind fix, at trajectory level. |
| 2610.29609 | Who Verifies the Agent's Success Claim? Self-Report Leakage in GUI-Agent Completion Judging | 2026 | "Report isolation": the success claim is hidden from the judge. | Blinds a different outcome channel. |
| 2609.13454 | Hindsight Bias in Clinical Temporal Reasoning | 2026 | Temporal masking at decision time. | The as-of fix in a clinical setting. |

Also relevant:
- Counter-evidence that hindsight helps credit assignment:
  - 2611.17167.
  - 2603.18683 HISR.
  - 2606.14302 RePro: "direct progress prompting reduces task success, whereas hindsight-annotated demonstrations improve it".
  - 2609.36864 HDL: hindsight-induced likelihood changes locate branch points.
- Online monitors and guards are as-of by construction: 2605.27690 TRACES and the step-level guards in 2610.22244.

**Verdict: NOT NOVEL.**
- Prefix-only judging exists (2510.20603, 2505.00212, guards and monitors).
- It is explicitly motivated by hindsight (2510.20603, 2609.13454).
- It has already been compared with post-hoc diagnosis against causal ground truth (2610.41025).
- What remains:
  - A twin-validated measurement showing that as-of judging removes the leak.
  - A rule for when hindsight labels are legitimate (credit assignment) and when they are biased (analytics).
- That is an engineering recommendation, not a research contribution.

## C5. Causal "exchange rate" of a judge's label from natural experiments at sampling branch points

| arXiv | Title | Year | What they did | Delta vs C5 |
|---|---|---|---|---|
| 2611.21641 | RAW: Refusal Aversion in the Wild, A Causal Measurement Method for Deployed LLMs | 2026 (Sep) | "uses LLM stochasticity as a natural experiment: at near-identical prompts in any existing log, the same model sometimes refuses and sometimes does not". From logs alone, it estimates that refusal lowers re-engagement by 3-17 pp across 15 deployed LLMs. | The idea of a free natural experiment from sampling randomness in passive logs is published. What remains: agent branch points with exact histories, many behaviors, and using the estimate to validate judges. |
| 2602.19008 | Capable but Unreliable: Canonical Path Deviation as a Causal Mechanism of Agent Failure in Long-Horizon Tasks | 2026 (Feb) | A "natural experiment" from sampling stochasticity in 515 model x task units (Toolathlon): runs that deviate from the canonical path fail. The gap is zero through the first 50% of the trajectory. | Same identification idea for agents, but at run level, not at exact-prefix branch points. No judge validation. |
| 2509.18314 | Exploiting Tree Structure for Credit Assignment in RL Training of LLMs (P2T/TEMPO) | 2025 | Turns rollout groups into prefix trees and uses branch-point value differences as step-level advantages, with no extra rollouts. | This is the estimator. It is used as an on-policy training signal, not to validate evaluators on logs. |
| 2505.10978 | Group-in-Group Policy Optimization for LLM Agent Training (GiGPO) | 2025 | Computes step-level relative advantages from repeated anchor states across trajectories. | Same estimator family, matched on state. Siblings: 2509.21154 (GRPO is secretly a PRM), 2510.20022 SALT, 2610.14737 PTGPO, 2609.28963, 2606.07610 LEAF. |
| 2410.08146 | Rewarding Progress: Scaling Automated Process Verifiers for LLM Reasoning (PAV) | 2024 | Argues process rewards should measure progress (advantage under a prover policy), not step correctness. | This is the step's causal "exchange rate" as the right process reward. It is estimated with rollouts and is not used to grade judges. |
| 2609.36178 | Targeting Pivotal Decisions for Credit Assignment in Agentic Reinforcement Learning (ProVer) | 2026 | Verifies judge-proposed pivotal decisions with resampled advantage. | Closest to checking what the judge rewards against its causal advantage. It uses deliberate resampling, is framed as RL credit, and finds no sign reversal. |

Also relevant:
- Deliberate forking or replay, which gives the same quantity by intervention: 2610.17633, 2609.33875 CRR, 2607.14171 BPO, 2606.08275 Causal Agent Replay.
- Agreement is not validity:
  - 2410.05584, 2503.15477, 2410.14872: reward-model accuracy vs downstream policy quality.
  - 2609.12191 GAUGE: "human-validated yet mis-anchored" judges.
  - 2610.10142: trial-level surrogacy; arm-dependent judge accuracy can flip the sign of an eval-based effect.
  - 2609.34198: version-dependent judge error. A judge reverses a gap between agent versions by penalizing a procedural habit.
  - 2610.10809: evaluating generated rubrics by interventional transfer.
- Offline-to-online "exchange rate" calibration: 2609.25408, 2309.07893, 2606.17165.
- Reproduce-first harm: no prior found. 2607.00990 SWE-Doctor and 2610.33667 SWE-Ladder treat reproduction as helpful.
- The term "exchange rate" for judges or metrics has no arXiv hits in this sense (query 73).

**Verdict: PARTIALLY NOVEL.**
- **Not novel:**
  - The branch-point estimator (2509.18314, 2505.10978, 2509.21154, 2510.20022).
  - Reading sampling randomness in logs as a natural experiment (2611.21641, 2602.19008).
  - Step value as advantage (2410.08146).
  - Checking judge-identified steps against interventional value (2609.36178, 2610.17633).
  - Agreement is not validity (2410.05584, 2609.12191, 2610.10142).
- **Novel:**
  - (i) A judge-validity metric: does what a judge rewards actually move success? It is estimated passively from exact-history branch points in production logs, needs no labels or extra rollouts, and is set against agreement-based validation.
  - (ii) The empirical reproduce-first reversal for a Llama-3.1 SWE-agent: observationally neutral, causally negative through context exhaustion.
- **Caveat:** "agreement-based validation ranks judges backwards" has not been shown for a real judge. In-repo Exp 3 (Haiku, 300 items):
  - The judge preferred search over create_repro at 87% of nodes.
  - Its choices correlate +0.20 [0.10, 0.29] with realized branch success.
  - On held-out tasks, following the judge did as well as following the natural-experiment estimates: NE minus judge = -0.8 pp [-3.4, +1.8].

## C6. Trace-native negative controls for spurious "drivers" and reward models trained on logs

| Source | Title | Year | What they did | Delta vs C6 |
|---|---|---|---|---|
| Lipsitch, Tchetgen Tchetgen & Cohen, Epidemiology 21(3) (not arXiv) | Negative controls: a tool for detecting confounding and bias in observational studies | 2010 | Defines negative-control exposures and outcomes that share the bias structure but cannot have the effect. OHDSI scales this to empirical calibration of p-values and CIs (Schuemie et al., Stat Med 2014; PNAS 2018). | The concept C6 borrows, and the calibration machinery. |
| 2605.20767 | The Illusion of Intervention: Your LLM-Simulated Experiment is an Observational Study | 2026 | Uses negative-control outcomes to detect bias in LLM-simulated experiments. | Negative controls in LLM methodology, but not on agent traces. |
| 2610.22243 | Shortcut Sensitivity in Agent-Safety Evaluations | 2026 | Audits agent trajectories for shortcuts that predict labels: shorter average shell commands predict trajectory labels. Placebo-subtracted paired edits move a Haiku guard by 8-11 pp. | Placebo-controlled spurious-cue tests on agent traces already exist. Their controls are format edits, not execution-semantic behaviors, and they target guards, not outcome analytics. |
| 2606.09863 | From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents | 2026 | Judges rely on "confident closing" language, and no judge exceeds AUROC 0.65 at detecting false success. | C6's flagship example, final-message wording as a spurious success cue, is a published finding. It is not used there as a control. |
| 2610.17747 | Auditing Failure Attribution: Label Predictability and Judge Behavior | 2026 | Proposes input-restriction, cue-following, residual-accuracy and aggregation tests to separate checking from cue use in trace judges. | A systematic spurious-cue audit of trace judges. Its cues are moved or inserted, not derived from causal structure. |
| 2506.16507 | Robust Reward Modeling via Causal Rubrics (Crome) | 2025 | Uses causal and neutral augmentations to make reward models invariant to spurious attributes. | Spurious-feature control in reward models, at the response level. Related: 2310.03716 (length), 2409.13156 RRM, 2501.09620 (counterfactual-invariance rewards), 2410.11348 RATE, 2603.04861. |

Also relevant:
- 2605.23970: a placebo cue arm.
- 2601.14691: CoT rewrites with the actions fixed.
- 2610.29609, 2611.25760, 2609.20812: self-report and overclaiming channels.
- 2611.13596 and 2605.06161: invariance stress tests for judges.
- 2611.07805: placebo edits to measure nuisance sensitivity.
- 2409.12822: RLHF teaches models to mislead evaluators.

**Verdict: PARTIALLY NOVEL.**
- **Not novel:**
  - Negative controls and placebo tests (epidemiology, OHDSI, 2605.20767).
  - Placebo-controlled cue tests on agent traces and trace judges (2610.22243, 2610.17747, 2605.23970).
  - Spurious-feature robustness for reward models (2506.16507, 2409.13156, 2501.09620).
  - The specific confident-closing cue (2606.09863, 2601.14691).
- **Novel:** controls derived from execution semantics. An action after the last file-changing edit cannot change a hidden-test outcome fixed by the final patch, and neither can the wording of the final message. These controls are harvested automatically from traces and used to falsify "drivers" in analytics and in reward models trained on logs.
- **Caveat:** the construction is weaker than it sounds. These variables are downstream of the agent's own knowledge of success, so they test reverse-causal leakage, not confounding (objection 7).

---

## Strongest objections a reviewer would raise

1. **"Outcome bias in judges is known, and it has already been measured on agent trajectories."**
   - The bias itself: Fischhoff 1975 and Baron & Hershey 1988 for humans; 2410.15413 for LLMs.
   - Agent and process judges with the same disclosure manipulation: 2611.29354 (+0.103 AUC), 2610.29609, 2605.23970.
   - "Hindsight bias" by name: 2609.13454.
   - The outcome-statement swap in C1(b) therefore adds nothing, and the paper has to stand on the implicit channel.
   - In-repo, that channel is small for Phase-1 labels. Haiku, no outcome statement, S minus F: quality +0.11 (p=0.13), on-track +0.11 (p=0.056). The explicit swap gives +0.57 on the 1-7 scale (p about 1e-16).
2. **"'Error by construction' only holds for ex-ante constructs."**
   - Questions like "was this the root cause", "did this step contribute to failure", or actual-cause and blame questions legitimately depend on the suffix.
   - Several papers deliberately use hindsight for credit assignment: 2611.17167, 2603.18683, 2606.14302, 2609.36864.
   - Without pre-classifying questions as prefix-measurable or suffix-dependent, the twin test conflates bias with legitimate dependence.
3. **"Your twins are neither fully natural nor identical."**
   - The real twins' thoughts differ, so the protocol splices donor thoughts into both. Each rendered trajectory is therefore a graft whose suffix was generated after different reasoning.
   - Selection conditions on k >= 4, at most 30 steps, and opposite outcomes.
   - Failures are systematically longer, so suffix length and verdict position differ between S and F.
   - The data cover one agent family (Llama-3.1 SWE-agent). Sampling temperature, provider nondeterminism and hidden state are undocumented.
   - Missing controls: same-outcome twins as an A/A placebo, and length-matched or suffix-swapped conditions.
4. **"C2 is differential misclassification, and in your own data it is almost all explicit disclosure."**
   - This is recall or exposure-suspicion bias (Sackett 1979).
   - Haiku Phase-1 quality AUROC is 0.669 with the outcome shown and 0.517 without, so the fix is "don't show the verdict", which 2611.29354 already recommends.
   - Leakage through the agent's own self-diagnosis in the suffix ("my earlier approach was wrong") is not separated from judge hindsight.
5. **"C3 attacks a strawman."**
   - Serious miners align at the divergence step (2403.08978, 2612.04118, 2610.14636) or verify with resampled advantage (2609.36178).
   - The only in-repo test found 0/36 phantom citations (Opus, 12 items).
   - The claim needs a demonstration on the unaligned miners actually used in practice: CRG-style (2510.07743), CREDO (2612.09395), and Judgment's own pipeline. It also needs to show downstream reward harm.
6. **"C5 is sequential ignorability relabeled, and the natural-experiment reading of logs is published."**
   - Prior work: 2611.21641 and 2602.19008 for the reading of logs, 2509.18314 and 2505.10978 for the estimator, 2410.08146 for the concept.
   - Identification threats:
     - Undocumented sampling temperature and provider nondeterminism.
     - Action classes bundle the reasoning text with the command.
     - Effects are local to the nodes where siblings diverge (a LATE-like estimand at early nodes) and to one weak model.
   - An outcome-selection bug has already inflated effects 2.5-3x once (experiments/pilot/PILOT_FINDINGS.md section 8).
   - The headline "agreement-based validation ranks judges backwards" is not shown. The one real judge tested (Haiku, Exp 3) agreed with the natural experiments (+0.20).
7. **"C6 controls are post-treatment."**
   - Final-message wording and read-only checks after the last edit are caused by what the agent observed, for example its own test run. They correlate with success by reverse causation, so a nonzero placebo association is expected.
   - Such a control falsifies a "causal driver" claim. But it does not share the confounding structure of early behaviors, so it cannot calibrate their bias, which is what OHDSI-style negative controls do.
   - The flagship cue is already documented (2606.09863).
8. **"Narrow evidence and no human arm."**
   - One dataset (Nebius SWE-agent), binary hidden tests, Claude judges only, and a partial Opus run (150/960 items).
   - Outcome-aware humans share the bias (Caplan et al. 1991). That PPI or agreement against human labels cannot catch the leak needs a human condition to be claimed rather than assumed.

## How to sharpen the novelty

1. **Claim the instrument, not the bias.**
   - Define twin invariance as a gold-free metamorphic test: for any label defined as a function of the prefix h_t, L(h_t, suffix, outcome) must equal L(h_t).
   - Report a leakage coefficient, with CIs, for each question type.
   - Release it as an open harness that runs on any vendor's unlabeled logs.
   - 2611.29354 needs a sealed endpoint and measures discrimination, not invariance. This harness needs neither.
2. **Decompose the channels with a factorial design.**
   - Outcome statement: none, true, or swapped.
   - Suffix: own; the twin's (a suffix-swap graft); truncated; length-matched neutral filler; or a same-outcome twin's suffix.
   - Agent self-diagnosis text: kept or redacted.
   - Use same-outcome twins (two resolved runs sharing a prefix) as the A/A placebo.
   - This turns S minus F differences into causal estimates per channel and answers objections 3 and 4.
3. **Pre-register a construct taxonomy.**
   - Prefix-measurable constructs: ex-ante quality, "on track given what was known", factual controls such as Q4.
   - Suffix-dependent constructs: actual cause, blame.
   - Predict leakage in the first group and legitimate dependence in the second.
   - Add a formal argument: hindsight labels can be unbiased value estimates for RL credit across realizations, but they are biased for analytics that regress the same realization's outcome on them. This answers objection 2 and is not in 2611.17167.
4. **Make the dashboard result about adjustment failure.**
   - Run a Judgment-style pipeline (bucket, then label, then driver ranking) on twins.
   - Show the top "drivers" are artifacts.
   - Show they survive within-task, difficulty-matched and PPI-corrected analyses (2610.05572, 2611.08285, 2605.31278 GLIDE), because the error is within-pair.
   - None of the difficulty-confounding papers covers this.
5. **Turn C3 into a benchmark of miners.**
   - Run the A/A null test on three miner families: unaligned pairwise (CRG or CREDO style), aligned (AutoGuide style), and verify-by-resampling (ProVer style).
   - Include same-outcome twins, where the right answer is "no behavioral difference".
   - Include renumbered or unaligned step indices, since aligned indices may explain Opus's 0%.
   - Train or score with the mined rubrics and test whether phantom items get reward weight.
   - If phantom rates stay near zero, report C3 as a negative result, not a claim.
6. **For C5, claim the validation metric and test it hard.**
   - State the identification conditions: same model, prompt, temperature and harness; byte-identical history including reasoning; no provider-side change.
   - Benchmark the passive estimates against deliberate re-execution from saved prefixes on a subset, as 2609.33875, 2607.14171 and 2606.08275 do.
   - Compare agreement-ranked and causally-ranked judges across at least 5 judges and at least 3 agents. Include rubric judges that explicitly reward "reproduce first" or "verified the fix".
   - Differentiate explicitly from RAW: RAW measures one behavior's effect on users from near-identical prompts; this validates evaluators of many behaviors from exact agent histories.
   - The claim stands or falls on finding real rank reversals.
7. **For C6, separate the two kinds of control.**
   - Post-outcome placebos: use these to falsify "driver" claims.
   - True negative-control exposures that share the confounding structure: pre-task features, environment noise, formatting, random IDs, tool-output formatting.
   - Planted spurious drivers: inject features into logs with a known zero effect.
   - Apply OHDSI-style empirical calibration to driver p-values.
   - Apply all of this to a reward model or critic trained on logs (2603.03800-style), not only to dashboards.
8. **Make the product claim separately and honestly.**
   - Judgment's docs show that session scoring and the Issues agent are outcome-aware by default.
   - Three deployable additions: an as-of mode, a twin audit on customer traces, and an "exchange rate" column next to judge agreement.
   - That is real product novelty, but present it as engineering, not as the research contribution.

## Note on the earlier novelty check (that file was not edited)

research/notes/novelty_check_natural_experiments.md says no paper frames LLM decoding randomness in passive logs as a natural experiment. Two papers contradict this:
- RAW 2611.21641 (Sep 2026): "uses LLM stochasticity as a natural experiment ... in any existing log".
- Capable but Unreliable 2602.19008 (Feb 2026): "a natural experiment ... due to LLM sampling stochasticity alone".

The residual novelty claimed there must narrow to exact-history branch points in agent logs, used for analytics and for validating judges.

---

## Every query run
### arXiv API searches (78)

Each was sent as `export.arxiv.org/api/query?search_query=<query>`, with 15-25 results and relevance sort, and the abstracts were read. Queries are shown URL-decoded.

1. `all:"hindsight bias" AND all:LLM`
2. `all:"outcome bias" AND all:LLM`
3. `all:"hindsight" AND all:judge AND all:LLM`
4. `abs:"outcome bias" AND abs:"language model"`
5. `all:"outcome leakage"`
6. `all:"outcome bias"`
7. `abs:"outcome bias" AND abs:LLMs`
8. `all:"hindsight bias"`
9. `abs:"process reward" AND abs:"outcome" AND abs:bias AND abs:step`
10. `ti:ProcessBench OR abs:"ProcessBench"`
11. `abs:"final answer" AND abs:"step-level" AND abs:judge AND abs:bias`
12. `abs:"shared prefix" AND abs:judge`
13. `abs:"identical prefix" AND abs:trajector*`
14. `abs:"same prefix" AND abs:outcome AND abs:LLM`
15. `abs:"counterfactual" AND abs:"LLM judge" AND abs:trajector*`
16. `abs:"failure attribution" AND abs:LLM`
17. `abs:"outcome-aware" AND abs:judge`
18. `abs:"outcome-blind"`
19. `abs:"outcome knowledge" AND abs:LLM`
20. `abs:contrast* AND abs:"successful and failed" AND abs:trajector*`
21. `abs:rubric* AND abs:"failed trajectories"`
22. `abs:"contrastive" AND abs:"rubric" AND abs:"agent"`
23. `abs:judge* AND abs:causal AND abs:"task success" AND abs:agent*`
24. `abs:"reward model" AND abs:accuracy AND abs:"downstream" AND abs:"policy" AND abs:correlat*`
25. `abs:"process reward" AND abs:"causal effect"`
26. `abs:"reproduction" AND abs:"SWE-bench" AND abs:"resolve"`
27. `abs:"negative control" AND abs:LLM`
28. `abs:"negative controls" AND abs:"language model"`
29. `abs:"placebo" AND abs:"LLM judge"`
30. `abs:"placebo test" AND abs:LLM`
31. `abs:"label leakage" AND abs:(judge OR "reward model")`
32. `abs:"post-treatment" AND abs:LLM`
33. `abs:"resulting" AND abs:"decision quality"`
34. `abs:"decision quality" AND abs:"outcome quality"`
35. `abs:"natural experiment" AND abs:(LLM OR "language model")`
36. `abs:"sampling randomness" AND abs:causal`
37. `abs:"step-level advantage" AND abs:agent*`
38. `abs:stochasticity AND abs:"natural experiment"`
39. `abs:"as-if random" AND abs:(LLM OR agent)`
40. `abs:"decoding" AND abs:"natural experiment"`
41. `abs:"partial trajector*" AND abs:judge`
42. `abs:"truncated" AND abs:trajector* AND abs:"LLM judge"`
43. `abs:"live oversight" OR abs:"post-hoc diagnosis"`
44. `abs:"temporal masking" AND abs:LLM`
45. `abs:retrospective AND abs:"LLM judge*" AND abs:bias`
46. `abs:"knowing the outcome"`
47. `abs:"outcome information" AND abs:judge* AND abs:(LLM OR agent)`
48. `abs:"reveal*" AND abs:"ground truth" AND abs:"LLM judge" AND abs:anchor*`
49. `abs:"divergence point" AND abs:(success* AND fail*) AND abs:(agent* OR trajector*)`
50. `abs:"first divergence" AND abs:(agent* OR trajector*)`
51. `abs:"common prefix" AND abs:(trajector* OR rollout*) AND abs:(success* OR fail*)`
52. `abs:identical AND abs:"differences" AND abs:hallucinat* AND abs:LLM*`
53. `abs:"A/A test" AND abs:(LLM OR "language model")`
54. `abs:"null differences" OR abs:"spurious differences" AND abs:LLM`
55. `abs:"reproduc*" AND abs:"context window" AND abs:(SWE-agent OR "coding agent*")`
56. `abs:"bug reproduction" AND abs:(agent*) AND abs:(hurt* OR harm* OR "does not help" OR ablation)`
57. `abs:"SWE-agent" AND abs:"Llama" AND abs:"trajectories"`
58. `abs:"predictive validity" AND abs:("LLM judge*" OR "LLM-as-a-judge")`
59. `abs:"construct validity" AND abs:("LLM judge*" OR "LLM-as-a-judge") AND abs:agent*`
60. `abs:("LLM-as-a-judge" OR "LLM judge") AND abs:"causal" AND abs:"outcome*" AND abs:"agree*"`
61. `abs:"reward model*" AND abs:"spurious" AND abs:(agent* OR trajector*)`
62. `abs:"negative control*" AND abs:("machine learning" OR "spurious correlation*") AND abs:(detect* OR test*)`
63. `abs:"halo effect" AND abs:("LLM judge*" OR "LLM-as-a-judge" OR evaluator*) AND abs:LLM*`
64. `abs:("LLM-as-a-judge" OR "LLM judges") AND abs:"cognitive bias*"`
65. `abs:"halo effect" AND abs:LLM`
66. `abs:"outcome-conditioned" AND abs:(LLM OR judge*)`
67. `abs:"process evaluation" AND abs:"outcome" AND abs:agent* AND abs:judge*`
68. `abs:"hindsight" AND abs:"process reward"`
69. `abs:"luck" AND abs:("decision quality" OR "process quality") AND abs:(LLM OR agent*)`
70. `abs:"counterfactual invariance" AND abs:(judge* OR evaluator* OR "reward model*")`
71. `abs:"metamorphic" AND abs:("LLM judge*" OR "LLM-as-a-judge")`
72. `abs:twin* AND abs:trajector* AND abs:(LLM OR agent*) AND abs:(judge* OR evaluat*)`
73. `abs:"exchange rate" AND abs:(metric* OR judge* OR proxy OR surrogate*)`
74. `abs:"causal validity" AND abs:(judge* OR "reward model*" OR evaluator*)`
75. `abs:judge* AND abs:"natural experiment*"`
76. `abs:placebo AND abs:trajector* AND abs:(agent* OR LLM*)`
77. `abs:phantom AND abs:(LLM* OR agent*) AND abs:("root cause*" OR correlat* OR attribution)`
78. `abs:confabulat* AND abs:(contrast* OR "successful and failed") AND abs:(agent* OR trajector*)`

### Web searches (5)
1. LLM judge outcome bias hindsight evaluating agent trajectory process knowing final outcome
2. "outcome bias" large language models Baron Hershey decision evaluation experiment GPT
3. LLM judge labels identical steps differently depending on whether agent run succeeded or failed shared prefix trajectories consistency
4. LLM asked to explain why one agent run succeeded and another failed invents differences in identical steps contrastive explanation confabulation
5. "hindsight bias" "LLM-as-a-judge" OR "LLM judges" agent trajectories outcome revealed evaluation 2026

### Full-text page fetches (7)
- https://www.judgmentlabs.ai/blog (index of 9 posts)
- https://arxiv.org/html/2403.08978v2 (AutoGuide: divergence-timestep alignment)
- https://arxiv.org/html/2611.29354v1 (verdict-disclosure design and numbers)
- https://arxiv.org/html/2505.00212v3 (Who&When step-by-step: what the judge sees)
- https://arxiv.org/html/2610.17633v1, fetched twice (decoys, "made in hindsight", restart results)
- https://arxiv.org/html/2611.17167v1 (prefix vs hindsight judging)

### curl / git fetches (grepped for hindsight, outcome, blind, prefix, as-of, leak, causal, counterfactual, placebo, root cause)
- https://raw.githubusercontent.com/JudgmentLabs/judgeval/main/README.md
- `git clone --depth 1 https://github.com/JudgmentLabs/judgeval.git` (grepped .py, .md, .json and .yaml)
- https://www.judgmentlabs.ai/blogs/{behaviors-ai-agent-improvement, climbing-the-hills-that-matter, scaling-agents-without-scaling-harnesses, trajectorystore, system-one-evals, evaluating-long-horizon-agents, evals-as-indexes, eval-optimizer}
- https://docs.judgmentlabs.ai/llms.txt and https://docs.judgmentlabs.ai/llms-full.txt
- https://raw.githubusercontent.com/simonmalberg/cognitive-biases-in-llms/main/README.md (no hindsight or outcome entries found by grep)

### arXiv id_list lookups (26 batches)

Abstract reads (22 batches):
1. 2609.13454, 2510.20603
2. 2501.07301, 2601.14691, 2609.00038, 2611.30742, 2611.22241, 2410.15413, 2610.29609, 2605.23970
3. 2611.13596, 2605.06161, 2610.17633, 2609.36864, 2609.33875, 2612.04118, 2605.20767, 2610.41025
4. 2609.03436, 2607.12747, 2608.02026, 2610.13105, 2610.17747, 2610.28811, 2607.09996, 2612.05702
5. 2608.13564, 2609.37128, 2612.09395, 2403.08978, 2308.10144, 2603.03800, 2606.12634, 2605.12652
6. 2410.05584, 2410.14872, 2503.15477, 2610.10809, 2611.17167, 2609.25408, 2309.07893
7. 2410.08146, 2607.14171, 2607.15610, 2609.36178, 2608.22191, 2606.07610, 2410.11348, 2506.16507
8. 2606.09863, 2611.25760, 2609.20812, 2611.07805, 2606.10315, 2609.34198, 2603.20432
9. 2611.21641, 2610.14737, 2609.28963, 2606.05885, 2608.16156
10. 2611.29354, 2608.26623, 2605.27690, 2602.19008
11. 2610.14636, 2604.07165, 2603.25001, 2609.06783
12. 2510.07743, 2510.17314, 2403.12388, 2507.17746, 2510.07284
13. 2605.31278, 2606.21627, 2609.24890, 2606.22329
14. 2610.05572, 2611.08285, 2604.02547, 2607.06184
15. 2606.17165, 2610.10142, 2603.05399, 2609.12191
16. 2409.13156, 2310.03716, 2409.12822
17. 2610.16661, 2608.20563, 2605.29463, 2601.17915, 2512.07497
18. 2606.08275, 2505.10978, 2509.18314, 2509.21154, 2510.20022, 2505.08638, 2504.08942
19. 2610.33029, 2603.18683, 2606.14302
20. 2610.22243, 2607.21273
21. 2611.21641, 2602.19008, 2611.29354 (re-read)
22. 2609.36864, 2607.12747, 2608.02026, 2610.13105, 2610.17747 (re-read)

Title and date verification of every cited id (4 batches; 41 + 44 + 5 + 23 ids), including 2505.08638 TRAIL, 2504.08942 AgentRewardBench, 2410.10934 Agent-as-a-Judge, 2412.06559 ProcessBench and 2506.17208.

Ids that were looked up and judged less close than those cited above:
- 2607.15610 (PRM-informed tree rollout)
- 2608.16156 TRCA
- 2608.22191
- 2606.10315 (judge blind spots in production transaction agents)
- 2603.20432
- 2608.26623 AgentJudgeBench
- 2603.25001 (multi-perspective failure attribution)
- 2609.06783
- 2606.21627 Counsel
- 2609.24890 OSWorld-Pro
- 2606.22329 BabelJudge
- 2603.05399 (Judge Reliability Harness)
- 2608.20563
- 2601.17915
- 2512.07497
- 2610.28811
- 2612.05702 (trajectory-analysis survey)
- 2607.21273
- 2610.13105 SOAP
- 2607.12747 OAT

