# R4: Literature on automatic failure discovery, failure attribution and hypothesis generation over agent traces

*Compiled 2026-12-09 for `../00_judgment_labs_thesis.md`. I fetched arXiv abstract/HTML pages and vendor docs directly. "(abs)" means read at abstract level only. The shared web-search budget ran out late in the review, so coverage of Nov–Dec 2026 is probably incomplete and a few venues come from search snippets.*

**Bottom line.**
1. There are many hand-built failure taxonomies.
2. There is a fast-growing "who/when" failure-attribution literature, and its benchmarks are now known to contain label shortcuts.
3. LLM hypothesis-generation methods (D5, HypotheSAEs, VibeCheck, POPPER, and DISCO in Nov 2026) are mature but almost never applied to agent traces.
4. Products cluster traces the way Clio does, with no documented statistics.
5. In 2026, three papers showed that **task difficulty drives much of what pooled behavior–failure correlations and failure predictors detect.**

Nobody combines open-vocabulary discovery, within-task contrasts, FDR control and labeler-noise correction.

---

## 1. Failure taxonomies, attribution, trajectory studies

### 1a. Taxonomies and benchmarks
- **MAST**: Cemri, Pan, Yang et al., *Why Do Multi-Agent LLM Systems Fail?*, arXiv 2503.13657 (NeurIPS 2025).
  - 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification), from 150 traces (κ=0.88).
  - 1600+ traces labeled by an LLM judge (κ=0.77 against experts).
  - *Not:* modes are not linked to success, the taxonomy is fixed, and prevalence is not corrected for judge error.
- **TRAIL**: Deshpande et al. (Patronus), arXiv 2505.08638 (2025).
  - 148 GAIA/SWE-bench traces with 841 annotated errors. The best model (Gemini-2.5-Pro) reaches about 11% joint accuracy at locating and categorizing them.
  - *Not:* fixed and small. It localizes errors but does not say which ones matter.
- **AgentErrorBench / AgentDebug**: Zhu et al., *Where LLM Agents Fail and How They Can Learn From Failures*, arXiv 2509.25370 (ICML 2026).
  - Taxonomy by module (memory, reflection, planning, action, system). 200 ALFWorld/WebShop/GAIA traces with annotator agreement of only κ=0.55.
  - AgentDebug finds the root-cause step and gives feedback: 45% vs 28% step accuracy, up to 26% relative success gain.
  - *Not:* no ablation that isolates root-cause targeting, no population statistics.
- **AgentRx**: Barke et al. (Microsoft), arXiv 2602.02475 (2026).
  - Synthesizes invariants and checks them step by step; an LLM judge localizes the first critical breach and assigns a grounded-theory category.
  - 170 failed traces across 11 settings (τ-bench, incident management, Magentic-One); +75% step localization over prior work.
  - *Not:* one trace at a time; no aggregation into recurring issues and no estimate of their effect.
- **AgentRewardBench**: Lù et al., arXiv 2504.08942 (2025).
  - 1,302 web-agent traces with expert labels for success, side effects and repetition. Both LLM judges and rule-based checkers make errors; rule-based checkers under-report success.
  - *Not:* about judges rather than discovery. It shows **outcome labels themselves are noisy.**
- **Who&When Pro**: Liu et al., NeurIPS 2026. 12,326 failed traces from 26 benchmarks, built by replaying a successful prefix and then injecting a fault.
  - **Auditing Failure Attribution** (Xu & Gao, arXiv 2610.17747, abs): in two Who&When Pro systems, a classifier that reads one step finds 95–100% of faulty steps, and fine-tuned judges collapse when the cue is removed.
  - **CatchBench** (Zhao et al., arXiv 2608.22808, abs) finds similar shortcuts.
  - *Not:* injected faults are not natural failures, and high attribution scores are not evidence of causal attribution.
- **More 2026 taxonomies, all manual:** a 41-mode interaction-centric taxonomy (arXiv 2607.28802) and **Act·ONOMY** (Gao et al., arXiv 2605.13625, NeurIPS 2026; 120 leaf categories plus an automated labeling pipeline). *Not:* none estimates which categories drive failure under controls.

