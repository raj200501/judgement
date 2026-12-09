# R5 — Literature review: evaluating long-horizon agent trajectories cheaply and reliably

Compiled 2026-12-09. Scope: work through about Nov 2026.
How citations were checked: entries without a mark were checked this session against the arXiv abstract page or a search result. Entries marked † are cited from memory and were not re-checked, because the shared web-search budget ran out partway through. "(abstract only)" means I saw only the abstract or a search snippet.

## 0. Bottom line
- "An agentic judge beats reading the whole trace" is no longer a novel claim. Five 2026 works say much the same, independently: AJ-Bench, AgentHorizon, the Agent-as-a-Judge survey, Recursive Language Models (RLM), and "coding agents are long-context processors". What Judgment adds is evidence past 1M tokens and a cost comparison, from the vendor and with no public benchmark.
- Long traces break judges everywhere tested: TRAIL (best model 11%), Who&When (14% step-level accuracy), Oolong (aggregation below 50% at 128K).
- The closest prior work to "compile a natural-language behavior into a program over cheap atomic predicates" is **ContrAgent** (LTLf contracts compiled to automata, used both online and offline). Nearby: AgentSpec, ShieldAgent, ExecRubrics, PAJAMA, Graph-Structured Rubrics. Older relatives from databases and video: Rekall, EQUI-VOCAL, TASTI.
- Statistical guarantees exist only *per item*: CSE for human agreement; BARGAIN, LOTUS and SUPG for cascades. A 2026 audit (ACTIS) found many cascade guarantees unsound in practice. I found **no guarantee for a verdict over a whole trace that holds as length grows.**

## 1. Agent-as-a-Judge, long-context degradation, trace benchmarks

**Agent-as-a-Judge: the original paper and its successors**
- **Zhuge et al. 2024, Agent-as-a-Judge**, arXiv:2410.10934 (ICML 2025). DevAI: 55 tasks with 365 hierarchical requirements. The agentic judge matched human consensus ~90% of the time, the LLM judge ~70%. *Relevance:* the origin. Its requirement tree is a form of decomposition, but it judges workspaces, not 1M-token traces.
- **You et al. 2026, "Agent-as-a-Judge" (survey)**, arXiv:2611.18067 (abstract only). Organizes the field around multi-agent collaboration, tools, memory and planning. Finds uneven gains when scores are reproduced; names cost as an open problem. Says nothing on how judges behave as trace length grows.
- **Shi et al. 2026, AJ-Bench**, arXiv:2604.18240 (ACL Findings 2026). 155 tasks and 516 trajectories (search, data systems, GUI). Tests gathering information, verifying state and verifying process. Agentic judges beat LLM judges consistently.
- **Lù et al. 2026, AgentHorizon**, arXiv:2610.11050. 1,373 instruction–trajectory pairs with up to 300 screenshots and actions. Negatives are made by *swapping in instructions for closely related tasks*. The best agentic judge (GPT-5.5) reaches 80.9% balanced accuracy, and tools *hurt* open-weight judges. *Relevance:* the closest public counterpart to Judgment's long-horizon claim, with a cheap way to get ground truth.
- **Gou et al. 2025, Mind2Web 2**, arXiv:2506.21506. Builds judge agents from tree-structured rubrics to check answer correctness and source attribution.
- **Judgment blog "Beyond 1M+ Tokens" (Nov 2026).** 100 synthetic trajectories from 100K to 2M tokens, with planted failures and distractors and two rubrics. Up to 1M tokens, evidence F1 was 0.85 for the agent judge against 0.70 for the LLM judge. Chunked screening fell to 0.61–0.68 by 500K. The Jev pre-filter kept 36% of clean chunks. *Relevance:* the target to beat. It is small, from the vendor, and does not vary the position of the evidence.

