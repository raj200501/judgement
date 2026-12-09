# R5 — Literature review: evaluating long-horizon agent trajectories cheaply and reliably

Compiled 2026-12-09. Scope: work through about Nov 2026.
How citations were checked: entries without a mark were checked this session against the arXiv abstract page or a search result. Entries marked † are cited from memory and were not re-checked, because the shared web-search budget ran out partway through. "(abstract only)" means I saw only the abstract or a search snippet.

## 0. Bottom line

- "An agentic judge beats reading the whole trace" is no longer a novel claim. Five 2026 works say much the same, independently: AJ-Bench, AgentHorizon, the Agent-as-a-Judge survey, Recursive Language Models (RLM), and "coding agents are long-context processors". What Judgment adds is evidence past 1M tokens and a cost comparison, and that evidence comes from the vendor and has no public benchmark.
- Long traces break judges in every setting tested. Examples: TRAIL (best model 11%), Who&When (14% step-level accuracy), and Oolong (aggregation below 50% at 128K).
- The closest prior work to "compile a natural-language behavior into a program over cheap atomic predicates" is ContrAgent (LTLf contracts compiled to automata, used both online and offline). Nearby work: AgentSpec, ShieldAgent, ExecRubrics, PAJAMA, and Graph-Structured Rubrics. Older relatives from databases and video: Rekall, EQUI-VOCAL, TASTI.
- Statistical guarantees exist only per item: CSE for human agreement, and BARGAIN, LOTUS and SUPG for cascades. A 2026 audit (ACTIS) found that many cascade guarantees are unsound in practice. I found no guarantee for a verdict over a whole trace, built up from span-level predicates, that holds as length grows.

---

## 1. Agent-as-a-Judge, long-context degradation, trace benchmarks

**Agent-as-a-Judge: the original paper and its successors**
- **Zhuge et al. 2024, "Agent-as-a-Judge"**, arXiv:2410.10934 (ICML 2025). Introduces DevAI: 55 AI-development tasks with 365 hierarchical requirements. The agentic judge matched human consensus about 90% of the time, against about 70% for an LLM judge. *Relevance:* this is the origin of the method. Its requirement hierarchy is a form of decomposition, but the artifacts it judges are workspaces, not traces of a million tokens or more.
- **You et al. 2026, "Agent-as-a-Judge" (survey)**, arXiv:2611.18067 (abstract only). Organizes the field around four mechanisms: multi-agent collaboration, tools, memory, and planning. Finds that gains from agentic methods are uneven when scores are reproduced, and names cost and reliability as open problems. *Relevance:* the survey does not treat how judges behave as trace length grows.
- **Shi et al. 2026, AJ-Bench**, arXiv:2604.18240 (ACL Findings 2026). 155 tasks and 516 trajectories across search, data systems and GUI. Scores judges on gathering information, verifying state and verifying process. Agentic judges beat LLM judges consistently.
- **Lù et al. 2026, AgentHorizon**, arXiv:2610.11050. 1,373 instruction–trajectory pairs, with trajectories of up to 300 screenshots and actions. Negative examples are made by swapping in instructions for closely related tasks. The best agentic judge (GPT-5.5) reaches 80.9% balanced accuracy, and tool use *hurt* open-weight judges. *Relevance:* the closest public counterpart to Judgment's long-horizon claim. Swapping instructions is a cheap way to get ground truth.
- **Gou et al. 2025, Mind2Web 2**, arXiv:2506.21506. Builds task-specific judge agents from tree-structured rubrics to check answer correctness and source attribution.
- **Judgment Labs blog, "Beyond 1M+ Tokens" (Nov 2026).** 100 synthetic trajectories (20 at each of 100K, 500K, 1M, 1.5M and 2M tokens) with planted failures and distractors, two rubrics, and Sonnet 5.5 as the oracle. Metric is evidence F1. Up to 1M tokens, the agent judge scored 0.85 against 0.70 for the LLM judge. Chunked screening fell to 0.61–0.68 by 500K. The Jev pre-filter kept too much: 77% of chunks containing failures, but also 36% of clean chunks. *Relevance:* this is the target to beat. It is small, comes from the vendor, and does not vary the position of the evidence.