### 1b. Failure attribution ("which agent, which step")
- **Who&When**: Zhang et al., arXiv 2505.00212 (ICML 2025 spotlight).
  - 127 multi-agent failure logs annotated with the responsible agent and the decisive step.
  - The best method reaches 53.5% agent-level and 14.2% step-level accuracy; o1 and R1 were not practically usable.
- **Follow-ups (each reports Who&When gains):**
  - **A2P** (West et al., arXiv 2509.10401): abduct a cause, act (choose an intervention), predict the counterfactual. Step accuracy 47.5% vs 16.7%.
  - **AgenTracer** (Zhang et al., arXiv 2509.03312, ICLR 2026): counterfactual replay and fault injection build labels for an RL-trained 8B tracer.
  - **ECHO** (Banerjee et al., arXiv 2510.04886): consensus voting.
  - **GraphTracer** (arXiv 2510.10581): information-dependency graphs.
  - **FAMAS** (arXiv 2509.13782): spectrum analysis over repeated replays, the only one that uses run-to-run variation.
  - **RAFFLES** (arXiv 2509.06822); **Aegis** (arXiv 2509.14295, injected errors); 2026: DeFA, BLADE, AgentScope (arXiv 2609.02371).
- *Not (the whole line):*
  - Blame is assigned within one failed trace, against a single "decisive step" that is often injected.
  - No aggregation into recurring modes, no estimate of how much success each mode costs, and no successful traces used as controls (FAMAS partly excepted).

### 1c. Studies of successful vs failed trajectories
- **τ-bench**: Yao et al., arXiv 2406.12045 (2024).
  - Of 36 gpt-4o retail failures: about 55% wrong argument or information, 25% wrong decision, 19% partial resolution. Introduced pass^k (reliability across repeated trials).
  - τ²-bench (Barres et al., arXiv 2506.07982) separates reasoning errors from user-coordination errors.
  - HAL (Kapoor et al., arXiv 2510.11977, ICLR 2026) ran 21,730 rollouts and used Docent on four benchmarks' logs, finding shortcut-taking. Descriptive only.
- **Overthinking** (Cuadron et al., arXiv 2502.08235): across 4,018 SWE-bench traces, an LLM-judged overthinking score correlates with failure. *Not:* pooled across tasks, no difficulty control.
- **Descriptive SWE studies:** Bouzenia & Pradel (arXiv 2506.18824, ASE 2025), Majgaonkar et al. (arXiv 2511.00197; failed runs are longer and often still find the right file), and Liu et al. (arXiv 2509.13941; 150 failures → 25 subcategories, dominated by flawed reasoning and "cognitive deadlocks"). *Not:* descriptive, with no difficulty control reported (Majgaonkar et al. checked: no tests).
- **Beyond Resolution Rates**: Mehtiyev & Assunção, arXiv 2604.02547 (2026). 9,374 traces from 19 agents on the same 500 SWE-bench tasks.
  - Pooled within each agent, failed runs are longer. **Holding the task fixed, the sign reverses:** resolved agents take more steps on 63% of contested tasks (Wilcoxon p≈2e-9).
  - *Not:* regex-defined behaviors, still confounded by agent identity, one run per agent-task pair, about 90 tests with no multiplicity correction.
- **Capable but Unreliable**: Lee, arXiv 2602.19008 (2026).
  - Toolathlon: 22 models × 108 tasks × 3 runs, giving 515 model-task units with mixed outcomes.
  - Within a unit, successful runs follow the canonical tool path more closely, with the gap opening after mid-trajectory. A restart monitor is estimated at +8.8pp.
  - *Not:* one predefined behavior, no multiplicity control, observational causal claim.