**Trace debugging and failure attribution**
- **Deshpande et al. 2025, TRAIL**, arXiv:2505.08638. 148 OpenTelemetry traces with 841 labeled errors. The best model (Gemini-2.5-Pro) scores ~11%, and some traces exceed the context window.
- **Zhang et al. 2025, Who&When**, arXiv:2505.00212 (ICML 2025). Failure logs from 127 multi-agent systems. The best method finds the responsible agent 53.5% of the time and the failing step only 14.2%.
- **Zhang et al. 2025, AgenTracer**, arXiv:2509.03312. Labels failures with counterfactual replay and *programmed fault injection*. A small 8B attributor beats Gemini-2.5-Pro and Claude-4-Sonnet by up to 18%.
- **Lù et al. 2025, AgentRewardBench**, arXiv:2504.08942. 1,302 web trajectories labeled by experts. Rule-based checks undercount success, and no single judge is best everywhere.
- **KC 2026, BabelJudge**, arXiv:2606.22329 (abstract only). Nine perturbations of trajectories (hallucinated calls, swapped tools, missing steps…) plus a length-bias metric. No sweep over trace length is reported.
- **Kapoor et al. 2025, HAL**, arXiv:2510.11977. ~2.5B tokens of logs. LLM-aided review found agents searching for the benchmark and misusing credit cards.

**How judges degrade with context, and long-context benchmarks**
- **Xu et al. 2025, ContextualJudgeBench**, arXiv:2503.15620 (ACL 2025). Judge accuracy falls with longer context and responses. The best model (o1) reaches 55% consistent accuracy. **Chen et al. 2026, LongJudgeBench**, arXiv:2606.01629 (EMNLP 2026): judges show a large reliability gap on long-form outputs.
- **Kumar et al. 2026, "Anatomy of a Blind Spot"**, arXiv:2610.15938. *What* the judge sees mattered more than *which* judge, across a 10–17× price range. About 10% of the source carried most of the benefit, and a small entailment graph matched an LLM judge. *Relevance:* supports extracting evidence first, then asking a System One model.
- **Modarressi et al. 2025, NoLiMa**, arXiv:2502.05167 (ICML 2025). Needles that share few words with the question make accuracy collapse as length grows. Also: **HELMET**, arXiv:2410.02694 (ICLR 2025); **RULER**†, arXiv:2404.06654, now saturated; **BABILong**†, arXiv:2406.10149, up to 10M tokens; **Lost in the Middle**†, arXiv:2307.03172; Chroma "Context Rot"† (2025).
- **Bertsch et al. 2025, Oolong**, arXiv:2511.02817. Analyze every chunk, then aggregate. GPT-5, Claude-Sonnet-4 and Gemini-2.5-Pro all score below 50% at 128K. *Relevance:* "how often does behavior X occur?" is this kind of aggregation task, the hardest kind for judges that read everything. **AgentLongBench**, arXiv:2601.20730 (abstract only), builds 32K–4M contexts from agent rollouts.
- **Long-input scaffolds.** **Zhang, Kraska, Khattab 2025, Recursive Language Models (RLM)**, arXiv:2512.24601: the context is stored as a variable in a REPL and the model calls itself on pieces, working at 10M+ tokens. **Cao et al. 2026**, arXiv:2603.20432: coding agents working over files beat the state of the art by 17.3%, and adding retrieval tools did not help consistently. *Relevance:* both independently support Judgment's SQL and code-mode judge design.

