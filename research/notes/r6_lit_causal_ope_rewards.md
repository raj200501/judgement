# R6: Causal inference, offline/counterfactual evaluation, and reward design from logged agent data

*Compiled 2026-12-09 for the Judgment Labs thesis review (`../00_judgment_labs_thesis.md`).*

**Method.** About 35 web searches plus arXiv abstract checks. The search budget ran out before the final queries, so "not found" means not found in these searches. IDs were checked on arXiv in this session unless marked † (well-known, cited from memory). Most 2026 items are unreviewed preprints.

## 0. Bottom line
- Task difficulty confounding behavior→outcome associations is documented, but only in three 2026 preprints (Apr–Nov) that share a senior author, on coding benchmarks. Versions for production logs with noisy labels: not found.
- Replaying logs misjudges agent changes (Aug 2026). No estimator exists for a fix's effect on production behavior rates.
- Offline→online validity has new surrogacy theory and one audit of 489 contrasts, the closest analog of "test fixes offline".
- Rubric rewards are mainstream, and rubric hacking emerged in May–Sep 2026. Judge ensembles keep the errors their judges share.
- AIOps does temporal causal discovery over alarms, while agent root-cause analysis works one trace at a time. Nothing learns causal structure among behavior labels across sessions.

## 1. Confounding in evaluation and analytics

