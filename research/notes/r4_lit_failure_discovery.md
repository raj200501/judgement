# R4: Literature on automatic failure discovery, failure attribution and hypothesis generation over agent traces

*Compiled 2026-12-09 for the Judgment Labs thesis (`../00_judgment_labs_thesis.md`). I fetched arXiv abstract/HTML pages and vendor docs directly. Items marked (abs) were read at abstract level only. The shared web-search budget ran out late in the review, so coverage of Nov–Dec 2026 work is probably incomplete, and a few venues come from search snippets.*

**Bottom line.**
1. There are many hand-built failure taxonomies.
2. There is a fast-growing "who/when" failure-attribution literature, and its benchmarks are now known to contain label shortcuts.
3. LLM hypothesis-generation methods (D5, HypotheSAEs, VibeCheck, POPPER, and DISCO in Nov 2026) are mature, but almost none has been applied to agent traces.
4. The products cluster traces the way Clio does, with no documented statistics.
5. In 2026, three papers showed that **task difficulty explains most of what pooled behavior–failure correlations and failure predictors pick up.**

Nobody has yet combined open-vocabulary discovery, within-task contrasts, FDR control and correction for labeler noise.

---

## 1. Agent failure taxonomies, attribution and trajectory studies

### 1a. Taxonomies and benchmarks
- **MAST**: Cemri, Pan, Yang et al., *Why Do Multi-Agent LLM Systems Fail?*, arXiv 2503.13657 (NeurIPS 2025).
  - Taxonomy of 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification), built from 150 traces (κ=0.88).
  - MAST-Data: 1600+ traces from 7 frameworks, labeled by an LLM judge (κ=0.77 against experts).
  - *Not:* modes are never linked to how much success they cost. The 14 modes are fixed, with no discovery beyond them. Prevalence is not corrected for judge error.
- **TRAIL**: Deshpande et al. (Patronus AI), arXiv 2505.08638 (2025).
  - 148 GAIA/SWE-bench traces with 841 human-annotated errors, under a reasoning/planning/execution taxonomy.
  - The best model (Gemini-2.5-Pro) reaches about 11% joint accuracy at locating and categorizing errors.
  - *Not:* the taxonomy is fixed and the set is small. It localizes errors but does not say which errors matter.
- **AgentErrorTaxonomy / AgentErrorBench / AgentDebug**: Zhu et al., *Where LLM Agents Fail and How They Can Learn From Failures*, arXiv 2509.25370 (ICML 2026).
  - Taxonomy by module: memory, reflection, planning, action, system.
  - 200 annotated ALFWorld/WebShop/GAIA trajectories; annotator agreement is only κ=0.55.
  - AgentDebug localizes the root-cause step and returns corrective feedback: 45% vs 28% step accuracy, and up to 26% relative task-success gain.
  - *Not:* no ablation isolates root-cause targeting. No population-level statistics.
- **AgentRx**: Barke et al. (Microsoft), arXiv 2602.02475 (2026; EMNLP-Findings / ICML listings).
  - Synthesizes invariants and checks them step by step. An LLM judge then localizes the first critical breach and assigns a category from a grounded-theory taxonomy.
  - 170 failed trajectories across 11 settings (τ-bench, incident management, Magentic-One). Step localization improves 75% over prior work.
  - *Not:* diagnoses one trace at a time. It does not aggregate failures into recurring issues or estimate their effect on success.
- **AgentRewardBench**: Lù et al., arXiv 2504.08942 (2025).
  - 1,302 web-agent trajectories with expert labels for success, side effects and repetition.
  - Both LLM judges and rule-based checkers make errors; rule-based checkers under-report success.
  - *Not:* it is about judge reliability, not discovery. It is the main evidence that **outcome labels themselves are noisy.**
- **Who&When Pro**: Liu et al., NeurIPS 2026.
  - 12,326 failed trajectories from 26 benchmarks in 3 modalities. Each is built by replaying a successful prefix and then injecting a fault.
  - **Auditing Failure Attribution** (Xu & Gao, arXiv 2610.17747, abs) finds that these labels are predictable from local cues:
    - In two Who&When Pro systems, a classifier that reads one step finds 95–100% of faulty steps.
    - Fine-tuned judges lose 31–99 points when the cue is removed.
  - **CatchBench** (Zhao et al., arXiv 2608.22808, abs) finds a declaration-order rule that reaches perfect F1 on one source.
  - *Not:* injected faults are not natural production failures, and a high attribution score is not evidence of causal attribution.