## 2. Process reward models, step verifiers, trajectory reward models
- **Choudhury 2025, AgentPRM**, arXiv:2502.10325: process rewards from Monte Carlo rollouts, plus InversePRM; 3B models beat GPT-4o on ALFWorld. **Xi et al. 2025, AgentPRM**, arXiv:2511.08325: scores each step on promise and progress, >8× more compute-efficient. **Xia et al. 2025, AgentRM**, arXiv:2502.18407: explicit reward models work best; best-of-N or beam search adds 8.8 points.
- **Chae et al. 2025, Web-Shepherd**, arXiv:2505.15277 (NeurIPS 2025). Breaks instructions into a *checklist* of subgoals and rewards each step against it. As a verifier it beats GPT-4o-mini by 10.9 points at ~10× lower cost. *Relevance:* precedent for a checklist plus a small model.
- **Lee et al. 2025, PRInTS**, arXiv:2511.19314. A generative process reward model for long-horizon search that *learns to summarize the growing context* so it can score later steps. A precedent for incremental evaluation.
- **Jain et al. 2025, R2E-Gym**, arXiv:2504.07164 (NeurIPS 2025). Verifiers that run tests and verifiers that don't are complementary: each plateaus at 42–43% alone, the hybrid reaches 51% on SWE-bench Verified. The ones that don't run code latch onto style.
- **Shum et al. 2026, SWE-RM**, arXiv:2512.21919 (ICLR 2026). A 30B-total, 3B-active mixture-of-experts reward model. In test-time scaling it lifts Qwen3-Coder-Flash from 51.6% to 62.0%. Verifiers with equal test-time-scaling scores behave differently as RL rewards, which shows the exploitability risk. **Gandhi et al. 2025, SWE-PRM**, arXiv:2509.02360 (NeurIPS 2025): an inference-time process reward model guided by an error taxonomy; closed-model versions add ~10.6 points, open ones often hurt. **SWE-TRACE**, arXiv:2604.14820 (abstract only): a rubric-based process reward model for RL and for pruning actions.
- **Peng et al. 2025, Agentic Reward Modeling**, arXiv:2502.19328. Combines a preference reward model with verifiable correctness checks, which resembles Eval Optimizer routing.
- **Liu et al. 2026, "Actor, Judge, or Teacher?"**, arXiv:2611.17167. Asking "did this action help?" separates useful actions better than "will the task succeed?". Used as a GRPO teacher, JEV lifts ALFWorld from 72.8% to 82.9% and WebShop from 56.8% to 71.4%. **Hou & Yamada 2026, CogJev**, arXiv:2611.00911: System One models are weak at gathering information and adapting to feedback, and rankings depend on how the choice is read out. *Relevance:* the only academic tests of Jev-style models; phrasing and readout drive accuracy.

## 3. Runtime verification, temporal logic, compiling criteria

**Runtime verification for agents**
- **Wang, Poskitt, Sun 2025, AgentSpec**, arXiv:2503.18666 (ICSE 2026). A DSL in which each rule has a trigger, predicates and an enforcement action. LLM-generated rules reach 95.6% precision and 71.0% recall.
- **Chen, Kang, Li 2025, ShieldAgent**, arXiv:2503.22738 (ICML 2025). Policies become probabilistic rule circuits, checked by verification plans that run code. Reaches 90.1% recall with 64.7% fewer API calls.
- **Wang et al. 2025, Pro2Guard/ProbGuard**, arXiv:2508.00500 (ASE 2026). Learns a discrete-time Markov chain over symbolic states from traces and predicts whether an unsafe state will be reached, with PAC bounds.
- **Kamath et al. 2025, Agent-C**, arXiv:2512.23738 (ICLR 2026 workshop). Temporal rules are checked by an SMT solver during generation, with backtracking. τ-bench conformance reaches 100%.
- **Xiao, Liu, Nuzzo 2026, ContrAgent**, arXiv:2609.18128 (abstract only). Records behavior as a *trace of checkable predicates*. LTLf assume-guarantee contracts compile to automata, and **the same automaton gates actions online and scores traces offline**. The contract library can be reused across agents. Competitive with LLM-judge and classifier baselines at orders of magnitude lower latency. **The closest prior art.**
- **Kekatos et al. 2026**, arXiv:2610.09793. Replays AgentDojo, STAC and R-Judge traces through the MonPoly monitor. Rules catch ~70% of attacks but fire on 29.3% of benign runs, because the traces lack approvals and timestamps. One planted line evades a naive provenance check 94–99% of the time. *Relevance:* the trace schema limits what is checkable, and predicates can be spoofed.
- Also: **Cohen, Havelund, Omer, Peled**, first-order past-time temporal logic over LLM conversations (Springer LNCS, DOI 10.1007/978-3-032-41160-0_28; snippet only). **VeriPlan**, arXiv:2502.17898 (CHI 2025): LLM-extracted rules are checked by a model checker, with the user in the loop.