**Trace debugging and failure attribution: evidence that judges fail on long traces**
- **Deshpande et al. 2025, TRAIL**, arXiv:2505.08638. 148 OpenTelemetry traces from GAIA and SWE-bench tasks containing 841 errors, labeled with an error taxonomy. The best model (Gemini-2.5-Pro) scores about 11%, and some traces exceed the context window.
- **Zhang et al. 2025, Who&When**, arXiv:2505.00212 (ICML 2025). Failure logs from 127 multi-agent systems. The best method identifies the responsible agent 53.5% of the time and the failing step only 14.2% of the time.
- **Zhang et al. 2025, AgenTracer**, arXiv:2509.03312. Builds labeled failures with counterfactual replay and programmed fault injection. A *small* 8B attributor beats Gemini-2.5-Pro and Claude-4-Sonnet by up to 18%. *Relevance:* precedent both for injecting faults and for a small specialist beating frontier models.
- **Lù et al. 2025, AgentRewardBench**, arXiv:2504.08942. 1,302 web trajectories labeled by experts. Rule-based checks undercount success, and no single judge is best everywhere.
- **KC 2026, BabelJudge**, arXiv:2606.22329 (abstract only). Defines nine perturbations of trajectories (corrupted arguments, swapped tools, hallucinated calls, missing steps) and a length-bias metric. It does not report a sweep over trace length.
- **Kapoor et al. 2025, Holistic Agent Leaderboard (HAL)**, arXiv:2510.11977. 21,730 rollouts and about 2.5B tokens of logs. Reviewing the logs with LLM help surfaced agents searching for the benchmark itself and misusing credit cards. *Relevance:* shows what trace review at real scale looks like.

**How judges degrade with context length, and long-context benchmarks**
- **Xu et al. 2025, ContextualJudgeBench**, arXiv:2503.15620 (ACL 2025). Judge accuracy falls as context and responses get longer. The best model (o1) reaches 55% consistent accuracy.
- **Chen et al. 2026, LongJudgeBench**, arXiv:2606.01629 (EMNLP 2026). Judges show a large reliability gap on long-form outputs. Rubrics and reference answers help but are not enough.
- **Kumar et al. 2026, "The Anatomy of a Blind Spot"**, arXiv:2610.15938. *What* the judge is shown mattered more than *which* judge (the judges differed 10–17× in price). About 10% of the source carried most of the benefit, and a small entailment graph matched an LLM judge at finding errors. *Relevance:* direct support for a "System One" design in which code extracts the evidence first.
- **Modarressi et al. 2025, NoLiMa**, arXiv:2502.05167 (ICML 2025). Needles that share few words with the question make accuracy drop sharply as context grows. **Yen et al. 2025, HELMET**, arXiv:2410.02694 (ICLR 2025). **RULER**† arXiv:2404.06654, now saturated by frontier models. **BABILong**† arXiv:2406.10149, contexts up to 10M tokens. **Lost in the Middle**† arXiv:2307.03172. **Chroma, "Context Rot"**† (2025 technical report).
- **Bertsch et al. 2025, Oolong**, arXiv:2511.02817. Tasks require analyzing every chunk and then aggregating the results. GPT-5, Claude-Sonnet-4 and Gemini-2.5-Pro all score below 50% at 128K. *Relevance:* a question like "how often does behavior X occur?" is an aggregation task, the hardest kind for judges that read everything.
- **AgentLongBench** arXiv:2601.20730 (abstract only). Builds contexts of 32K to 4M tokens from agent rollouts. Several models fall off sharply past 256K.
- **Scaffolds that read long inputs.** **Zhang, Kraska, Khattab 2025, Recursive Language Models (RLM)**, arXiv:2512.24601: the prompt is stored as a variable in a REPL, and the model calls itself recursively on pieces, working at 10M+ tokens. **Cao et al. 2026**, arXiv:2603.20432: off-the-shelf coding agents working over files beat the published state of the art by 17.3%, and adding retrieval tools did not help consistently. *Relevance:* both independently support Judgment's SQL and code-mode judge, and both weaken any claim that agentic judging is novel.

