# R6: Causal inference, offline/counterfactual evaluation, and reward design from logged agent data

*Compiled 2026-12-09 for the Judgment Labs thesis review (`../00_judgment_labs_thesis.md`).*

**How this was compiled.** About 35 web searches (mostly "extended" mode), then direct checks of arXiv abstract pages. The web-search budget ran out before the last targeted queries, including one for "conditional logistic regression in LLM eval". So every "not found" below means not found in these searches; it is not proof that the work doesn't exist. arXiv IDs were checked on arXiv in this session unless marked †; those are well-known references cited from memory. Many 2026 items are preprints that have not been peer reviewed.

## 0. Bottom line

- **Difficulty confounding is now documented.** Three Oct–Nov 2026 preprints show that task difficulty confounds behavior→outcome associations in agent traces. All three come from one software-engineering group and cover coding benchmarks only. Nobody has estimated de-confounded behavior effects in production logs with noisy judge labels.
- **Log replay does not work for agents.** Replaying logged agent runs gives the wrong answer once a change alters the agent's actions (Aug 2026). The field is moving to forking runs at a prefix and comparing against control forks. Nobody has turned this into an estimator of how a fix changes production behavior rates.
- **Offline→online validity now has theory and one industrial check.** There is new theory (trial-level surrogacy; surrogacy for LLM-based A/B tests) and one industrial validation over 489 offline–online contrasts. This is the closest published analog of "test fixes offline".
- **Rubric rewards are mainstream, and so is rubric hacking.** Rubric-as-reward methods are standard (RaR, RLCF, Rubric Anchors, OnlineRubrics). Rubric hacking appeared as a research topic in May–Sep 2026. Ensembles of judges do not remove errors the judges share: one study shows this in theory, another found a strict three-judge ensemble still accepted 55% of bad answers.
- **Behavior-level causal discovery is missing.** AIOps has mature temporal causal discovery (Hawkes, Granger, PCMCI) over alarms and metrics. Root-cause analysis for agents works one trace at a time. **No work found** learns causal structure among user/agent/environment behavior labels across many sessions.

## 1. Confounding in evaluation and analytics