**Translating natural language to temporal logic**
- **nl2spec**, arXiv:2303.04864 (CAV 2023): splits a requirement into sub-translations the user can edit. **Lang2LTL**, arXiv:2302.11649 (CoRL 2023). **NL2TL**, arXiv:2305.07766. **Wang et al. 2025, ConformalNL2LTL**, arXiv:2504.21022: conformal prediction meets a target translation success rate, asking for help when unsure. This is a guarantee at the *compile* step.

**Neurosymbolic queries over video and logs, and proxy models in databases**
- **Fu et al. 2019, Rekall**, arXiv:1910.02993: composes spatiotemporal labels from cheap detectors into event queries. **Zhang et al. 2023, EQUI-VOCAL**, arXiv:2301.00929 (PVLDB 16): synthesizes compositional queries over scene-graph atoms from a few labels plus actively chosen extra labels. *Relevance:* a template for building a behavior query from a handful of labeled traces.
- **LASER**, arXiv:2304.07647 (ICLR 2025): LLM-extracted logical specifications as weak supervision. **NSVS-TL**, arXiv:2403.11021 (ECCV 2024): per-frame vision-language models plus temporal-logic automata, 9–15% better F1 than GPT-4 reasoning. **VQPy**† (MLSys 2024).
- **Kang et al. 2022, TASTI**, arXiv:2009.04540 (SIGMOD 2022): one semantic index reused across queries, up to 24× faster, with guarantees in some cases. **SUPG**† (PVLDB 2020): selection with recall or precision guarantees using proxy models. **LOTUS**, arXiv:2407.11418 (PVLDB 18): cascades from proxy to oracle model with statistical guarantees. **BARGAIN**, arXiv:2509.02896: adaptive-sampling cascades with precision or recall targets.
- **Marchant et al. 2026, ACTIS**, arXiv:2611.35595. An audit finds state-of-the-art cascade tuners "certified unsound" on up to 90.5% of benchmarks. *Relevance:* any guarantee an Eval Optimizer claims needs this kind of audit.

**Compiling natural-language criteria into checklists or programs**
- Atomic decomposition: **FActScore**†, arXiv:2305.14251. **Davidsonian Scene Graph**†, arXiv:2310.18235, and **TIFA**†, arXiv:2303.11897: atomic yes/no questions answered by small VQA models, the closest older analogue of "small questions". **Rule-Based Rewards**, arXiv:2411.01111 (NeurIPS 2024): an LLM grades propositions, which are combined into rules and then a reward.
- **TICK**, arXiv:2410.03608: checklists raise exact agreement with humans from 46.4% to 52.2%. **RLCF**, arXiv:2507.18624. **RocketEval**, arXiv:2503.05142 (ICLR 2025): Gemma-2-2B grades checklist items at 0.965 correlation with humans, >50× cheaper. **LMUnit**, arXiv:2412.13091 (Findings EMNLP 2025): good query-specific tests are hard to generate.
- **SPADE**, arXiv:2401.03038, and **EvalGen**, arXiv:2404.12272 (UIST 2024): synthesize assertions and align them with a few user grades. EvalGen documents *criteria drift*.
- **ExecRubrics**, arXiv:2608.22559 (Findings EMNLP 2026): rubrics as Python, within 1.1–4 points of a GPT-5.5 agentic judge and ~192× faster. **PAJAMA**, arXiv:2607.22561: a committee of programs matches a 13B judge at 47× throughput and sends low-confidence cases to an LLM. **Graph-Structured Rubrics**, arXiv:2608.12097: rubrics compiled into typed evaluation graphs. *Relevance:* compiling works for **single outputs**; none of these addresses 1M-token traces.