- **Disentangling Task Difficulty from Run-Level Failure**: EsfandyariDoulabi et al., arXiv 2610.05572 (2026).
  - Over 99.93% of the pairs behind pooled AUROC compare different tasks.
  - A difficulty oracle scores 0.945 pooled but 0.5 within-task. Published monitors drop from about 0.80 pooled to about 0.51 within-task early in the run.
  - Uses unit-level bootstrap, permutation tests and Holm correction.
  - *Not:* evaluates predictors, not interpretable behaviors; no labeler-noise correction.
- **TraceProbe** (Shu et al., arXiv 2607.06184, abs): its anti-patterns are "mainly corpus-level difficulty clues."
- **AgMentor trace comparison** (Zeltyn et al., IBM, arXiv 2612.04118, abs): pools first divergences between successful and failed runs of the same task into recurring patterns. *Not:* no statistics.

## 2. Tools and products
- **Transluce Docent** (Meng, Huang, Steinhardt, Schwettmann, Mar 2025; Analysis Plans, Jun 2026):
  - LLM search over transcripts, rubrics refined from user feedback, and clustering around LLM-proposed centroids.
  - Reruns of agents, plus SQL-like queries with LLM "reading" steps, including comparing failed and successful rollouts of the same task.
  - *Not:* the authors note false positives and an unvalidated SWE-bench judge; no CIs, tests or difficulty control.
- **Anthropic Clio**: Tamkin et al., arXiv 2412.13678 (2024).
  - LLM extracts facets → embeddings → k-means → LLM names clusters → recursive hierarchy, with privacy thresholds.
  - Reconstructs synthetic ground-truth categories with 94% accuracy.
  - *Not:* descriptive only, with no link to outcomes. **Most products copy this template.**
- **LangSmith**:
  - Insights Agent (Oct 2025): hierarchical LLM clustering of traces with per-cluster metrics.
  - Engine (May 2026): groups failures into prioritized, named issues ("12% of sessions") and proposes PRs and evals.
  - *Not:* methods and priority formula undocumented; no statistics.
- **Braintrust Topics + Loop** (architecture post, Jun 2026):
  - LLM facets → 1024-d embeddings → UMAP + HDBSCAN → c-TF-IDF keywords plus LLM naming → new traces assigned to the nearest centroid. The map regenerates daily.
  - *Not:* no significance tests, outcome association or confounding control.
- **Arize Signal / Alyx** (2026): an agent ranks recurring issues and proposes fixes. *Not:* ranking and impact method undocumented.
- **Raindrop**: preset and custom "signals" (e.g., frustration, task failure), natural-language Deep Search, "Issues" for distribution shifts, and A/B Experiments. *Not:* no documented statistics.
- **Patronus Percival**: a per-trace debugger with 20+ failure modes derived from TRAIL. *Not:* fixed taxonomy.
- **Scale Insights Generator**: Manglik et al., arXiv 2605.21347 (2026).
  - Scout agents propose hypotheses from samples; Investigator agents test them across the whole corpus. Findings carry trace citations and prevalence estimates.
  - Experts using the reports gained +30.4pp on SpreadsheetBench.
  - *Not:* prevalence has no CIs and no judge validation; no FDR or difficulty control. **This is the closest research analog to "discover the issues hiding in production."**
- **Transect** (Pilditch et al., arXiv 2610.08364, abs): puts behavior labels on a timeline that links back to source turns, motivated by analytic degrees of freedom. A review tool, not inference.

## 3. Hypothesis generation and rubric induction
- **D3/D5**: Zhong et al., ICML 2022 (arXiv 2201.12323) and NeurIPS 2023 (arXiv 2302.14233).
  - An LLM proposes natural-language predicates that separate corpus A from corpus B, and a validator checks them; D5 is goal-conditioned.
  - *Not:* two-sample only, with no covariates and no FDR.
- **VisDiff** (Dunlap et al., CVPR 2024, arXiv 2312.02974) and **VibeCheck** (Dunlap et al., ICLR 2025, arXiv 2410.12851).
  - A proposer and a ranker. VibeCheck keeps "vibes" that are well-defined, separate models and predict preference.
  - *Not:* no multiplicity or confounding control.