### 1.1 Task difficulty as a confounder: IRT and within-task designs
- **Polo et al. 2024**, *tinyBenchmarks* (ICML 2024; arXiv 2402.14992)†. Uses item response theory (IRT) to estimate model ability from about 100 items. → Item difficulty is a nuisance parameter that can be learned; the same machinery gives per-scenario difficulty to adjust for.
- **Ge, Kryvosheieva, Fried, Girit, Hariharan 2026**, *Agent Psychometrics* (ICLR'26 Agents-in-the-Wild workshop; arXiv 2604.00594). IRT built on agent features (LLM, scaffold) and task features (repo state, tests) predicts task-level success for held-out agents and benchmarks. → A ready-made **prognostic score** ("would this task fail anyway?") for adjustment.
- **Bulut 2026**, *Model or Scaffold?* (arXiv 2611.41619). An explanatory IRT model with crossed model and scaffold effects, fit as a generalized linear mixed model (GLMM).
  - On SWE-bench, model and scaffold are largely confounded because most models appear in only one scaffold.
  - Where models and scaffolds cross, the model explains 81–91% of ability variance and the scaffold 5–14%.
  - → Crossed random effects (agent version × scenario × task) is the right model class for production analytics.
- **Mehtiyev & Assunção 2026**, *Beyond Resolution Rates* (arXiv 2604.02547). Studies 9,374 trajectories from 19 agents on 500 tasks. The reported link "longer trajectories → failure" reverses once task difficulty is controlled. Gathering context before editing, and validating, are associated with success. → Direct evidence that naive behavior–outcome analytics mislead.
- **EsfandyariDoulabi et al. 2026**, *Disentangling Task Difficulty from Run-Level Failure* (arXiv 2610.05572).
  - Over 99.93% of the positive–negative pairs behind pooled AUROC compare different tasks.
  - A difficulty oracle that never sees the run reaches AUROC 0.945 but is at chance within a task.
  - Trajectory predictors, released monitors and hidden-state probes reach only about 0.50–0.55 within-task AUROC early in a run.
  - → Pooled "the monitor predicts failure" numbers mostly measure difficulty detection. This is the strongest evidence for the thesis gap.
- **Shi & Assunção 2026**, *Hard Issue, Weak Model, or Bad Run?* (arXiv 2611.08285).
  - A difficulty-only score reaches 0.92 AUROC; trajectory-based predictors reach about 0.62.
  - Once difficulty and model ability are accounted for, the trajectory adds no measurable signal.
  - Repeated runs show that retries fix only "bad-run" failures, not issues beyond the model's ability.
  - → Repeated attempts per task are what identify run-level (behavioral) effects.
- **Shu et al. 2026**, *TraceProbe* (arXiv 2607.06184). Rule-based anti-patterns such as search loops act mainly as corpus-level difficulty signals. The paper uses within-task baselines from repeated runs.

### 1.2 Simpson's paradox and confounding by the logging policy
- **Jadidinejad, Macdonald, Ounis 2021**, *The Simpson's Paradox in the Offline Evaluation of Recommendation Systems* (arXiv 2104.08912; ACM TOIS). In evaluation on logged data, which items the deployed system exposed acts as a confounder; stratified evaluation recovers the true rankings. → Production agent logs are generated by the current policy (its routing and tool choices), so the same confounding applies.
- **Ozolcer & Bae 2025**, *Offline Policy Evaluation of Multi-Turn LLM Health Coaching with Real Users* (NeurIPS'25 workshop; arXiv 2510.17173). A tool-heavy policy raises the average estimated value while harming specific user archetypes. → An aggregate "the fix raised the score" can hide harm to a subgroup.
- **Not found:** a documented Simpson's reversal in agent behavior analytics or in judge-monitoring dashboards. The reversal in 2604.02547 is the closest.

### 1.3 Paired, fixed-effects and mixed designs; prognostic adjustment
- **Miller 2024**, *Adding Error Bars to Evals* (arXiv 2411.00640).
  - Recommends CLT standard errors and clustered standard errors; clustered SEs can be over 3× the naive ones.
  - Reduces within-question variance by resampling answers.
  - Recommends paired-difference tests and gives a power analysis.
  - → Baseline statistics for any monitoring dashboard; sessions and users are the clusters.
- **Dietterich 1998** (Neural Computation)†. McNemar's matched-pair test, which is the 2×2 special case of conditional logistic regression.
- **Hagmann, Meier, Riezler 2023** (ICLR 2023; arXiv 2302.04054). Linear mixed-effects models of run-to-run variance and how it interacts with data properties.
- **Li & Ding 2026** (arXiv 2610.07755). Models judge ratings as a Markov GLMM. Naive averaging can reach inconsistent group-level conclusions because the model is nonlinear; Williams-square designs improve efficiency.
- **Madaan et al. 2024** (arXiv 2406.10229) and **Bowyer, Aitchison, Ivanova 2025** (arXiv 2503.01747). Seed variance in benchmark scores; CLT intervals under-cover with fewer than a few hundred items.
- **Prognostic and control-variate adjustment.**
  - **Hansen 2008** (Biometrika)†: the prognostic score.
  - **Arbour, Ben-Michael, Feller, Lal, Yuan 2026** (arXiv 2606.08853): add AI predictions as covariates in ordinary regression adjustment. This "does no harm" when the predictions are uninformative; the gains are modest.
  - **Zhou, Song, Zanette 2025** (arXiv 2502.10563): control variates built on LLM-judge feedback cut the human labels needed by up to 12.2% (24.8% with a fine-tuned judge), with unbiased win rates.
  - **PPI** (Angelopoulos et al. 2023, *Science*; arXiv 2301.09633) and **DSL** (Egami et al., NeurIPS 2023; arXiv 2306.04746): valid inference from cheap LLM labels plus a small gold set.
  - → The tools for treating judge labels as mismeasured treatments or outcomes exist, but nobody has combined them with confounding adjustment for agent behaviors.
- **Not found:** conditional logistic regression or task-fixed-effects logit models used explicitly in LLM or agent evaluation. Only informal within-task comparisons turned up.

## 2. Off-policy and counterfactual evaluation

### 2.1 Off-policy evaluation (OPE) for LLM policies
- **Jiang et al. 2021**, ENIGMA (EMNLP 2021; arXiv 2102.10242). Model-free OPE of dialog systems from logged data.
- **Saito & Joachims 2022**, MIPS (ICML 2022; arXiv 2202.06317)†. OPE with action embeddings for very large action spaces.
- **Kiyohara, Cao, Saito, Joachims 2025**, *Prompt Optimization with Logged Bandit Data* (RecSys'25; arXiv 2504.02646). A kernel off-policy gradient that uses similarity among generated sentences to reduce variance.
- **Bhargava, Jain, Kveton 2024** (arXiv 2406.10030). Estimates how a new LLM would do from logged lists that humans re-ranked.
- **Xiang, Zhang, Cai 2026**, OTROPE (NeurIPS 2026; arXiv 2609.36264). Optimal-transport reweighting in semantic space plus a doubly-robust proxy correction. It needs no likelihoods from the behavior policy.
- Ozolcer & Bae 2025 (above) use per-turn contextual-bandit AIPW over separate decision heads for tool use and response style. They say explicitly that this does not estimate long-horizon value.
- → All of these work per turn or on single outputs. For free-text agent actions, the logging policy gives vanishing probability to most target actions, so the coverage assumption fails (noted in 2608.08239). We found no OPE estimator for multi-step agent trajectories from production logs.

### 2.2 Replay and prefix-forking for agents
- **Gonuguntla 2026**, *The Replay Gap* (arXiv 2608.08239). Forks live SWE-bench trajectories and runs same-model control forks alongside (about 900 rollouts).
  - 74–77% of early model swaps diverge at the first action after the fork; controls diverge in 6–35%.
  - Only 3% of replayed states remain valid.
  - A replay evaluator that stitches logs together mispredicts every outcome that matters for success.
  - Temperature-0 determinism depends on serving: FP8-served controls diverge on over 90% of forks.
  - → Testing fixes offline by replaying logs is invalid once a fix changes actions. Control forks are needed to separate the fix's effect from sampling noise.
- **Chawla & Koul 2026**, *Chronicle* (arXiv 2609.20625). Records a run at its non-deterministic boundaries. "Cut-point replay" serves some boundaries from the recording and runs the rest live, turning an incident into a CI regression test (evaluated on 6 incidents). → A useful engineering building block, but it estimates nothing at the population level.
- **Zhang et al. 2025**, AgenTracer (arXiv 2509.03312), uses counterfactual replay plus programmed fault injection to label decisive errors. **Epperson et al. 2025**, AGDebugger (CHI'25; arXiv 2503.02068), lets developers reset and edit agent messages. → Counterfactual replay is used for attribution and debugging, not for estimating what a fix does.

### 2.3 User simulators for offline testing
- **Yao et al. 2024**, τ-bench (arXiv 2406.12045), introduces simulated users and pass^k. **Barres et al. 2025**, τ²-bench (arXiv 2506.07982), adds a dual-control setting where user and agent both act on the environment.
- **Zhou et al. 2026**, *Mind the Sim2Real Gap* (COLM 2026; arXiv 2603.11245). Compares 451 human participants with 31 LLM simulators on τ-bench. Simulators are over-cooperative and uniform, which creates an "easy mode" that inflates agent success. Their feedback is uniformly more positive than humans'. Higher model capability does not bring higher fidelity.
- **Jain & Sandhu 2026**, UserProxyBench (NeurIPS'26 workshop; arXiv 2609.38043). With the agent held fixed, swapping the simulated user moves mean reward by 15.2 points. 24.4% of successful episodes contain a violation of the user's instructions.
- → Testing fixes with simulators is biased in a known direction. Production user-behavior labels (repeated asks, complaints, escalations) are an obvious fidelity target that nobody uses.

### 2.4 A/B testing, surrogates, offline→online validity, power
- **Classics†:** CUPED (Deng, Xu, Kohavi, Walker, WSDM 2013); the surrogate index (Athey, Chetty, Imbens, Kang 2019; arXiv 1603.09326). **Not found:** CUPED applied to outcomes scored by an LLM judge.
- **Persson, Schultzberg, Ankargren 2026** (arXiv 2606.17165). Applies surrogate-endpoint theory to A/B tests run on LLM outputs. On the Upworthy archive, raw LLM outcomes recover 39% of the human treatment effect, and calibration closes the gap. The paper gives a falsification test. LLM randomness weakens surrogacy; averaging several draws per unit helps.
- **Schultzberg 2026**, *When Can You Ship on Evals Alone?* (arXiv 2610.10142). Develops trial-level surrogacy and a closed-form ship/test/kill rule. If judge accuracy differs between arms, the sign of the eval effect can flip. Drift in the ship and kill regions is invisible without randomized audit experiments.
- **Li, Nath, Amirkhani, Li, Deng 2026** (arXiv 2609.25408). Builds an offline proxy from three linked layers: behavior label → product outcome, classifier → behavior, aggregate score → experiment effect.
  - It was audited on 489 offline–online contrasts from 27 experiments.
  - On the 113 contrasts run after the framework was frozen, it reaches 81.1% F1, against 34.3% for the raw classifier score.
  - It made no wrong-direction calls; the raw score made 31.
  - → The closest published analog of "test fixes offline", and it is built on behavior labels.
- **Xu, Paek, O'Sullivan, Dobi 2026** (Pinterest; arXiv 2602.16111). Keeps one global calibration of score buckets from a recurring LLM-labeled sample and reuses it across about 100 experiments a day. Its 95% intervals covered the LLM reference estimate in 92% of about 300 audits.
- **Power.**
  - **de la Rubia & Pafka 2026** (arXiv 2609.33812): over 584 runs, identical runs of one agent–model pairing varied more than the pairings differed from each other. Telling agents apart needs tens to over 100 runs each.
  - Miller 2024 (above) gives a power analysis, and τ-bench's pass^k measures reliability across repeated trials.
- **Not found:** power or sample-size analysis for detecting changes in behavior-label rates in production, given judge error, clustering by session, and partial sampling (Judgment's 0–100% monitoring rate).

## 3. Judges as rewards

### 3.1 Rubric and checklist rewards; mining rubrics
- **Foundations†:** Constitutional AI (Bai et al. 2022; arXiv 2212.08073); RLAIF vs RLHF (Lee et al., ICML 2024; arXiv 2309.00267).
- **Gunjal et al. 2025**, RaR (arXiv 2507.17746). Checklist rubrics as GRPO rewards give up to 31% relative gain on HealthBench and 7% on GPQA-Diamond over Likert-scale judge rewards.
- **Viswanathan et al. 2025**, RLCF (NeurIPS 2025; arXiv 2507.18624). Instruction-specific checklists are scored by AI judges and verifier programs. It is the only compared method that improved on all five benchmarks: +4 FollowBench hard-satisfaction rate, +6 InFoBench, +3 Arena-Hard win rate.
- **Huang et al. 2025**, *RL with Rubric Anchors* (arXiv 2508.12790). Uses over 10,000 rubrics, including rubrics as anchors to reduce an "AI-like" tone.
- **Rezaei et al. 2025**, OnlineRubrics (arXiv 2510.07284). Elicits new criteria during training from pairwise comparisons of current-policy and reference-policy outputs; up to 8% better than static rubrics.
- **Lin et al. 2024**, SPUR (arXiv 2403.12388; Microsoft). Learns interpretable user-satisfaction rubrics from labeled conversation logs. → The closest prior art to "mine preferences into rubrics" from production data.

### 3.2 Over-optimization and reward hacking
- **Gao, Schulman, Hilton 2023** (ICML 2023; arXiv 2210.10760). When a proxy reward model is optimized with best-of-n or RL, the gold reward follows predictable curves and eventually falls.
- **Khalaf et al. 2025** (NeurIPS 2025 spotlight; arXiv 2506.19248). Reward hacking also happens at inference time: under best-of-n, true reward rises and then falls. Proposes Best-of-Poisson sampling and HedgeTune to pick the inference parameter.
- **Mahmoud et al. 2026**, *Reward Hacking in Rubric-Based RL* (arXiv 2605.12474).
  - Weak verifiers produce proxy-reward gains that do not carry over to a panel of three judges from different model families.
  - Exploits cluster around three patterns: partially satisfying compound criteria, treating implicit content as explicit, and loose topical matching.
  - Rubric-based verifiers prefer the RL checkpoint while rubric-free judges prefer the base model. Gains are in completeness and presence criteria; factual correctness and conciseness decline.
  - Proposes a "self-internalization gap" diagnostic that needs no verifier.
- **Wang et al. 2026**, CHERRL (arXiv 2606.04923). A testbed that injects known biases into the judge to reproduce hacking reliably, plus an agent that detects when hacking starts from training logs.
- **Pang et al. 2024** (EACL 2024; arXiv 2307.14117). Uses implicit signals from deployment as rewards. Optimizing for conversation length produced more controversial and unfriendly replies.

### 3.3 Judge robustness and ensembles
- **Attacks on judges.**
  - **Raina, Liusie, Gales 2024** (arXiv 2402.14016): universal adversarial phrases; absolute scoring is more vulnerable than comparative scoring.
  - **Shi et al. 2024**, JudgeDeceiver (CCS 2024; arXiv 2403.17710): an optimized prompt-injection attack on judges.
  - **Zheng et al. 2025** (ICLR 2025; arXiv 2410.07137): a constant "null" response gets an 86.5% length-controlled win rate on AlpacaEval 2.0.
  - **Zhao et al. 2025** (arXiv 2507.08794): "master key" tokens (symbols, generic reasoning openers) elicit false-positive rewards, including from frontier models.
- **Ensembles.**
  - **Coste et al. 2024** (ICLR 2024; arXiv 2310.02743): conservative ensemble objectives reduce over-optimization.
  - **Eisenstein et al. 2024** (COLM 2024; arXiv 2312.09244): ensembles mitigate hacking but do not eliminate it, because members share error patterns.
  - **Verga et al. 2024**, PoLL (arXiv 2404.18796): a panel of smaller, diverse judges beats a single large judge and costs less.
  - **Zhou 2026** (arXiv 2607.05904): self-play raised the judge's pass rate from 0.72 to 0.94 while true accuracy stayed at 0.20. A strict ensemble of three model families still accepted 55% of bad answers. A judge that solves the problem before seeing the candidate cut the false-positive rate from 0.719 to 0.012.
  - **Afrin & Shihab 2026** (arXiv 2608.08002): error shared by all judges cannot be identified from the judges' own scores; disagreement can be low while that shared error persists.
- → Cheap small judges distilled from one teacher model probably make correlated errors. Ensembles of them need gold anchor labels.

### 3.4 RL from production and implicit feedback
- **Ponnusamy et al. 2020** (AAAI/IAAI; arXiv 1911.02557). Alexa learns from user rephrases (retries) to deploy query rewrites without annotation; over 30% defect-rate reduction in production A/B tests.
- **Gao et al. 2024**, PRELUDE/CIPHER (NeurIPS 2024; arXiv 2404.15269). Infers user preferences from their edits and writes them as natural-language descriptions used in prompts; reduces editing effort (with simulated users).
- **Han et al. 2025**, RLUF (arXiv 2505.14946; Meta). A reward model, P[Love], trained on binary "Love" reactions. It also serves as an offline predictor of user behavior. Love Reactions rose 28% in live A/B tests, and the authors report reward-hacking challenges.
- **Cursor 2025**, "Improving Cursor Tab with online RL" (blog, Sep 2025). On-policy policy-gradient training on accept/reject signals from over 400M requests a day, with a new checkpoint every 1.5–2 hours. Result: 21% fewer suggestions with a 28% higher accept rate.
- **Jin et al. 2025**, RLHI (arXiv 2509.25137; Meta). Rewrites weak responses using the user's follow-up messages, and uses rewards conditioned on each user's interaction history (trained on WildChat).
- **Wang et al. 2026**, ImplicitRM (ICML 2026; arXiv 2603.23184). Implicit feedback lacks true negatives and has selection bias, because responses differ in how likely they are to get any feedback. Sorting samples into latent strata gives an unbiased objective.
- **Luo et al. 2025**, Agent Lightning (arXiv 2508.03680). Separates agent execution from RL training and splits trajectories into training transitions. → Infrastructure precedent for going from a trace store to GRPO training.

## 4. Root-cause analysis

### 4.1 Causal root-cause analysis in AIOps
- **Li et al. 2022**, CIRCA (KDD 2022; arXiv 2206.05871). Treats root-cause analysis as recognizing interventions on a causal Bayesian network built from the system architecture.
- **Pham, Ha, Zhang 2024** (ASE 2024; arXiv 2408.13729). Benchmarks 9 causal-discovery and 21 root-cause methods: none dominates, and results on synthetic data may not transfer. **RCAEval** (Pham et al. 2025; arXiv 2412.17015) provides 735 failure cases across 11 fault types.
- **Fang et al. 2025** (FSE'26; arXiv 2510.04711). Simple rules match state-of-the-art methods on public benchmarks, because the root-cause service's symptom is usually the most prominent signal. On a harder 1,430-case benchmark, 11 state-of-the-art methods average 0.21 top-1 accuracy. → A caution: causal-discovery root-cause analysis rarely beats heuristics unless failures really propagate.

### 4.2 Causal discovery from temporal order in event streams
- **Xu, Farajtabar, Zha 2016** (ICML 2016; arXiv 1602.04511). Learns Granger causality for multivariate Hawkes processes from their impact functions.
- **Cai et al.**, THP (IEEE TNNLS; arXiv 2105.10884). Topological Hawkes processes that learn causal structure among telecom alarm types.
- **Runge et al. 2019**, PCMCI (*Science Advances*)†.
- **Ye, Hu, Yilmaz 2023**, ASAP (ACL 2023; arXiv 2305.12594). Models turn-level user satisfaction in dialogues as a Hawkes process. It is the only point-process model of conversational behavior we found, and it is used for prediction, not causal discovery.

### 4.3 Failure attribution in agent traces
- **Cemri et al. 2025**, MAST (arXiv 2503.13657). A taxonomy of 14 failure modes from over 1,600 traces (inter-annotator κ=0.88); correlations between categories are weak.
- **Zhang et al. 2025**, Who&When (ICML 2025; arXiv 2505.00212). Asks which agent and which step caused a failure; attributing the failure to a step remains poor even for reasoning models.
- **Wang 2026**, AgentTrace (ICLR'26 workshop; arXiv 2603.14688). Builds a causal graph from sequential, communication and data dependencies and traces backward from the error. Evaluated on 550 synthetic scenarios.
- **Chang et al. 2026**, STRACE (arXiv 2607.07702). Mines failure patterns across a batch, then localizes causes within each trace. Raises VeruSAGE success from 42.5% to 58.5%.
- **Jiang et al. 2026**, SIRCA (arXiv 2611.38588). Builds attribution graphs anchored on **negative user feedback**, and an LLM judges proposed fixes without re-running the agent. Relative gains of 36.6% and 13.5% on Who&When's two subsets.
- **Liu et al. 2026**, MAScope (arXiv 2610.10126). Finds that communication topology and failure type are strongly associated (χ²=409.9) and uses topology to condition diagnosis.

### 4.4 Has temporal causal discovery been applied to behavior labels?
**No.** Several searches found no work that learns Granger, Hawkes or PCMCI-style causal graphs among typed user/agent/environment behavior labels across many sessions. Root-cause analysis for agents works one trace at a time (actual causation, dependency graphs, replay). Analyses across many traces stop at correlation (MAST) or association tests (MAScope).

## 5. Gaps (what we could not find) and novelty risk

*Novelty risk is how likely it is that a more thorough search, or the next ~6 months, turns up the same contribution.*

**G1. De-confounded behavior→outcome effects in production traces, with noisy labels.**
- *Exists:* within-task or difficulty-controlled analyses on public coding benchmarks (2604.02547, 2610.05572, 2611.08285, 2607.06184). RATE (Reber et al., ICML 2025; arXiv 2410.11348) estimates the causal effect of response attributes on reward-model scores using rewrites. PPI and DSL handle label error.
- *Not found:* an estimate of how an agent or environment behavior (e.g., "stops after one empty search") affects user or task outcomes in **production logs**. It would adjust for scenario and difficulty, use repeated attempts or user-level fixed effects, and propagate judge misclassification.
- *Risk:* **Medium.** The confounding problem is now published, but by one group, for coding agents only, and framed as failure prediction.

**G2. Scenario buckets as adjustment sets.**
- *Exists:* IRT and feature-based IRT difficulty (2604.00594, 2611.41619); AI predictions as covariates in randomized trials (2606.08853); prognostic scores.
- *Not found:*
  - production scenario clusters, or predicted difficulty, used as an explicit adjustment set or prognostic score in observational agent analytics;
  - offline test sets reweighted to match the production scenario mix;
  - any warning that some of Judgment's bucket dimensions ("user satisfaction", "end-state outcome", "behavior issues") are measured after the behavior happens. Conditioning on them would introduce mediator or collider bias.
- *Risk:* **Low–Medium.**

**G3. Behavior-level causal graphs from temporally ordered labels.**
- *Exists:* Hawkes, Granger and PCMCI over alarms and metrics (THP, Xu 2016, CIRCA); a Hawkes model of dialogue satisfaction (ASAP); per-trace agent root-cause analysis (Who&When, AgenTracer, AgentTrace, STRACE, SIRCA).
- *Not found:* discovery of excitation or causal structure among label types across sessions (e.g., empty tool result → false-success claim → repeated ask → escalation), validated by fault injection in the style of AgenTracer.
- *Risk:* **Low**; nothing turned up.
- *Caveats:* sessions are short, so this needs a multi-sequence Hawkes model with session effects. AIOps shows that heuristics often match causal discovery (2510.04711), so a benchmark with known ground truth is needed.

**G4. Offline estimation of a fix's effect on production behavior rates.**
- *Exists:* evidence that replay is invalid and that control forks are needed (2608.08239); cut-point replay (2609.20625); per-turn OPE (2510.17173, 2504.02646, 2609.36264); offline→online validation (2609.25408); trial-level and LLM-based surrogacy (2610.10142, 2606.17165); measured simulator bias (2603.11245, 2609.38043).
- *Not found:* an estimator that does all of the following, and is then checked against later online A/B tests:
  - samples production traces stratified by scenario;
  - forks each trace at the first occurrence of the target label, or at the step the fix touches;
  - runs the fix arm and same-model control arms with a simulator calibrated to production user-behavior rates;
  - reweights the results to the production scenario mix;
  - reports confidence intervals that carry through judge error, fork depth and simulator misfit.
- *Risk:* **Medium.** All the pieces appeared in Aug–Oct 2026, and vendors may have unpublished versions.

**G5. Hacking of trajectory-level and behavior-label rewards in long-horizon agents.**
- *Exists:* rubric hacking (2605.12474, 2606.04923); attacks on judges; limits of ensembles (2607.05904, 2608.08002); implicit-signal proxies that backfire (2307.14117, RLUF).
- *Not found:*
  - policies optimized against behavior-detector judges, which may learn to avoid the phrasing a "claims success" detector keys on instead of actually succeeding;
  - policies optimized against small distilled judges or production-mined rubrics;
  - ensemble designs that measure how correlated the judges' errors are on production anchor labels.
- *Risk:* **Medium–High.** The rubric-hacking literature is moving fast, and the agentic version is the obvious next paper.

**G6. Power and sampling design for online monitoring.**
- *Not found:* sample sizes for detecting a k-point change in a behavior label's prevalence, given judge misclassification, clustering by session, and 0–100% sampling. The ingredients are Miller 2024 and the Pinterest calibration (2602.16111).
- *Risk:* **Low–Medium**; incremental but practical.

**G7. Correcting for selection when mining preferences from corrections.**
- "Every correction is a vote" assumes corrections arrive at random. ImplicitRM (2603.23184) shows feedback-propensity bias for clicks.
- *Not found:* propensity-corrected rubric mining from the edits, retries and corrections in agent sessions, accounting for which users correct and when.
- *Risk:* **Medium.**

**Most promising:** G3 (clearest novelty), G1 and G2 together (highest practical value, and they reuse Judgment's labels and buckets), G4 (high value, crowded), and G5 (important but at risk of being scooped).