## 4. Small judges, probes, cascades, calibration, agreement
- **Small or fine-tuned judges.** Prometheus†, arXiv:2310.08491. Prometheus 2†, arXiv:2405.01535. JudgeLM†, arXiv:2310.17631. **Huang et al. 2025**, arXiv:2403.02839 (Findings ACL 2025): fine-tuned judges behave like *task-specific classifiers*. **MiniCheck**†, arXiv:2404.10774. **PoLL**, arXiv:2404.18796: a panel of small judges beats one large judge at more than 7× lower cost.
- **Probes.** **McKenzie et al. 2025**, arXiv:2506.10805 (NeurIPS 2025): activation probes match medium-size LLM monitors at ~10⁶× less compute and can serve as a first-stage filter. **Constitutional Classifiers++**, arXiv:2601.04603: probes plus a two-stage cascade cut compute 40× in production. This is a tier *below* System One models.
- **Cascades.** **Jung, Brahman, Choi 2025, "Trust or Escalate" (cascaded selective evaluation, CSE)**, arXiv:2407.18370 (ICLR 2025): guarantees >80% human agreement on ~80% of items, with Mistral-7B as the cheap first judge. **Hua et al. 2025**, arXiv:2507.15886: chooses which monitors to run under a cost budget using Neyman–Pearson, more than doubling recall. **Kale et al. 2025**, arXiv:2508.19461 (ICLR 2026): hierarchical-plus-sequential monitors let *weaker* models oversee stronger agents across long transcripts, and escalating flagged cases adds ~15% true-positive rate at 1% false-positive rate. **SHADE-Arena**, arXiv:2506.15740: the best monitor reaches AUC 0.87.
- **Calibration and alignment with few labels.** EvalGen. **alt-test**, arXiv:2501.10970: a test of whether an LLM can replace human annotators. **PPI**†, arXiv:2301.09633. **AutoEval Done Right**, arXiv:2403.07008: up to 50% more effective labeled samples. **Active inference**†, arXiv:2403.03208. **Dorner, Nastl, Hardt 2025**, arXiv:2410.13341 (ICLR 2025): if the judge is no better than the model being evaluated, the most you can save is half the labels.
- **Agreement metrics.** **Thakur et al., "Judging the Judges"**, arXiv:2406.12624 (GEM 2025): percent agreement does not separate judges; the best judges reach κ ≈ 0.79–0.84, against 0.96 between humans. **Guerdan et al. 2025**, arXiv:2503.05965 (NeurIPS 2025): when several ratings are valid, forced-choice validation picks judges up to 31% worse. **No Free Labels**, arXiv:2503.05061. The kappa paradox at low prevalence (Feinstein & Cicchetti 1990)† and Rogan–Gladen prevalence correction (1978)† matter because trace behaviors are rare (≤1%).

## 5. Incremental and streaming evaluation
- **Streaming Content Monitor**, arXiv:2506.09996 (NeurIPS 2025): trained on token-level and response-level labels; F1 > 0.95 after ~18% of the tokens. **Stream Qwen3Guard**, arXiv:2510.14276: a token-level classification head.
- **MemAgent**, arXiv:2507.02259: an overwritable memory over chunks; trained at 8K, it handles 3.5M-token inputs with <5% loss. Also PRInTS, RLM, Kale et al.'s sequential monitors, and Chain-of-Agents†, arXiv:2406.02818.
- Automaton monitors (AgentSpec, Agent-C, ContrAgent) are incremental by construction, keeping O(1) state per formula. Pro2Guard predicts violations before they happen.
- **Podkopaev & Ramdas 2022**, arXiv:2110.06177 (ICLR 2022): confidence sequences give risk-shift alarms whose false-alarm rate stays controlled under continuous monitoring, even with delayed labels.
- **Not found:** an LLM judge that reuses state as a session grows, so each turn costs work proportional to the new part. Also not found: drift alarms that stay valid under continuous monitoring when labels come from a noisy judge.