- **Explaining Datasets in Words** (Zhong et al., NeurIPS 2024, arXiv 2409.08466): statistical models whose parameters are natural-language predicates. *Not:* no uncertainty quantification.
- **HypotheSAEs**: Movva, Peng, Garg, Kleinberg, Pierson, ICML 2025 (arXiv 2502.04382).
  - SAE on text embeddings → Lasso selects neurons → LLM interprets them → holdout set annotated by an LLM → multivariate regression with a Bonferroni threshold.
  - About 2× more significant findings at 1–2 orders of magnitude less compute.
  - *Not:* no confounding control, and annotation noise is ignored. **The method most directly transferable to traces.**
- **HypoGeniC / HypoBench** (arXiv 2404.04326; 2504.11524): bandit-style hypothesis generation; on hard synthetic tasks, the best methods recover only 38.8% of the true hypotheses. *Not:* optimizes predictive accuracy, not validity.
- **POPPER**: Huang, Jin, Li, Li, Candès, Leskovec, ICML 2025 (arXiv 2502.09858).
  - Agents run falsification experiments; their p-values are converted to e-values and combined sequentially, controlling type-I error.
  - *Not:* validates one given hypothesis and does not discover new ones.
- **DISCO**: Madras et al., *Reliable Behavior Discovery via FDR Control*, arXiv 2611.27104 (Nov 2026).
  - Behavior discovery treated as multiple testing. The LLM proposer never sees raw outputs, each test uses fresh queries, and e-processes are combined with eBH.
  - *Not:* needs **active querying of the model**, not observational traces. No confounding, no labeler-noise model. **The closest prior art.**
- **Taxonomy and principle induction:** ICAI (Findeis et al., ICLR 2025, arXiv 2406.06560), TopicGPT (Pham et al., NAACL 2024), TnT-LLM (Wan et al., 2024), LLooM (Lam et al., CHI 2024). *Not:* no inference on quantities derived from the induced categories.
- **EvalGen** (Shankar et al., UIST 2024, arXiv 2404.12272): introduces *criteria drift*: grading outputs reshapes the criteria.
- **Rubric induction:**
  - **Rubrics as Rewards** (Gunjal et al., arXiv 2507.17746).
  - **OpenRubrics** (arXiv 2510.07743): rubrics from contrasting chosen and rejected responses.
  - **Auto-Rubric** (arXiv 2510.17314).
  - **OnlineRubrics** (arXiv 2510.07284): criteria elicited during RL.
  - **Critic Rubrics** (Wang, Chen, Ji, Neubig, arXiv 2603.03800): 24 behavioral features from real traces plus sparse outcomes train a critic.
  - **Interventional Transfer** (Skalnes et al., arXiv 2610.10809): making a response fail a generated rubric lowers its score on the expert rubric, but making it pass does not raise it. A warning for hill-climbing.
  - *Not:* none tests whether rubric items causally drive production outcomes.
- **Precedents:** **ExpeL** (Zhao et al., AAAI 2024) contrasts successful and failed trials of the same task, without statistics. **Domino** (Eyuboglu et al., ICLR 2022) does slice discovery.

## 4. Statistical validation
- **Multiplicity:**
  - **e-BH** (Wang & Ramdas, JRSSB 2022, arXiv 2009.02824) is valid under arbitrary dependence.
  - **Online e-value FDR** (Xu, Fischer & Ramdas, arXiv 2603.24792) handles hypothesis streams.
  - Knockoffs (Barber & Candès 2015; Candès et al. 2018); data-splitting FDR (Dai et al., arXiv 2002.08542); data fission (Leiner et al., arXiv 2112.11079).
  - **Selective inference after clustering** (Gao, Bien & Witten, arXiv 2012.02936).
  - In LLM and agent work, only HypotheSAEs, POPPER, DISCO and EsfandyariDoulabi et al. use any of these.