## 2. Process reward models, step verifiers, trajectory reward models

- **Choudhury 2025, AgentPRM**, arXiv:2502.10325. Process rewards estimated from Monte Carlo rollouts, plus InversePRM, which learns them from demonstrations. 3B models beat GPT-4o on ALFWorld.
- **Xi et al. 2025, AgentPRM (promise and progress)**, arXiv:2511.08325. Scores each step on both promise and progress, with labels from temporal-difference estimation plus GAE. Over 8× more compute-efficient than its baselines.
- **Xia et al. 2025, AgentRM**, arXiv:2502.18407. Explicit reward models beat implicit ones and LLM judges. Best-of-N and beam search add 8.8 points on average across nine tasks.
- **Chae et al. 2025, Web-Shepherd**, arXiv:2505.15277 (NeurIPS 2025). Breaks the instruction into a *checklist* of subgoals and rewards each step against it. With it as the verifier, results are 10.9 points better at about 10× lower cost than using GPT-4o-mini as the verifier. *Relevance:* precedent for checklist decomposition plus a small model.
- **Lee et al. 2025, PRInTS**, arXiv:2511.19314. A generative process reward model for long-horizon information seeking. It *learns to summarize the growing context* so it can still score later steps. *Relevance:* precedent for incremental evaluation.
- **Jain et al. 2025, R2E-Gym**, arXiv:2504.07164 (NeurIPS 2025). Verifiers that run tests and verifiers that don't are complementary. Each plateaus around 42–43% alone; the hybrid reaches 51% on SWE-bench Verified. Verifiers that don't run code latch onto stylistic features.
- **Shum et al. 2026, SWE-RM**, arXiv:2512.21919 (ICLR 2026). A mixture-of-experts reward model with 30B total and 3B active parameters. In test-time scaling it lifts Qwen3-Coder-Flash from 51.6% to 62.0%. Verifiers with equal test-time-scaling scores behaved differently when used for RL. *Relevance:* judges used as rewards can be exploited (gap 5 in the thesis brief).
- **Gandhi et al. 2025, SWE-PRM**, arXiv:2509.02360 (NeurIPS 2025). A process reward model guided by an error taxonomy, used at inference time. Closed-model versions add about 10.6 points; open-model versions often hurt.
- **Han et al. 2026, SWE-TRACE**, arXiv:2604.14820 (abstract only). A rubric-based process reward model, used for RL and for pruning candidate actions at inference.
- **Peng et al. 2025, Agentic Reward Modeling (RewardAgent)**, arXiv:2502.19328. Combines a preference reward model with verifiable correctness checks. *Relevance:* resembles Eval Optimizer's routing between code checks and model judgments.
- **Liu et al. 2026, "Actor, Judge, or Teacher?"**, arXiv:2611.17167. Compares decision models, including JEV, with general LLMs. Asking "did this action help?" separates useful from useless actions better than asking "will the task succeed?". Used as a GRPO teacher, JEV lifts ALFWorld from 72.8% to 82.9% and WebShop from 56.8% to 71.4%. **Hou & Yamada 2026, CogJev**, arXiv:2611.00911: System One models are weak at gathering information and at adapting to feedback, and model rankings depend on how the choice is read out. *Relevance:* the only academic tests of Jev-style models found. Together they show that how the question is phrased and how the answer is read out drive accuracy.
- Background†: Lightman et al. arXiv:2305.20050; GenRM arXiv:2408.15240; ThinkPRM arXiv:2504.16828; SWE-Gym arXiv:2412.21139.

## 3. Runtime verification, temporal logic, and compiling criteria into programs