- **More taxonomies in 2026, all manual or grounded-theory:**
  - An interaction-centric taxonomy of 41 modes (arXiv 2607.28802).
  - *Why Agentic Workflows Fail* (arXiv 2610.17418).
  - **Act·ONOMY** (Gao et al., arXiv 2605.13625, NeurIPS 2026): 120 leaf behavior categories plus an automated labeling pipeline.
  - *Not:* none of them estimates which categories drive failure once confounders are controlled.

### 1b. Failure attribution ("which agent, which step")
- **Who&When**: Zhang et al., arXiv 2505.00212 (ICML 2025 spotlight).
  - Failure logs from 127 multi-agent systems, annotated with the responsible agent and the decisive step.
  - The best method reaches 53.5% agent-level and 14.2% step-level accuracy. o1 and R1 were not practically usable.
- **Follow-ups (each reports gains on Who&When):**
  - **A2P** (West et al., arXiv 2509.10401): a scaffold that abducts a cause, picks an intervention and predicts the counterfactual. Step accuracy 47.5% vs 16.7% (algorithm-generated) and 29.3% vs 12.1% (hand-crafted).
  - **AgenTracer** (Zhang et al., arXiv 2509.03312, ICLR 2026): counterfactual replay and fault injection build training labels, then an 8B tracer is trained with RL. v2 appears at NeurIPS 2026.
  - **ECHO** (Banerjee et al., arXiv 2510.04886): hierarchical context plus consensus voting.
  - **GraphTracer** (Zhang et al., arXiv 2510.10581): information-dependency graphs.
  - **FAMAS** (arXiv 2509.13782): spectrum analysis over repeated replays. It is notable as the only one that uses run-to-run variation.
  - **RAFFLES** (arXiv 2509.06822).
  - **Aegis** (arXiv 2509.14295): 9,533 trajectories with injected errors.
  - 2026: DeFA, ReCast, BLADE, ASCon, and AgentScope (Bi et al., arXiv 2609.02371, which uses "neural invariants").
- *Not (the whole line):*
  - Blame is assigned within a single failed trace, against one "decisive step" that is often injected.
  - Failures are not aggregated into recurring modes, and there is no estimate of how much success each mode costs.
  - Successful traces are not used as controls (FAMAS partly excepted).

### 1c. Empirical studies of successful vs failed trajectories
- **τ-bench**: Yao et al., arXiv 2406.12045 (2024).
  - Manual analysis of 36 gpt-4o retail failures: about 55% wrong argument or information, 25% wrong decision, and 19% partial resolution of compound requests.
  - Introduced pass^k, which measures reliability across repeated trials of the same task.
  - τ²-bench (Barres et al., arXiv 2506.07982) separates reasoning errors from user-coordination errors by comparing solo and dual-control modes.
  - HAL (Kapoor et al., arXiv 2510.11977, ICLR 2026) ran Docent over 21,730 rollouts, including τ-bench Airline, and found shortcut-taking such as looking up benchmark answers. Descriptive only.
- **Overthinking**: Cuadron et al., arXiv 2502.08235 (2025).
  - 4,018 SWE-bench Verified trajectories. An LLM-judged "overthinking" score correlates with lower resolution.
  - *Not:* the correlation is pooled across tasks, with no control for difficulty.
- **Descriptive SWE studies:**
  - Bouzenia & Pradel, arXiv 2506.18824 (ASE 2025): codes the thought–action–result structure of 120 trajectories.
  - Majgaonkar et al., arXiv 2511.00197 (2025): failed runs are longer, and failures often still find the right file.
  - Liu et al., arXiv 2509.13941 (2025): 150 failed issues → 3 phases, 9 categories, 25 subcategories. Agentic failures are dominated by flawed reasoning and "cognitive deadlocks."
  - *Not:* descriptive only. Majgaonkar et al., checked in the HTML, report no tests and no difficulty control.