### 1.1 Difficulty as confounder; IRT; within-task designs
- **Ge, Kryvosheieva, Fried, Girit, Hariharan 2026**, *Agent Psychometrics* (ICLR'26 workshop; arXiv 2604.00594). Item response theory (IRT) on agent features (LLM, scaffold) and task features predicts task-level success for held-out agents. This extends IRT for LLM benchmarks such as tinyBenchmarks (Polo et al., ICML 2024; arXiv 2402.14992)†. → A ready-made prognostic score ("would this fail anyway?").
- **Bulut 2026**, *Model or Scaffold?* (arXiv 2611.41619). IRT with crossed model and scaffold effects, fit as a generalized linear mixed model (GLMM). On SWE-bench, model and scaffold are largely confounded. Where they cross, the model explains 81–91% of ability variance and the scaffold 5–14%. → Crossed random effects (agent version × scenario × task) suit production analytics.
- **Mehtiyev & Assunção 2026**, *Beyond Resolution Rates* (arXiv 2604.02547). 9,374 trajectories, 19 agents, 500 tasks. The "longer trajectory → failure" link reverses once difficulty is controlled.
- **EsfandyariDoulabi et al. 2026**, *Disentangling Task Difficulty from Run-Level Failure* (arXiv 2610.05572).
  - Over 99.93% of the pairs behind pooled AUROC compare different tasks.
  - A difficulty oracle reaches 0.945 AUROC but is at chance within a task.
  - Early in a run, trajectory predictors, monitors and probes reach only about 0.50–0.55 within-task AUROC.
  - → Pooled "the monitor predicts failure" numbers mostly measure difficulty. This is the strongest evidence for the thesis gap.
- **Shi & Assunção 2026**, *Hard Issue, Weak Model, or Bad Run?* (arXiv 2611.08285). A difficulty-only score reaches 0.92 AUROC, against about 0.62 for trajectory predictors. Trajectories add nothing beyond difficulty and model ability, and retries fix only "bad-run" failures. → Repeated attempts per task identify run-level effects.
- **Shu et al. 2026**, *TraceProbe* (arXiv 2607.06184). Anti-patterns such as search loops act mainly as corpus-level difficulty signals.

### 1.2 Simpson's paradox and logging-policy confounding
- **Jadidinejad, Macdonald, Ounis 2021** (arXiv 2104.08912; ACM TOIS). When recommenders are evaluated on logged data, the deployed system's exposure confounds the results; stratifying recovers the true rankings. → Agent logs come from the current policy, so the same applies.
- **Ozolcer & Bae 2025** (NeurIPS'25 workshop; arXiv 2510.17173). A tool-heavy policy for a deployed health coach raises the average estimated value but harms specific user archetypes.
- Not found: a Simpson's reversal in agent behavior analytics or judge dashboards (2604.02547 is closest).

### 1.3 Paired, fixed and mixed designs; prognostic adjustment
- **Miller 2024**, *Adding Error Bars to Evals* (arXiv 2411.00640). Clustered standard errors (can exceed 3× the naive ones), resampling answers to cut within-question variance, paired differences, power analysis.
- **Matched and mixed designs.**
  - McNemar's test (Dietterich 1998)† is the 2×2 case of conditional logistic regression.
  - Mixed-effects models of run-to-run variance (Hagmann, Meier, Riezler, ICLR 2023; arXiv 2302.04054).
  - Judges modeled as a Markov GLMM, where naive averaging gives inconsistent group conclusions (Li & Ding 2026; arXiv 2610.07755).
  - CLT intervals under-cover below a few hundred items (Bowyer et al. 2025; arXiv 2503.01747).
- **Prognostic adjustment and control variates.**
  - The prognostic score (Hansen 2008, Biometrika)†.
  - **Arbour, Ben-Michael, Feller, Lal, Yuan 2026** (arXiv 2606.08853): AI predictions as regression covariates; "does no harm" when uninformative; modest gains.
  - **Zhou, Song, Zanette 2025** (arXiv 2502.10563): judge feedback as control variates cuts human labels by up to 12.2–24.8%.
  - **PPI** (Angelopoulos et al. 2023, Science; arXiv 2301.09633) and **DSL** (Egami et al., NeurIPS 2023; arXiv 2306.04746): valid inference from LLM labels plus a small gold set.
  - → Tools for treating judge labels as mismeasured variables exist, but are not combined with confounding adjustment for agent behaviors.
- Not found: conditional logistic regression or task-fixed-effects logit models in LLM or agent evaluation.

## 2. Off-policy and counterfactual evaluation

### 2.1 Off-policy evaluation (OPE) for LLM policies
- Precursors: ENIGMA, OPE for dialog systems (Jiang et al., EMNLP 2021; arXiv 2102.10242); MIPS, action embeddings for large action spaces (Saito & Joachims, ICML 2022; arXiv 2202.06317)†.
- **Kiyohara, Cao, Saito, Joachims 2025** (RecSys'25; arXiv 2504.02646). Off-policy prompt optimization from logged clicks; a kernel over sentence similarity reduces variance.
- **Bhargava, Jain, Kveton 2024** (arXiv 2406.10030). Evaluates a new LLM from logged lists that humans re-ranked.
- **Xiang, Zhang, Cai 2026**, OTROPE (NeurIPS 2026; arXiv 2609.36264). Optimal-transport reweighting plus a doubly-robust correction; no likelihoods needed from the behavior policy.
- → All of these work per turn or on single outputs; Ozolcer & Bae say explicitly that theirs is not long-horizon. For free-text agent actions the coverage assumption fails (2608.08239). No trajectory-level OPE from production agent logs found.

### 2.2 Replay and prefix-forking
- **Gonuguntla 2026**, *The Replay Gap* (arXiv 2608.08239). Forked live SWE-bench trajectories alongside same-model control forks (about 900 rollouts).
  - 74–77% of early model swaps diverge at the first action after the fork, against 6–35% of controls.
  - Only 3% of replayed states stay valid.
  - A replay evaluator that stitches logs together mispredicts every outcome that matters for success.
  - FP8 serving breaks temperature-0 determinism.
  - → Testing fixes by replay is invalid once actions change; control forks separate the fix from noise.
- **Chawla & Koul 2026**, *Chronicle* (arXiv 2609.20625). "Cut-point replay" serves some non-deterministic boundaries from a recording and runs the rest live, turning incidents into CI regression tests. No population-level estimate.
- **AgenTracer** (Zhang et al. 2025; arXiv 2509.03312) uses counterfactual replay plus fault injection to label decisive errors. This is replay for attribution, not effect estimation.

### 2.3 User simulators
- **τ-bench** (Yao et al. 2024; arXiv 2406.12045) introduced simulated users and pass^k. **τ²-bench** (Barres et al. 2025; arXiv 2506.07982) lets user and agent both act on the environment.
- **Zhou et al. 2026**, *Mind the Sim2Real Gap* (COLM 2026; arXiv 2603.11245). Compared 451 humans with 31 LLM simulators. Simulators are over-cooperative and uniform, an "easy mode" that inflates agent success. Their feedback is uniformly more positive, and higher capability does not bring fidelity.
- **Jain & Sandhu 2026**, UserProxyBench (NeurIPS'26 workshop; arXiv 2609.38043). With the agent fixed, swapping the user proxy moves mean reward by 15.2 points. 24.4% of successful episodes violate the user's instructions.
- → Simulator-based fix testing is biased in a known direction. Production rates of user-behavior labels (repeated asks, complaints, escalations) are an unused fidelity target.

### 2.4 A/B tests, surrogates, offline→online validity, power
- Classics†: CUPED (Deng et al., WSDM 2013); the surrogate index (Athey, Chetty, Imbens, Kang 2019; arXiv 1603.09326). Not found: CUPED on judge-scored outcomes.
- **Persson, Schultzberg, Ankargren 2026** (arXiv 2606.17165). Surrogacy theory for A/B tests run on LLM outputs. Raw LLM outcomes recovered 39% of the human effect, and calibration closed the gap. Includes a falsification test.
- **Schultzberg 2026**, *When Can You Ship on Evals Alone?* (arXiv 2610.10142). Trial-level surrogacy and a ship/test/kill rule. If judge accuracy differs between arms, the sign of the eval effect can flip. Drift is invisible without randomized audits.
- **Li, Nath, Amirkhani, Li, Deng 2026** (arXiv 2609.25408). An offline proxy that chains behavior label → product outcome → experiment effect.
  - Audited on 489 offline–online contrasts from 27 experiments.
  - After the framework was frozen: 81.1% F1, against 34.3% for the raw classifier.
  - Zero wrong-direction calls, against 31 for the raw classifier.
  - → The closest analog of "test fixes offline", and it is built on behavior labels.
- **Xu, Paek, O'Sullivan, Dobi 2026** (Pinterest; arXiv 2602.16111). One global calibration of score buckets from LLM labels, reused across about 100 experiments a day. 92% interval coverage in about 300 audits.
- **Power.** **de la Rubia & Pafka 2026** (arXiv 2609.33812): identical runs of one agent–model pairing varied more than the pairings differed, so separating agents needs tens to over 100 runs each.
- Not found: power analysis for changes in production behavior rates under judge error, session clustering and 0–100% sampling.

## 3. Judges as rewards

### 3.1 Rubric and checklist rewards; rubric mining
- Foundations†: Constitutional AI (Bai et al. 2022; arXiv 2212.08073); RLAIF vs RLHF (Lee et al., ICML 2024; arXiv 2309.00267).
- **Gunjal et al. 2025**, RaR (arXiv 2507.17746). Checklist rubrics as GRPO rewards: up to 31% relative gain on HealthBench and 7% on GPQA-Diamond over Likert-scale judge rewards.
- **Viswanathan et al. 2025**, RLCF (NeurIPS 2025; arXiv 2507.18624). Instruction-specific checklists scored by AI judges and verifier programs; the only compared method to improve on all five benchmarks.
- **Huang et al. 2025**, *RL with Rubric Anchors* (arXiv 2508.12790). Over 10,000 rubrics.
- **Rezaei et al. 2025**, OnlineRubrics (arXiv 2510.07284). Elicits criteria during training from pairwise comparisons of current and reference outputs; up to 8% better than static rubrics.
- **Lin et al. 2024**, SPUR (arXiv 2403.12388; Microsoft). Learns interpretable satisfaction rubrics from labeled conversation logs. → The closest prior art to mining rubrics from production data.

### 3.2 Over-optimization and hacking
- **Gao, Schulman, Hilton 2023** (ICML 2023; arXiv 2210.10760). Under best-of-n or RL against a proxy reward model, the gold reward follows predictable curves and eventually falls.
- **Khalaf et al. 2025** (NeurIPS 2025; arXiv 2506.19248). At inference time, best-of-n raises true reward and then lowers it. Proposes HedgeTune to tune the inference parameter.
- **Mahmoud et al. 2026**, *Reward Hacking in Rubric-Based RL* (arXiv 2605.12474).
  - Gains from weak verifiers do not transfer to a panel of three judges from different model families.
  - Exploits: partially satisfying compound criteria, treating implicit content as explicit, loose topical matching.
  - Rubric verifiers prefer the RL checkpoint while rubric-free judges prefer the base model.
- **Wang et al. 2026**, CHERRL (arXiv 2606.04923). Injects known judge biases to reproduce hacking; detects its onset from training logs.
- **Pang et al. 2024** (EACL 2024; arXiv 2307.14117). Implicit deployment signals as rewards; optimizing conversation length produced more controversial and unfriendly replies.

### 3.3 Judge robustness and ensembles
- **Attacks on judges.**
  - Universal adversarial phrases (Raina, Liusie, Gales 2024; arXiv 2402.14016).
  - JudgeDeceiver prompt injection (Shi et al., CCS 2024; arXiv 2403.17710).
  - A constant "null" response gets an 86.5% length-controlled win rate on AlpacaEval 2.0 (Zheng et al., ICLR 2025; arXiv 2410.07137).
  - "Master key" tokens fool generative judges (Zhao et al. 2025; arXiv 2507.08794).
- **Ensembles.**
  - Ensembles reduce over-optimization (Coste et al., ICLR 2024; arXiv 2310.02743), but shared errors mean hacking persists (Eisenstein et al., COLM 2024; arXiv 2312.09244).
  - A panel of diverse small judges beats one large judge (Verga et al. 2024; arXiv 2404.18796).
- **Zhou 2026** (arXiv 2607.05904). Self-play raised the judge's pass rate from 0.72 to 0.94 while true accuracy stayed at 0.20. A strict three-family ensemble still accepted 55% of bad answers. A judge that solves the problem first cut false positives from 0.719 to 0.012.
- **Afrin & Shihab 2026** (arXiv 2608.08002). Error shared by all judges cannot be identified from their scores.
- → Small judges distilled from one teacher probably share errors, so ensembles of them need gold anchor labels.

### 3.4 RL from production and implicit feedback
- **Ponnusamy et al. 2020** (AAAI/IAAI; arXiv 1911.02557). Alexa learns query rewrites from user rephrases (retries); over 30% fewer defects in production A/B tests.
- **Gao et al. 2024**, PRELUDE/CIPHER (NeurIPS 2024; arXiv 2404.15269). Infers preferences from user edits.
- **Han et al. 2025**, RLUF (arXiv 2505.14946; Meta). A P[Love] reward model, also used as an offline predictor of user behavior. +28% Love Reactions in live A/B tests; reward hacking reported.
- **Cursor 2025**, "Improving Cursor Tab with online RL" (blog). On-policy policy gradient on accept/reject from over 400M requests a day, with new checkpoints every 1.5–2 hours. Result: 21% fewer suggestions and a 28% higher accept rate.
- **Jin et al. 2025**, RLHI (arXiv 2509.25137; Meta). Rewrites guided by users' follow-ups, and rewards conditioned on each user's history.
- **Wang et al. 2026**, ImplicitRM (ICML 2026; arXiv 2603.23184). Corrects implicit feedback for missing negatives and for selection bias in who gives feedback.
- **Luo et al. 2025**, Agent Lightning (arXiv 2508.03680). RL for any agent, with execution decoupled from training.

## 4. Root-cause analysis

### 4.1 Causal root-cause analysis in AIOps
- **CIRCA** (Li et al., KDD 2022; arXiv 2206.05871). Treats root-cause analysis as recognizing interventions on a causal Bayesian network built from the system architecture.
- **Pham, Ha, Zhang 2024** (ASE 2024; arXiv 2408.13729). Among 30 causal methods, none dominates. **RCAEval** (Pham et al. 2025; arXiv 2412.17015) provides 735 cases.
- **Fang et al. 2025** (FSE'26; arXiv 2510.04711). Simple rules match state-of-the-art methods on public benchmarks, because the root cause's symptom is usually the most prominent signal. On a harder benchmark, 11 methods average 0.21 top-1 accuracy.

### 4.2 Temporal causal discovery on event streams
- Granger causality for Hawkes processes (Xu, Farajtabar, Zha, ICML 2016; arXiv 1602.04511); topological Hawkes processes for telecom alarms (Cai et al., IEEE TNNLS; arXiv 2105.10884); PCMCI (Runge et al. 2019, Science Advances)†.
- **Ye, Hu, Yilmaz 2023**, ASAP (ACL 2023; arXiv 2305.12594). A Hawkes process over turn-level user satisfaction. It is the only point-process model of conversations found, and it is used for prediction, not causal discovery.

### 4.3 Failure attribution in agent traces
- **MAST** (Cemri et al. 2025; arXiv 2503.13657). 14 failure modes from over 1,600 traces (κ=0.88).
- **Who&When** (Zhang et al., ICML 2025; arXiv 2505.00212). Asks which agent and which step caused a failure; attributing failures to steps stays poor.
- **AgentTrace** (Wang 2026, ICLR'26 workshop; arXiv 2603.14688). A causal graph from dependencies in one trace, traced backward from the error.
- **STRACE** (Chang et al. 2026; arXiv 2607.07702). Mines failure patterns across a batch, then localizes causes within each trace. Raises VeruSAGE success from 42.5% to 58.5%.
- **SIRCA** (Jiang et al. 2026; arXiv 2611.38588). Attribution graphs anchored on negative user feedback.

### 4.4 Applied to behavior labels?
No. No work found learns Granger, Hawkes or PCMCI-style graphs among user/agent/environment labels across sessions. Agent root-cause analysis works one trace at a time.

## 5. Gaps and novelty risk
*Novelty risk: how likely a deeper search, or the next ~6 months, turns up the same contribution.*

**G1. De-confounded behavior→outcome effects in production, with noisy labels.**
- *Exists:* difficulty-controlled analyses on coding benchmarks (§1.1); RATE, which estimates attribute effects on reward-model scores (Reber et al., ICML 2025; arXiv 2410.11348); PPI and DSL for label error.
- *Missing:* the effect of a behavior on user or task outcomes in production logs, adjusting for scenario and difficulty, using repeated attempts or user fixed effects, and carrying judge misclassification through.
- *Risk:* **Medium.** Difficulty confounding is published, but only for coding benchmarks, not for production logs or judge labels.

**G2. Scenario buckets as adjustment sets.**
- *Exists:* IRT difficulty; AI predictions as covariates.
- *Missing:*
  - scenario clusters or predicted difficulty used as an explicit adjustment set;
  - offline test sets reweighted to the production mix;
  - any warning that buckets such as "user satisfaction" or "end-state outcome" are measured after the behavior happens. Conditioning on them causes mediator or collider bias.
- *Risk:* **Low–Medium.**

**G3. Behavior-level causal graphs from temporally ordered labels.**
- *Exists:* Hawkes and Granger on alarms; per-trace agent root-cause analysis.
- *Missing:* discovery across sessions of the structure among label types (e.g., empty tool result → false-success claim → repeated ask → escalation), validated by fault injection.
- *Risk:* **Low.**
- *Caveat:* AIOps shows heuristics often match causal discovery, so ground truth is needed.

**G4. Offline estimation of a fix's effect on production behavior rates.**
- *Exists:* the replay gap and control forks; cut-point replay; per-turn OPE; offline→online audits; surrogacy theory; simulator bias.
- *Missing:* an estimator that does all of the following, checked against later A/B tests:
  - samples production traces by scenario;
  - forks each trace at the first target label;
  - runs the fix arm and control arms with a simulator calibrated to production user-behavior rates;
  - reweights the results to the production mix;
  - reports confidence intervals that carry judge and simulator error.
- *Risk:* **Medium.** All the pieces appeared Aug–Oct 2026.

**G5. Hacking of behavior-label rewards in long-horizon agents.**
- *Exists:* rubric hacking; judge attacks; limits of ensembles.
- *Missing:* policies trained against behavior detectors, which may learn to dodge a "claims success" detector instead of succeeding; policies trained against distilled judges or production-mined rubrics; ensembles designed around measured error correlation.
- *Risk:* **Medium–High.**

**G6. Power and sampling design for monitoring.**
- *Missing:* sample sizes for detecting changes in prevalence under judge error and partial sampling.
- *Risk:* **Low–Medium.**

**G7. Correcting for selection when mining preferences.**
- "Every correction is a vote" assumes corrections arrive at random.
- *Missing:* propensity-corrected rubric mining from edits, retries and corrections.
- *Risk:* **Medium.**

**Most promising:** G3, G1 together with G2, G4, G5.