**Runtime verification for agents**
- **Wang, Poskitt, Sun 2025, AgentSpec**, arXiv:2503.18666 (ICSE 2026). A domain-specific language in which each rule has a trigger, predicates and an enforcement action. Rules generated by an LLM reached 95.6% precision and 71.0% recall on embodied tasks.
- **Chen, Kang, Li 2025, ShieldAgent**, arXiv:2503.22738 (ICML 2025). Turns policy documents into probabilistic rule circuits and checks trajectories with verification plans that run code. Reaches 90.1% recall with 64.7% fewer API calls.
- **Wang et al. 2025, Pro2Guard/ProbGuard**, arXiv:2508.00500 (ASE 2026). Learns a discrete-time Markov chain over symbolic states from traces and predicts whether an unsafe state will be reached, with PAC bounds. Overhead is 5–30 ms.
- **Kamath et al. 2025, Agent-C**, arXiv:2512.23738 (ICLR 2026 workshop). Temporal rules are written in a DSL, translated to first-order logic and checked with an SMT solver during generation; violating actions are backtracked and resampled. τ-bench conformance reaches 100%.
- **Xiao, Liu, Nuzzo 2026, ContrAgent**, arXiv:2609.18128 (abstract only). Records the agent's behavior as a trace of *checkable predicates*. Assume-guarantee contracts in LTLf compile to finite automata. **The same automaton gates actions online and scores recorded traces offline**, and the contract library can be reused across agents. It is competitive with LLM-judge and classifier baselines at orders of magnitude lower latency. *Relevance:* **the closest prior art** to compiling behaviors over atomic predicates.
- **Kekatos et al. 2026**, arXiv:2610.09793. Replays recorded traces from AgentDojo, STAC and R-Judge through the MonPoly temporal-logic monitor. Five generic rules catch about 70% of attacks but also fire on 29.3% of benign runs, because the traces lack approvals and timestamps. One planted line evaded a naive provenance check in 94–99% of runs. The authors propose a 12-field trace schema. *Relevance:* the trace schema limits what can be checked, and predicates can be spoofed.
- **Cohen, Havelund, Omer, Peled, "Monitoring LLM Conversations with First-Order Temporal Logic"** (Springer LNCS, DOI 10.1007/978-3-032-41160-0_28; snippet only). Monitors conversations with first-order past-time logic, tracking entities across turns (the tool is called DejaVuGuard). **AgentLTL** (GitHub, 2026) is a first-order LTL engine for checking traces after a run or before each tool call.
- **Lee et al. 2025, VeriPlan**, arXiv:2502.17898 (CHI 2025). An LLM extracts rules, which are turned into LTL and checked by a model checker, with the user in the loop.

**Translating natural language to temporal logic**
- **Cosler et al. 2023, nl2spec**, arXiv:2303.04864 (CAV 2023). Splits a requirement into sub-translations that the user can edit, which surfaces ambiguity. **Liu et al. 2023, Lang2LTL**, arXiv:2302.11649 (CoRL 2023). **Chen et al. 2023, NL2TL**, arXiv:2305.07766.
- **Wang et al. 2025, ConformalNL2LTL**, arXiv:2504.21022. Uses conformal prediction sets to meet a user-specified translation success rate, and asks for help when the set has more than one answer. *Relevance:* a guarantee at the *compile* step.