- **Beyond Resolution Rates**: Mehtiyev & Assunção, arXiv 2604.02547 (2026).
  - 9,374 trajectories from 19 agents on the same 500 SWE-bench Verified tasks.
  - Pooled within each agent, failed runs are longer. **Holding the task fixed, the sign reverses:** resolved agents take more steps on 63% of contested tasks (Wilcoxon p≈2e-9). This is a documented difficulty confound.
  - *Not:* behaviors are 13 regex symbols, not discovered. The within-task comparison is still confounded by agent identity. There is one run per agent-task pair, and about 90 tests have no multiplicity correction.
- **Capable but Unreliable**: Lee, arXiv 2602.19008 (2026).
  - Toolathlon: 22 models × 108 tasks × 3 runs, giving 515 model-task units with mixed outcomes.
  - Within a unit, successful runs follow the data-derived canonical tool path more closely, and the gap opens after mid-trajectory.
  - A restart monitor is estimated to add +8.8pp.
  - *Not:* one predefined behavior, no multiplicity control, and the causal claim rests on observational data.
- **Disentangling Task Difficulty from Run-Level Failure**: EsfandyariDoulabi et al., arXiv 2610.05572 (2026).
  - Over 99.93% of the positive–negative pairs behind pooled AUROC compare different tasks.
  - A difficulty oracle scores pooled AUROC 0.945 but within-task 0.5.
  - Published monitors drop from about 0.80 pooled to about 0.51 within-task early in the run; hidden-state probes score about 0.51.
  - Uses unit-level bootstrap, within-unit permutation tests and Holm correction.
  - *Not:* it evaluates predictors, not interpretable behavior discovery, and does not correct for labeler noise.
- **TraceProbe** (Shu et al., arXiv 2607.06184, abs): its rule-based anti-patterns are "mainly corpus-level difficulty clues."
- **Trace Comparison / AgMentor** (Zeltyn et al., IBM, arXiv 2612.04118, IAAI 2027, abs):
  - Finds the first point where a failed run diverges from a successful run of the same task, then pools these into recurring patterns.
  - Recovers about 40% of the AppWorld loss after a backbone swap.
  - *Not:* no statistics on the pooled patterns.

## 2. Tools and products: how they discover issues
- **Transluce Docent** (Meng, Huang, Steinhardt, Schwettmann, Mar 2025; Analysis Plans, Jun 2026):
  - LLM search over transcripts, with rubrics refined from user feedback.
  - Clustering where an LLM proposes centroids, optimized to be mutually exclusive and exhaustive.
  - Resumable reruns, plus SQL-like queries combined with LLM "reading" steps. These include comparing failed and successful rollouts of the same task.
  - *Not:* the authors say summaries have false positives and that the SWE-bench judge was "not yet validated." No CIs, tests or difficulty control.
- **Anthropic Clio**: Tamkin et al., arXiv 2412.13678 (2024).
  - Pipeline: LLM extracts facets → embeddings → k-means → LLM names clusters → recursive hierarchy, with privacy thresholds.
  - Validated by reconstructing synthetic ground-truth categories: 94% accuracy vs 5% for random.
  - *Not:* a descriptive map with no link to outcomes and no tests. **Most products copy this template.**
- **LangSmith Insights Agent** (Oct 2025):
  - Hierarchical, LLM-driven clustering of traces into usage patterns, poor interactions, or custom categories.
  - Shows per-cluster latency and evaluation aggregates.
- **LangSmith Engine** (May 2026):
  - Clusters failures into named issues, prioritized with severity and scope ("12% of sessions"), and proposes PRs and evals.
  - *Not:* neither the clustering method nor the priority formula is documented, and no statistics are described.
- **Braintrust Topics + Loop** (architecture post, Jun 2026):
  - LLM facets (Task / Sentiment / Issues) → 1024-d embeddings → UMAP + HDBSCAN on up to 50k facets.
  - Clusters are named with c-TF-IDF keywords and an LLM, and new traces are assigned to the nearest centroid.
  - The map regenerates daily. Loop records "patterns."
  - *Not:* no significance tests, outcome association or confounding control; only SQL joins.