---

## GAPS (what would matter for 1M-token traces and was not found)
Novelty risk = how likely it is that this is already done or being done in parallel.

**G1. Trace-level guarantees for compositional judges as length grows.** Suppose each span predicate has false-positive rate α. Then "∃ violation" over n spans has false-positive rate ≈ 1−(1−α)ⁿ. With α=10⁻³ and n=10⁴, that is about 0.99995. So compiled or System One judges are *not* length-invariant: errors compound under ∃ and ∀. Kekatos et al.'s 29% benign firing fits this pattern. Missing work:
- calibrate each predicate
- control false discoveries across spans (e-values, or SUPG/BARGAIN-style selection)
- propagate the bounds through LTLf or graph composition
- report bounds on precision and recall for the whole trace *as a function of n*

ContrAgent, AgentSpec and ShieldAgent assume predicates are correct, and CSE and BARGAIN give guarantees per item. **Risk: Low–Med.**

**G2. A reusable index of atomic predicates that answers new behaviors without re-reading traces.** Missing pieces:
- how to choose the predicate vocabulary (a "basis")
- measured *expressive coverage*: the share of new natural-language behaviors that compile to index queries at a target recall
- synthesis of queries from a few labeled traces, EQUI-VOCAL style
- TASTI-style guarantees, plus a fallback to re-reading for whatever is left over

**Risk: Med–High.** TASTI, Rekall, ContrAgent's library and Judgment's own "Evals-as-Indexes" and System One posts all point here. The academic novelty lies in the coverage theory and the guarantees.

**G3. Behavior injection into *real* long trajectories, with a check that injected behaviors look realistic.** Inject behaviors consistent with the trajectory's causal flow. Sweep:
- length
- position (early, middle, final report)
- how scattered the evidence is
- how dense the distractors are
- presence vs. absence

Measure recall and calibration curves for LLM judges, agentic judges and System One judges. Train a detector to tell injected from natural behaviors, to check realism. Existing work covers only parts: Judgment's blog (synthetic, 100 trajectories, no position sweep), BabelJudge (perturbations, no length sweep), AgenTracer (fault injection used for attribution), AgentHorizon (instruction swaps), NoLiMa and BABILong (haystacks that are not agent traces). **Risk: Med.**

**G4. Question locality: which questions are "small"?** Build a taxonomy and predictor that sort questions into: local; conjunctions across several spans; global aggregation (Oolong-like); and *absence* claims ("never verified X"), which require scanning everything. Route each type to code, a System One model or an agent by expected recall. Judgment's System One post admits failure when code cannot locate the evidence. **Risk: Low–Med.**

**G5. Incremental evaluation of growing sessions, with alarms that stay valid under continuous monitoring.** Keep per-question state as the session grows: automaton states, running aggregates, and a learned memory for fuzzy questions. Each turn then costs work proportional to the new part instead of re-reading, which is O(n²) in total. Add confidence sequences with PPI-style correction for drift alarms. The pieces exist; I found nothing that combines them. **Risk: Low–Med.**

Secondary gaps:
- **G6.** Agreement metrics at the level of evidence (agreement on sets of spans, allowing for ambiguity and rare prevalence). **Risk: Low–Med.**
- **G7.** Robustness of compiled judges to spoofed predicates, and Goodhart effects when they become RL rewards. **Risk: Med.**

Caveat: the web-search budget ran out before the search for incremental evaluation and active-learning work from late 2026 was finished, so the "not found" claims for G5 and G6 are the least checked.