**Neurosymbolic queries over video and logs, and database proxy models**
- **Fu et al. 2019, Rekall**, arXiv:1910.02993. Composes spatiotemporal labels from cheap detectors into event queries ("why train what you can code").
- **Zhang et al. 2023, EQUI-VOCAL**, arXiv:2301.00929 (PVLDB 16). Synthesizes compositional queries over scene-graph atoms from a few labels plus actively chosen extra labels. *Relevance:* a template for synthesizing a behavior query from a handful of labeled traces.
- **Huang et al. 2025, LASER**, arXiv:2304.07647 (ICLR 2025). Logical specifications extracted from captions by an LLM serve as weak supervision. **Choi et al. 2024, NSVS-TL**, arXiv:2403.11021 (ECCV 2024). Per-frame vision-language models plus temporal-logic automata, 9–15% better F1 than reasoning with GPT-4. **VQPy**† (MLSys 2024).
- **Kang et al. 2022, TASTI**, arXiv:2009.04540 (SIGMOD 2022). One semantic index reused across queries in place of a proxy model per query. Queries run up to 24× faster, with guarantees in some cases. **SUPG**† (Kang et al., PVLDB 2020): selection with recall or precision guarantees using proxy models.
- **Patel et al. 2025, LOTUS / semantic operators**, arXiv:2407.11418 (PVLDB 18). Cascades from a proxy to an oracle model, with statistical guarantees relative to a gold plan. **Zeighami, Shankar, Parameswaran 2025, BARGAIN**, arXiv:2509.02896: cascades that use adaptive sampling to meet precision, recall or accuracy targets.
- **Marchant et al. 2026, ACTIS**, arXiv:2611.35595. An audit finds state-of-the-art cascade tuners "certified unsound" on up to 90.5% of benchmarks, sometimes missing targets by more than 70 points. ACTIS is sound in 39 of 42 settings and needs up to 5.1× fewer oracle calls. *Relevance:* any guarantee an Eval Optimizer claims needs this kind of audit.

**Compiling natural-language criteria into checklists or programs**
- Atomic decomposition: **FActScore**† arXiv:2305.14251. **Davidsonian Scene Graph**† arXiv:2310.18235 and **TIFA**† arXiv:2303.11897 break a prompt into atomic yes/no questions (with a dependency graph in DSG) that small VQA models answer. This is the closest older analogue of "small questions".
- **Mu et al. 2024, Rule-Based Rewards**, arXiv:2411.01111 (NeurIPS 2024). An LLM grades simple propositions, which are combined into rules and then a reward.
- **Cook et al. 2024, TICK**, arXiv:2410.03608. Generated checklists raise exact agreement with humans from 46.4% to 52.2%. **Viswanathan et al. 2025, RLCF**, arXiv:2507.18624. **Wei et al. 2025, RocketEval**, arXiv:2503.05142 (ICLR 2025): a strong model writes the checklist and Gemma-2-2B grades each item, reaching 0.965 correlation with humans at more than 50× lower cost. **Saad-Falcon et al. 2025, LMUnit**, arXiv:2412.13091 (Findings EMNLP 2025): good query-specific tests are hard to generate, and global tests with learned weights do better.
- **Shankar et al. 2024, SPADE**, arXiv:2401.03038, and **EvalGen**, arXiv:2404.12272 (UIST 2024). Synthesize assertions in code or as LLM calls, pick them using a few user grades, and document *criteria drift*.
- **Dhole, Clarke, Agichtein 2026, ExecRubrics**, arXiv:2608.22559 (Findings EMNLP 2026). Rubrics become Python scoring functions, landing within 1.1–4 points of a GPT-5.5 agentic judge and running about 192× faster. **Huang, Qiu, Sala 2026, PAJAMA**, arXiv:2607.22561: distills a judge into a committee of programs that matches a 13B judge at 47× the throughput and sends low-confidence cases to an LLM. **Chen et al. 2026, Graph-Structured Rubrics**, arXiv:2608.12097: compiles a rubric into a typed evaluation graph with gating and reduction operators. *Relevance:* all three show compiling NL criteria works for **single outputs**; none deals with traces of a million tokens.

## 4. Small judges, probes, cascades, calibration, agreement