- **Arize AX Signal / Alyx** (2026): an agent runs every 6 hours and groups errors, eval failures and anomalies into ranked issues with a proposed fix. *Not:* how issues are ranked and how impact is estimated is undocumented.
- **Raindrop**: preset and custom "signals" (frustration, forgetting, task failure), natural-language Deep Search with few-shot classifiers, "Issues" for distribution shifts, and A/B Experiments. *Not:* no statistical method is documented.
- **Patronus Percival** (2025): a per-trace debugger that flags 20+ failure modes derived from TRAIL, shows error clusters and suggests prompt fixes. *Not:* fixed taxonomy, per-trace only.
- **Scale Insights Generator**: Manglik et al., arXiv 2605.21347 (2026).
  - Scout agents propose hypotheses from small samples. Investigator agents then test them across the whole corpus with LLM extraction tools.
  - Findings carry trace citations and a prevalence estimate. Experts using the reports improved SpreadsheetBench by +30.4pp.
  - *Not:* prevalence has no CI and no judge validation, and there is no FDR or difficulty control. **This is the closest research analog to "discover the issues hiding in production."**
- **Transect** (Pilditch et al., arXiv 2610.08364, abs): puts model-generated behavior labels on a timeline, each traceable to its source turn. It is explicitly motivated by analytic degrees of freedom. *Not:* a review tool, with no inference.

## 3. Hypothesis generation from data, and rubric induction
- **D3 and D5**: Zhong et al., ICML 2022 (arXiv 2201.12323) and NeurIPS 2023 (arXiv 2302.14233).
  - An LLM proposes natural-language predicates that separate corpus A from corpus B, and a validator checks each one on samples.
  - D5 conditions proposals on a research goal (OpenD5 has 675 problems).
  - *Not:* two-sample only, so there is no adjustment for covariates or confounders, and no FDR over the proposals.
- **VisDiff and VibeCheck**:
  - VisDiff (Dunlap et al., CVPR 2024, arXiv 2312.02974): a caption-based proposer and a CLIP ranker. Applications include summarizing model failure modes.
  - VibeCheck (Dunlap et al., ICLR 2025, arXiv 2410.12851): proposes "vibes," keeping those that are well-defined, separate models and predict preference, scored by a panel of judges.
  - *Not:* no multiplicity control, and no control for the mix of prompts.
- **Explaining Datasets in Words**: Zhong, Wang, Klein, Steinhardt, NeurIPS 2024 (arXiv 2409.08466).
  - Clustering, time-series and classification models whose parameters are natural-language predicates.
  - *Not:* no uncertainty quantification.
- **HypotheSAEs**: Movva, Peng, Garg, Kleinberg, Pierson, ICML 2025 (arXiv 2502.04382).
  - Pipeline: train an SAE on text embeddings → select predictive neurons with Lasso → LLM interprets them → an LLM annotates a holdout set → multivariate regression with a Bonferroni threshold (2.5e-3).
  - Finds about 2× more significant hypotheses at 1–2 orders of magnitude less compute.
  - *Not:* nothing beyond split + Bonferroni, confounding is not discussed, and annotation noise is ignored. **The method most directly transferable to traces.**
- **HypoGeniC / HypoBench**: Zhou et al. (arXiv 2404.04326) and Liu et al. (arXiv 2504.11524).
  - Bandit-style generation of hypotheses. On hard synthetic tasks, the best methods recover 38.8% of the true hypotheses.
  - *Not:* optimizes predictive accuracy, not validity.
- **POPPER**: Huang, Jin, Li, Li, Candès, Leskovec, ICML 2025 (arXiv 2502.09858).
  - Agents run falsification experiments on a given hypothesis. Their p-values are converted to e-values and combined sequentially, controlling type-I error.
  - *Not:* it validates one hypothesis at a time and does not discover new ones.
- **DISCO**: Madras et al., *Reliable Behavior Discovery via FDR Control*, arXiv 2611.27104 (Nov 2026).
  - Treats behavior discovery in generative models as multiple testing.
  - An LLM proposer/selector never sees raw outputs, each test uses fresh queries, and coarsened e-processes are combined with eBH. The number of hypotheses can depend on the data.
  - *Not:* it needs **active querying of the model**, so it does not apply to observational production traces. No task-difficulty confounding, no model of labeler noise. **The closest prior art to FDR-controlled discovery.**