- **Noisy LLM labels:**
  - **PPI/PPI++** (Angelopoulos et al., Science 2023; arXiv 2311.01453).
  - **DSL** (Egami et al., NeurIPS 2023, arXiv 2306.04746): surrogates that are 80–90% accurate still bias regressions.
  - Confidence-driven inference (Gligorić et al., arXiv 2408.15204).
  - **AI-PI** (Duan & Pelger, NBER WP 35481, 2026): corrects for *LLM-generated covariates*.
  - 2026 work on judges: estimating means under noisy judges (arXiv 2601.05420), anytime-valid audited inference (arXiv 2611.15197), and "Who Drifted" (Li, arXiv 2606.15474), which separates judge drift from system drift.
  - **Limit:** Dorner, Nastl & Hardt (ICLR 2025, arXiv 2410.13341) show that when the judge is no stronger than the model, debiasing saves at most about half the human labels.
- **Confounding by difficulty:**
  - Documented only on benchmarks: Mehtiyev & Assunção, EsfandyariDoulabi et al., Lee and TraceProbe. **No product documents any control.**
  - Matched comparisons across repeated attempts of the same task do exist, but only for predefined behaviors or black-box predictors.

---

## 5. GAPS: what I could not find, with novelty risk
*Novelty risk: the chance that a similar contribution already exists or will appear within about 6 months.*

1. **Open-vocabulary behavior discovery from within-task contrasts, with selective inference.** Contrasts would come from repeated attempts on the same task, or from production retries and regenerations of the same request.
   - Found so far:
     - Within-task designs with predefined features (Lee; Mehtiyev & Assunção; EsfandyariDoulabi et al.).
     - Qualitative LLM diffs (Docent, AgMentor, ExpeL).
     - Open-vocabulary discovery without within-task structure (D5, HypotheSAEs, Insights Generator).
   - Not found: hypotheses tested with paired or stratified-by-task tests.
   - **Risk: medium.**
2. **De-confounding behavior→outcome associations in production, where tasks rarely repeat.** This would need:
   - Scenario and difficulty proxies (Clio-style intent facets, difficulty predicted from the first request).
   - Stratified or doubly-robust estimation, difficulty-only baselines, and within-scenario AUROC for judges.
   - **Risk: low–medium.** All existing evidence is from benchmarks.
3. **FDR-controlled discovery on observational traces with outcomes, including streaming FDR for "issues" that regenerate daily.**
   - DISCO needs active querying; online e-closure exists only as theory.
   - **Risk: medium–high for the core method; low–medium for agent traces + streaming.**
4. **Labeler-corrected effect sizes when behaviors are LLM-labeled covariates, including "hindsight" error.** Hindsight error means judges label behaviors differently once a trace reveals failure; this inflates associations, unlike random noise.
   - PPI, DSL and AI-PI cover the method, but no agent-trace application and no measurement of differential judge error were found.
   - **Risk: low** for the application and measurement; **medium** for the method.
5. **Inference after clustering, and taxonomy stability.** Products cluster traces and report differences on the same data.
   - Not found: a stability metric under re-prompting, selective inference for cluster-defined contrasts, or precision/recall of discovered issues on real traffic.
   - **Risk: low–medium.**
6. **Interventional importance, with CIs.**
   - Existing: replay and injection used to make labels (AgenTracer, FAMAS), patch-and-revalidate (Insights Generator, AgMentor), and Interventional Transfer's asymmetry.
   - Not found: per-behavior success gain measured by fork-at-step replay and used to calibrate observational "issues."
   - **Risk: medium.**
7. **Smaller gaps:** attribution benchmarks with natural failures whose ground truth comes from replay (**risk: medium**).

## 6. Implications for Judgment
- Their bucket → mine → reward pipeline is the setting where two problems would produce confident but wrong "hills":
  - Difficulty confounding: difficulty alone gives a pooled AUROC of 0.95.
  - Differential judge error.
- Production has within-task structure that benchmarks lack: retries, regenerations, multi-sample deployments, A/B arms.
- Their cheap "System One" labels plus a "Judge Alignment" audit set are exactly the PPI/DSL setting.