- **Small or fine-tuned judges.** Prometheus† arXiv:2310.08491, Prometheus 2† arXiv:2405.01535, JudgeLM† arXiv:2310.17631. **Huang et al. 2025**, arXiv:2403.02839 (Findings ACL 2025): fine-tuned judges behave like *task-specific classifiers* and generalize poorly. **MiniCheck**† arXiv:2404.10774: small grounding checkers at roughly GPT-4 level for far less cost. **Verga et al. 2024, PoLL**, arXiv:2404.18796: a panel of small judges beats one large judge and costs more than 7× less.
- **Probes.** **McKenzie et al. 2025**, arXiv:2506.10805 (NeurIPS 2025): activation probes match medium-size LLM monitors at about 10⁶× less compute and are proposed as a first-stage filter. **Cunningham et al. 2026, Constitutional Classifiers++**, arXiv:2601.04603: linear probes plus a two-stage cascade cut compute 40× in production. *Relevance:* if the judging model's activations (or the agent's) are available, probes form a tier below System One models.
- **Cascades and monitor combination.** **Jung, Brahman, Choi 2025, "Trust or Escalate" (cascaded selective evaluation, CSE)**, arXiv:2407.18370 (ICLR 2025): uses fixed-sequence testing to guarantee agreement with humans, and with Mistral-7B as the cheap judge it guarantees over 80% agreement on about 80% of items. **Hua et al. 2025**, arXiv:2507.15886: chooses which monitors to run and when under a cost budget, using Neyman–Pearson, and more than doubles recall. **Kale et al. 2025**, arXiv:2508.19461 (ICLR 2026): hierarchical-plus-sequential monitor designs let *weaker* monitors oversee stronger agents across long transcripts, and escalating only flagged cases adds about 15% true-positive rate at 1% false-positive rate. **Kutasov et al. 2025, SHADE-Arena**, arXiv:2506.15740: the best monitor reaches AUC 0.87.
- **Calibration and alignment with few labels.** EvalGen (above). **Calderon et al. 2025, alt-test**, arXiv:2501.10970: a statistical test of whether an LLM can replace human annotators. **PPI**† arXiv:2301.09633. **Boyeau et al. 2024, AutoEval Done Right**, arXiv:2403.07008: up to 50% more effective labeled samples. **Active inference**† arXiv:2403.03208. **Dorner, Nastl, Hardt 2025**, arXiv:2410.13341 (ICLR 2025): if the judge is no more accurate than the model being evaluated, debiasing can at most halve the labels needed.
- **Agreement metrics.** **Thakur et al. 2025, "Judging the Judges"**, arXiv:2406.12624 (GEM 2025): percent agreement does not separate judges well; chance-corrected metrics do. The best judges reach κ of about 0.79–0.84, against 0.96 between humans. **Guerdan et al. 2025**, arXiv:2503.05965 (NeurIPS 2025): when several ratings are valid, forced-choice validation picks judges up to 31% worse. **Krumdick et al. 2025, No Free Labels**, arXiv:2503.05061. Classic results: the kappa paradox at low prevalence (Feinstein & Cicchetti 1990)† and Rogan–Gladen prevalence correction (1978)†. *Relevance:* trace behaviors are rare (≤1%), so report sensitivity, specificity and PPV at that prevalence, and correct prevalence estimates for judge error.

## 5. Incremental and streaming evaluation

- **Li et al. 2025, Streaming Content Monitor**, arXiv:2506.09996 (NeurIPS 2025). Trained on both token-level and response-level labels; reaches F1 above 0.95 after seeing about 18% of the tokens. **Stream Qwen3Guard**, arXiv:2510.14276: a token-level classification head for incremental generation.
- **Readers with memory.** **MemAgent** (Yu et al. 2025, arXiv:2507.02259) keeps an overwritable memory over chunks; trained at 8K, it handles 3.5M-token QA with under 5% loss. Also PRInTS (above), Chain-of-Agents† arXiv:2406.02818, RLM, and Kale et al.'s sequential monitors.
- **Automaton monitors.** AgentSpec, Agent-C, ContrAgent and AgentLTL are incremental by construction: an LTLf automaton keeps O(1) state per formula. Pro2Guard predicts violations before they happen.
- **Alarms that stay valid under continuous monitoring.** **Podkopaev & Ramdas 2022**, arXiv:2110.06177 (ICLR 2022): confidence sequences detect harmful risk shifts with false alarms controlled, even when labels arrive late. Howard et al.† arXiv:1810.08240.
- **Not found:** an LLM judge that reuses its state as a session grows, so each new turn costs work proportional to the new part rather than re-reading. Also not found: drift alarms that stay valid under continuous monitoring when the labels come from a noisy judge.

---

## GAPS (what would matter for 1M-token traces and was not found)

Novelty risk = how likely it is that this is already done or being done in parallel (Low, Med or High).