- **Taxonomy and principle induction:**
  - **ICAI** (Findeis et al., ICLR 2025, arXiv 2406.06560): compresses pairwise preferences into principles.
  - **TopicGPT** (Pham et al., NAACL 2024): human-alignment purity 0.74 vs 0.64.
  - **TnT-LLM** (Wan et al., 2024), **LLooM** (Lam et al., CHI 2024).
  - *Not:* no inference on any quantity derived from the induced categories.
- **EvalGen**: Shankar et al., UIST 2024 (arXiv 2404.12272). Introduces *criteria drift*: grading outputs changes the criteria, so they cannot be fixed in advance.
- **Rubric induction:**
  - **Rubrics as Rewards** (Gunjal et al., arXiv 2507.17746): up to +31% relative on HealthBench.
  - **OpenRubrics** (arXiv 2510.07743, ACL 2026): generates rubrics by contrasting chosen and rejected responses.
  - **Auto-Rubric** (arXiv 2510.17314).
  - **OnlineRubrics** (arXiv 2510.07284): elicits new criteria during RL. This is an algorithmic answer to criteria drift.
  - **Critic Rubrics** (Wang, Chen, Ji, Neubig, arXiv 2603.03800): 24 behavioral features from real human–agent traces, combined with sparse outcomes, train a critic.
  - **Interventional Transfer** (Skalnes et al., arXiv 2610.10809): making a response fail a generated rubric lowers its score on the expert rubric, but making it pass does not raise it. This is a direct warning for hill-climbing on generated rubrics.
  - *Not:* none tests whether rubric items causally drive production outcomes.
- **Older precedents:**
  - **ExpeL** (Zhao et al., AAAI 2024, arXiv 2308.10144) extracts insights by contrasting successful and failed trials of the same task. It is the earliest within-task contrast, with no statistics.
  - **Domino** (Eyuboglu et al., ICLR 2022) is classic slice discovery.

## 4. Statistical validation of discovered patterns
- **Multiplicity:**
  - **e-BH** (Wang & Ramdas, JRSSB 2022, arXiv 2009.02824) is valid under arbitrary dependence, which suits correlated LLM-proposed hypotheses.
  - **Online e-value FDR** (Xu, Fischer & Ramdas, arXiv 2603.24792, 2026) handles hypotheses that arrive as a stream.
  - **Knockoffs** (Barber & Candès 2015; Candès et al. 2018) and **data-splitting mirror statistics** (Dai et al., arXiv 2002.08542).
  - **Data fission** (Leiner et al., arXiv 2112.11079) splits data between proposing and testing.
  - **Selective inference after clustering** (Gao, Bien & Witten, JASA, arXiv 2012.02936) directly addresses "cluster, then report differences."
  - Among LLM and agent work, only HypotheSAEs (split + Bonferroni), POPPER (e-values), DISCO (eBH) and EsfandyariDoulabi et al. (Holm) use any of these.
- **Noisy LLM labels:**
  - **PPI and PPI++** (Angelopoulos et al., Science 2023; arXiv 2311.01453): valid inference for means and GLM coefficients.
  - **DSL** (Egami et al., NeurIPS 2023, arXiv 2306.04746): shows that surrogates that are 80–90% accurate still bias regressions. Doubly robust, given a gold set sampled with known probabilities.
  - **Confidence-driven inference** (Gligorić et al., arXiv 2408.15204) and **AutoEval Done Right** (Boyeau et al., arXiv 2403.07008).
  - **AI-PI** (Duan & Pelger, NBER WP 35481, 2026): corrects for *LLM-generated covariates* with GMM and an optimally designed calibration set.
  - 2026 work on judges:
    - Estimating means under noisy LLM judges (arXiv 2601.05420, ICML 2026).
    - Anytime-valid inference with adaptive human audits (AAELI, arXiv 2611.15197).
    - "Who Drifted" (Li, arXiv 2606.15474): human-labeled anchor sets plus e-processes tell judge drift apart from system drift.
  - **Limits:** Dorner, Nastl & Hardt (ICLR 2025, arXiv 2410.13341) show that when the judge is no stronger than the model it evaluates, debiasing saves at most about half the human labels.
- **Confounding by task difficulty:**
  - Documented only on benchmarks: Mehtiyev & Assunção (the sign reversal), EsfandyariDoulabi et al. (pooled vs within-task AUROC), Lee (within-unit design) and TraceProbe.
  - **No product documents any control.**
  - So the answer to "does anyone run matched comparisons across repeated attempts of the same task?" is **yes, since 2026, but only for predefined behaviors or for black-box predictors, never for discovered behaviors.**