**G1. Trace-level guarantees for compositional judges as length grows.** Suppose each span-level predicate has false-positive rate α. Then a verdict of the form "∃ violation" over n spans has false-positive rate ≈ 1−(1−α)ⁿ. With α=10⁻³ and n=10⁴, that is about 0.99995. So compiled or System One judges are *not* automatically invariant to length, because errors compound under ∃ and ∀. Kekatos et al.'s 29% benign firing fits this pattern. Missing work:
- calibrate each predicate
- control false discoveries across spans (e-values, or SUPG/BARGAIN-style selection)
- propagate the resulting bounds through LTLf or graph composition
- report bounds on precision and recall for the whole trace *as a function of n*

ContrAgent, AgentSpec and ShieldAgent all assume predicates are correct, and CSE, BARGAIN and ACTIS give guarantees per item. **Risk: Low–Med.**

**G2. A reusable index of atomic predicates that answers new behavior questions without re-reading traces.** Missing pieces:
- how to choose the predicate vocabulary (a "basis")
- measured *expressive coverage*: the share of new natural-language behaviors that compile to queries over the index at a target recall
- synthesis of queries from a few labeled traces, in the style of EQUI-VOCAL
- TASTI-style guarantees, with a fallback to re-reading for whatever is left over

Prior work: TASTI, Rekall/EQUI-VOCAL, ContrAgent's reusable library, LOTUS, and Judgment's own "Evals-as-Indexes" and System One posts. **Risk: Med–High.** Judgment's roadmap points straight at this, so the academic novelty lies in the coverage theory and the guarantees.

**G3. Behavior injection into *real* long trajectories, with a check that injected behaviors look realistic.** Inject behaviors consistent with the trajectory's causal flow (not just pasted text). Sweep:
- length
- position (early, middle, the final report)
- how scattered the evidence is
- how dense the distractors are
- whether the behavior is present or absent

Then measure recall and calibration curves for LLM judges, agentic judges and System One judges. Also train a detector to tell injected from natural behaviors, to check realism. Existing work covers only parts of this:
- Judgment's blog: synthetic trajectories, 100 of them, 2 rubrics, no position sweep
- BabelJudge: perturbations but no length sweep reported
- AgenTracer: fault injection, used for attribution
- AgentHorizon: instruction swaps
- NoLiMa and BABILong: haystacks that are not agent traces

**Risk: Med.** The idea is natural, but the realism check and the sweep over position and scattering appear open.

**G4. Question locality: which questions are "small"?** Build a taxonomy and a predictor that sort questions into:
- local, answerable from one span
- conjunctions across several spans
- global aggregation (Oolong-like)
- *absence* claims ("never verified X"), which require scanning everything

Each type would be routed to code, a System One model or an agent according to its expected recall. Judgment's System One post admits failure when code cannot locate the evidence. "Actor, Judge, or Teacher?" and CogJev show that phrasing and readout matter. **Risk: Low–Med.**

**G5. Incremental evaluation of growing sessions, with alarms that stay valid under continuous monitoring.** Keep per-question state as the session grows: automaton states for temporal predicates, running counts for aggregates, and a learned memory (PRInTS or MemAgent style) for fuzzy questions. Then each new turn costs work proportional to the new part instead of re-reading the whole session, which is O(n²) in total. Add drift alarms built from confidence sequences combined with PPI-style correction for judge error. The pieces exist separately; I found nothing that combines them for agent traces. **Risk: Low–Med.**

Secondary gaps:
- **G6.** Agreement metrics at the level of evidence: agreement on *sets of spans*, allowing for ambiguity and very low prevalence. **Risk: Low–Med.**
- **G7.** Robustness of compiled judges to spoofed predicates (one planted line evaded a provenance check in 94–99% of runs), and Goodhart effects once compiled judges become RL rewards (SWE-RM, SWE-TRACE). **Risk: Med.**

Overall caveat: the web-search budget ran out before the search for incremental evaluation and active-learning work from late 2026 was finished. G5 and G6 are therefore the least-checked "not found" claims.