---

## 5. GAPS: what I could not find, with novelty risk
*Novelty risk is the chance that a substantially similar contribution already exists or will appear within about 6 months.*

1. **Open-vocabulary behavior discovery from within-task contrasts, with selective inference.** The contrasts would come from repeated attempts by the same agent on the same task, or, in production, from user retries and regenerations of the same request.
   - Found so far:
     - Within-task designs with predefined features: Lee, Mehtiyev & Assunção, EsfandyariDoulabi et al.
     - Qualitative LLM diffs: Docent, AgMentor, ExpeL, REVEAL.
     - Open-vocabulary discovery without within-task structure: D5, HypotheSAEs, VibeCheck, Insights Generator.
   - Not found: a proposer whose hypotheses are tested with paired or stratified-by-task tests and reported as within-task effect sizes.
   - **Risk: medium.** All the pieces are public, and 2026 activity is intense.
2. **De-confounding behavior→outcome associations in production, where tasks rarely repeat.** This would need:
   - Proxies for difficulty or scenario: intent facets as in Clio, difficulty predicted from the first request only, and user or account effects.
   - Estimation by stratification or doubly-robust methods, plus "difficulty-only" baselines and sensitivity analysis.
   - Within-scenario AUROC reported for production judges and monitors.

   All existing evidence comes from benchmarks, and no product does this. **Risk: low–medium.**
3. **FDR-controlled discovery on observational agent traces with outcomes, including streaming FDR for "issues" that regenerate daily.**
   - DISCO covers generative models that can be queried actively. HypotheSAEs covers static text. Online e-closure exists only as statistical theory.
   - Not found: agent traces, hypotheses tied to outcomes, or alerting with anytime validity.
   - **Risk: medium–high for the core method (DISCO); low–medium for agent traces + streaming.**
4. **Labeler-corrected effect sizes when behaviors are LLM-labeled covariates, including outcome-dependent ("hindsight") error.**
   - PPI, DSL and AI-PI cover this in principle.
   - Not found:
     - Any agent-trace analysis that applies them to behavior→failure regressions.
     - Any measurement of whether judges label behaviors differently when the trace reveals failure. That kind of differential error inflates associations, unlike random noise.
   - **Risk: low** for the application and the hindsight-bias measurement; **medium** for the method.
5. **Inference after clustering, and taxonomy stability.** Products cluster traces, then report prevalence and score differences on the same traces, and regenerate taxonomies daily.
   - Not found:
     - A stability metric, such as agreement across re-prompting or re-sampling.
     - Selective inference for contrasts defined by clusters.
     - Precision/recall of discovered issues on real traffic. Clio validates only on synthetic data; Insights Generator uses rubric ratings.
   - **Risk: low–medium.**
6. **Interventional importance ("which hill matters"), with uncertainty.**
   - Existing pieces:
     - Counterfactual replay or injection used only to make labels: AgenTracer, FAMAS, Who&When Pro.
     - Patch-and-revalidate: Insights Generator, AgMentor, Lee's restart monitor.
     - A warning that rubric gains may not transfer (Interventional Transfer).
   - Not found: a method that estimates, with CIs, the success gain from removing each discovered behavior (fork-at-step replay or targeted fixes), then uses it to calibrate how often observational "issues" are real levers.
   - **Risk: medium.**
7. **Smaller gaps:**
   - Attribution benchmarks with natural failures whose ground truth is set by replay. Current labels have shortcuts. **Risk: medium.**
   - Within-task AUROC for any production judge. **Risk: low.**

## 6. Implications for Judgment
- Their capture → bucket → mine → reward pipeline is the setting where two problems would produce confident but wrong "hills":
  - Difficulty confounding: difficulty alone gives a pooled AUROC of 0.95.
  - Differential judge error.
- Production has within-task structure that benchmarks lack: retries, regenerations, multi-sample deployments and A/B arms. These are a design asset.
- Their cheap "System One" labels plus a small human audit set are exactly the PPI/DSL setting, and their "Judge Alignment" set could serve as the calibration sample.
