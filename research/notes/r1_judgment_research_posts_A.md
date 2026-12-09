# R1-A: Judgment Labs research posts — Evals-as-Indexes, Beyond 1M+ Tokens, System One evals

Compiled 2026-12-09 from raw page HTML; per-model values recovered from SVG labels and chart-data JS (exact unless marked ≈). A WebFetch summary of the System One post swapped two cost cells; values here come from the rendered table.

**How the posts connect.** Code extracts evidence → a cheap judge (Jev or a small LLM) labels it → labels stored as columns (`telemetry.scores`) → a SQL data agent filters on them ("evals-as-indexes"). For scattered evidence in >1M-token runs, an Agent-as-a-Judge searches the trajectory via SQL; it is also the fallback and drift reference for the cheap path. Every layer rests on cheap-judge labels whose error is reported only as raw agreement, never propagated downstream.

---

## 1. Evals-as-Indexes (Nov 4; A. Li, A. Rao)
https://www.judgmentlabs.ai/blogs/evals-as-indexes

**Problem.** Answering "how often has this happened?" over billions of trace tokens. A SQL data agent on raw spans either reads traces one by one (context rot; earlier evidence compacted away) or keyword-searches (`LIKE`/grep misses latent behaviors like policy violations). Vector search retrieves passages but doesn't *evaluate* multi-span evidence. (Analogy: ads-ranking features.)

**Method.** Eval outputs stored as rows (judge, label, reason, trace_id, supporting span_ids); the agent pivots them to columns and filters (e.g., `requested_action='send_email'`, `action_outcome ∈ {not_done, failed, pending_approval, partially_completed}`, `failure_recovery != 'recovered'`), then reads the supporting spans; raw-span SQL stays available. Assumes ≤1 result per eval per trace. The index reuses **18 online-monitoring evals → 40,482 results**; code first extracts each eval's evidence, then **MiniMax M3.1 Flash + Jev** score it; ≈**$60** total, excluded from per-search costs.

**Benchmark/ground truth.** "Perturbed internal traffic": 4K+ long-horizon traces (1B+ tokens), 50+ questions, each with reference answer, human-reviewed evidence trace IDs, and a grading rubric. AutoBenchmark-style loop: LLMs role-play PMs/engineers/CTOs to write questions; a research agent assembles answers/evidence/rubrics (human-reviewed); solver agents of varying strength filter vague or multi-answer questions; adversarial distractors inserted (near-miss recovered failures, misleading follow-ups). Metrics: evidence precision/recall vs reference IDs, rubric-weighted answer quality, cost, time, SQL calls, tokens; seven models with vs without the index.

**Numbers.** Mean of per-model relative changes: answer quality +22.7%, recall +54.8%, precision +43.0%, tokens −23.9%, time −21.4%, cost −20.8%, SQL calls −11.8%. Per model, recall / precision / cost per search (without→with):
- GPT-6 Astra 28.2→46.9 / 28.9→39.8 / $7.70→$5.54; GPT-6 Sol 19.0→32.5 / 21.5→36.5 / $1.67→$1.26
- Opus 5.5 39.0→38.7 / 26.3→28.2 / $2.55→$1.83; Sonnet 5.5 24.6→36.1 / 23.1→35.3 / $0.72→$0.44
- Kimi K3 48.2→85.6 / 36.5→52.0 / $0.84→$1.02 (tokens up 1.12M→1.74M); GLM 5.3 33.1→47.2 / 28.0→43.2 / $0.80→$0.45
- DeepSeek Flash 23.9→43.3 / 22.3→30.3 / $0.186→$0.179 (SQL calls up 45.6→62.7, time up 4.4→5.4 min)

Per-model answer quality appears only in a scatter plot. I reconstructed it from SVG coordinates (≈±0.5 pp; it reproduces the 22.7% mean exactly): Astra 80.6→84.0, Sol 78.2→81.8, Opus 72.0→83.3, Sonnet 67.1→76.5, Kimi 47.8→65.9, GLM 49.6→63.4, DeepSeek Flash 47.2→73.0. The featured walkthrough is a single Sonnet question: 50→24 calls, 2/9→7/9 reference traces, 8.1→2.3 min, 4.3M→0.6M tokens, 71.7%→80.0%.

**Stated limitations.** Small corpora (agent can skim); unreliable evals (over-firing buries cases, under-firing hides them); some open models "take eval results at face value"; validate evals against hand labels.

**Weak spots / open problems.**
1. *Index quality never reported.* No precision/recall for the 18 cheap-model evals vs humans, and no curve of search quality vs index noise. Cheap, decisive experiment: flip x% of labels; measure recall, answer quality, and how often each model verifies supporting spans.
2. *Benchmark may be aligned with the index.* Questions were "grounded in the agent trace structure" and evidence gathered by a research agent. The post doesn't say whether that agent saw the 18 evals or what share of questions map onto an existing eval. Gains on questions **no** eval covers (the discovery use case) are untested.
3. *Incomplete reference set.* Reference IDs come from one agent's search plus human review of its finds, not exhaustive review of 4K traces, so valid finds outside the set count as false positives. Needs a sampling-based estimate of reference recall.
4. *Averages hide heterogeneity.* Mean-of-ratios is dominated by low baselines: frontier closed models gained ≈3.5 pp answer quality, weak open models 14–26 pp; Opus recall was flat; Kimi got pricier. Apparently one run per model, no CIs or paired tests. Absolute retrieval stays poor: with the index, recall is under 50% for every model except Kimi.
5. *Counting from labels is biased.* Even a perfect filter over noisy labels yields biased prevalence: with true prevalence 2%, sensitivity 0.85, FPR 0.03 → observed 4.6% (2.3× inflation; 63% of flagged traces false). Monitoring evals run at a 0–100% sampling rate, so counts need inverse-probability weighting, and judge-version changes create fake trends. None of this is addressed.
6. *Granularity.* "≤1 result per eval per trace" breaks for long traces with many requests.

---

## 2. Beyond 1M+ Tokens (Nov 17; A. Rao, A. Li)
https://www.judgmentlabs.ai/blogs/evaluating-long-horizon-agents

**Problem.** Evidence may sit in a single turn, in nearby turns, or scattered across the run. The scattered kind (final report vs earlier tool outputs; a constraint set at the start) is what teams most want and the hardest to judge. Full-context LLM-as-a-Judge doesn't fit (20% of platform trajectories exceed 1M tokens; the largest exceeds 1B), suffers context rot, and costs grow linearly.

**Methods.**
- *Screen-then-judge:* overlapping chunks sized to the screener's window, re-screened until the kept text fits.
  - LLM→LLM-as-a-Judge: per-chunk extraction of exact-quote evidence and counter-evidence, then the same LLM judges; a plain LLM-as-a-Judge when the trajectory fits.
  - Jev→LLM-as-a-Judge: jev-1.13.0 (64K window) labels chunks relevant/irrelevant/uncertain; the LLM reads relevant + uncertain chunks in order.
- *Agent-as-a-Judge* (after Zhuge et al.): trajectory exposed as a SQL `spans` table (one row per turn) with full-text search; stateless "code mode" execution plus a key-value store keeps bulk results out of context; metadata pre-filters (type, turn, parent, tool); business context; no sandbox (queries run in the DB); vector search "coming soon".

**Benchmark.** Built with the evals-as-indexes synthetic pipeline from internal traffic of *their own* Agent-as-a-Judge. Sonnet 5.5 was the "oracle" that collected evidence (with human review); distractors added. 100 trajectories (20 each at 100K/500K/1M/1.5M/2M). Two "find every instance" rubrics: hallucination (claims unsupported by tool outputs) and policy adherence (skipped skill steps). Metric: turn-level evidence F1 vs planted failures. Failures are dense: 55% of chunks contain one; 120 failures in the twenty 2M runs. Models: GPT-6 Luna, Haiku 5.5, GLM 5.3, DeepSeek V4.1 (+ Sonnet oracle, excluded from averages).

**Numbers** (I recomputed all averages from the chart data; they check out):
- ≤1M: Agent 0.85 F1 vs LLM 0.70 vs Jev→LLM 0.66, at 42% lower cost than LLM.
- >1M: Agent +0.21 over LLM, +0.27 over Jev→LLM, at 62% lower cost.
- 2M: Agent 0.80 F1 at $0.49/eval vs LLM 0.60 at $1.48.

Per-model Agent F1, 100K→2M: DeepSeek 0.995→0.94; Haiku 0.89→0.73; Luna 0.82→0.74 (non-monotonic: 0.85, 0.74, 0.81); GLM 0.96→0.78 (dips to 0.64 at 1M); Sonnet ≈0.98–0.995. Single-call LLM is strong at ≤100K (GLM 0.98, Haiku 0.94, Sonnet 1.00), then 0.61–0.68 for every model by 500K. The Jev screener kept 77% of failure chunks and 36% of clean chunks (cut only 29–45%), and in 42% of failure pairs kept only one half. Jev costs $0.042/MTok, yet Jev→LLM cost 70–97% of LLM at 2M. Median cost at 2M (Agent vs LLM): Luna $0.10 vs $0.71, Haiku $0.09 vs $0.39, DeepSeek $0.52 vs $0.80, GLM $1.26 vs $4.03. At 100K the agent costs *more* for Luna ($0.023 vs $0.018) and DeepSeek ($0.14 vs $0.069).

**Stated open questions.** Rubric maintenance; semantic/vector search over spans; subagents and decision models inside the harness (agent fetches both halves of a suspected failure, Jev scores the pair); checking environment state, not only the trajectory.

**Weak spots / open problems.**
1. *Synthetic, circular ground truth.* Sonnet built the evidence and then scores 0.98–0.995 as a judge. Failures were planted in their own judge-agent traffic, and how the 2M-token runs were built is undisclosed. The example's planted errors are explicit contradictions (3,063 vs 3,036 records; "3 failed"), exactly what full-text SQL finds, so the benchmark may favor the search harness over natural, semantic failures.
2. *Unrealistic prevalence, no clean runs.* With failures in 55% of chunks, F1 says little about false alarms on mostly-clean production traffic, where precision collapses for any fixed per-turn FPR. The claim that Jev "would cut more" when failures are rare is bounded by its 36% false-keep rate: at 5% density it still keeps ≈38% of chunks, ≈90% of them clean.
3. *Statistics.*
   - n=20 per length, one run of each stochastic agent, no CIs. Non-monotone curves (GLM 0.96, 0.79, 0.64, 0.82, 0.78) show noise as large as the claimed gap widening past 1M (0.15→0.21).
   - Cost averages are means of medians dominated by GLM (57–67% of summed cost ≤1M); without GLM the ≤1M saving is ≈24%, not 42%. Summed over the three ≤1M lengths, DeepSeek's agent costs *more* than LLM ($0.98 vs $0.78).
   - Medians hide heavy agent cost tails; agent latency is unreported.
4. *Confounded baselines.* Per-model context limits and chunk sizes are not given, so context rot can't be separated from chunk-splitting (Sonnet 1.00 at 100K → 0.64 at 500K). Screeners carry no cross-chunk state (no running claim ledger, no recursive-LM fan-out), so the "local, not global" failure is partly by construction.
5. *Metric ambiguity.* Unclear how turn-level citation F1 scores four hallucinations in one span (a412). Real but unplanted failures count as false positives. Evidence F1 ≠ trajectory-level verdict accuracy, which is what monitoring and rewards consume.
6. *Adversarial robustness ignored.* An agent judge reading untrusted spans can be steered by injected text or misleading self-reports. Once judges become rewards (their thesis), policies are incentivized to do exactly that. Untested.
7. Two rubrics, one domain, no multi-agent traces, nothing released.

---

## 3. System One evals (Nov 23; S. Polavarapu, A. Li)
https://www.judgmentlabs.ai/blogs/system-one-evals

**Problem.** Teams ask many narrow questions of every trajectory (frustration? malicious intent?) for monitoring, RL data curation, and bulk transforms. Frontier LLMs and agents are too slow and costly, and small models can't fit the trajectories. But narrow questions usually need narrow evidence.

**Method.**
1. *Model.* TypeSafe's Jev: state + typed question → choice, per-option probabilities, and a confidence score; no text output. 64K default window (262K long-context mode is slower and less accurate). Limited reasoning, so compound rubrics are split. Claimed calibrated via RLCD ("80% → right 80% of the time"). A rubric is eligible if it needs no explanation, is an easy call, and has small evidence.
2. *Preprocessing.* The "Judgment Agent" reads the rubric, explores trajectories, checks the evidence is **addressable, bounded, sufficient**, then writes, tests, and attaches extraction code; otherwise the judge stays on Agent-as-a-Judge. The authors recommend checking sufficiency against a full-trajectory reviewer, ideally human.
3. *Routing.* Script error/timeout, evidence over the window, or Jev confidence <0.5 → Agent-as-a-Judge.
4. *Infrastructure.* Cloudflare Dynamic Workers: no network; read-only RPC to vSQL; tenant scope injected by a trusted worker. `.get()` reuse of immutable scripts cuts Worker creation charges from $2.00 to $0.002/day per 1,000 runs (risk: leaked global state).
5. *Maintenance.* A rubric change creates a new judge version; schema validation routes breakage to Agent-as-a-Judge; scheduled backchecks compare a sample against Agent-as-a-Judge and rerun the sufficiency review if agreement drops.

**Experiments.**
- *Customer analytics agent, topic classification.* 87 trajectories (max ≈900K tokens), human-verified labels, evidence = opening question, no fallbacks ("best case"):
  - Agent-as-a-Judge (GPT-6 Luna): 86.2% (75/87), $0.74/1k evals, 15.0 s mean
  - Full-context LLM: 83.8% (62/74; 13 didn't fit), $33.70/1k, 5.7 s
  - LLM on opening question: 83.9% (73/87), $0.19/1k, 1.85 s
  - Jev: 86.2% (75/87), $0.05/1k, 123 ms

  Production claim: preprocessing cut eval cost "up to 80%".
- *SWE-chat.* 256 trajectories (≥100 tool calls, ≥3 user messages, ≤3 per repo; median ≈180 tool calls / 117K tokens; max ≈757K). Six kept rubrics (evidence): explicit constraint (first 3 user messages), user frustration (all user messages), command purpose (the command), assistant plan and hedging (the message), completion claim (end-of-turn message). 1,536 evals; gold = **Opus 5.5 labels**.
  - Luna on full trajectory (high effort): 79.8%, $21.76/1k, 6.9 s median
  - Luna on extracted evidence: 81.4%, $0.11/1k, 1.7 s
  - Jev 1.13 on extracted evidence: 82.5%, $0.04/1k, 0.15 s

  Median input fell from 117K to <500 tokens. Per rubric (Jev / Luna-full / Luna-extracted): constraint 82/73/79, hedging 86/80/80, plan 85/82/83, completion 80/79/79, command 90/89/93, frustration 73/75/74. Most of the saving comes from preprocessing itself (≈200×); Jev adds ≈3× on cost and ≈11× on latency.

**Weak spots / open problems.**
1. *Sufficiency is the crux, and the pipeline can't verify it.* Neither code nor Jev can see evidence that wasn't extracted. Confidence measures concentration *given the input*, so the <0.5 fallback can't catch the main failure mode; the authors concede a "confident answer from an incomplete picture". Sufficiency is judged by an LLM agent on a sample. With 87 clean audits the best certifiable insufficiency rate is ≈3.4% (rule of three); certifying 1% needs ≈300. Needed: automatic insufficiency detection (window expansion and label-flip tests, counterfactual evidence ablation) and sequential audit designs.
2. *Selection on the evaluation data.* SWE-chat rubrics were kept only if the evidence proved sufficient; how many were dropped is unreported. The customer sufficiency review appears to use the same 87 trajectories it then reports. Results are therefore conditional on eligibility, and the eligible share of real rubrics — the number driving the business case (600× headline vs "up to 80%" in production) — is never given.
3. *Weak gold labels.* SWE-chat "accuracy" is agreement with Opus 5.5. If Opus saw only the extracted evidence, the preprocessed setups are favored; the post doesn't say. Every setup disagrees with Opus ≈20% of the time, so the ceiling is unknown. No human adjudication, kappa, confusion matrices, or base rates; exact-match scoring on ordinal labels (frustration, hedging). SWE-chat's own human-validated intent and pushback labels were not used as a cross-check.
4. *Statistics.* 75/87 has a 95% CI of 77–92%, so the four customer setups are indistinguishable, and the full-context LLM was scored on a different denominator (74). With n=256 per rubric, CIs are ≈±5 pp; no paired tests.
5. *Calibration asserted, not shown.* No reliability diagram or ECE on these tasks, and TypeSafe publishes none either. TypeSafe's docs define choice confidence as (p_max−1/n)/(1−1/n), so a fixed 0.5 threshold escalates when p_max <0.75 for binary rubrics but <0.58 for 6-way ones; it's never tuned per rubric. No risk–coverage curves; the production fallback rate and its cost are unreported.
6. *Drift checks against an imperfect reference.* Backchecks compare two noisy judges (Agent-as-a-Judge was itself 86% on the customer test). No sample size, threshold, or sequential test, and a shift in disagreement can't be attributed to either judge.
7. *Many SWE-chat rubrics are span-local* (the command, the message), so sufficiency is near-automatic; it matters for constraint and frustration, and frustration is where full context won.

---

## 4. One-hop sources
- **SWE-chat** (Baumann et al., COLM 2026) https://arxiv.org/abs/2604.20779 ; https://huggingface.co/datasets/SALT-NLP/SWE-chat (gated, ODC-BY). ≈18K real sessions, 707 repos, 2M+ tool calls (public repos via Entire.io). LLM labels (intent, pushback, persona, success) checked against human experts; users push back on ≈46% of prompts. Natural testbed for replicating System One with human labels.
- **Jev** (TypeSafe) https://typesafe.ai/blog/introducing-system-one-models-and-jev , https://docs.typesafe.ai/confidence.md . $0.042/MTok input, free output, 70–500 ms, ≤255 choices. RLCD undisclosed; no ECE or reliability evidence; vendor evals use LLM references; docs say thresholds "depend on your domain".
- **Agent-as-a-Judge** (Zhuge et al., 2024) https://arxiv.org/abs/2410.10934 . DevAI (55 tasks, 365 requirements): agent judge 84–92% alignment with human consensus vs 60–84% for LLM judge (individual humans 85–89%). Its memory module *hurt* via error propagation, which bears on Judgment's key-value-store harness.
- **Context Rot** (Chroma, 2025) https://www.trychroma.com/research/context-rot . 18 models degrade with length even on simple tasks; focused (~300-token) prompts beat full (~113K) on LongMemEval. Length and difficulty not disentangled.
- **AutoBenchmark** (Meta RAM) https://facebookresearch.github.io/RAM/blogs/autobench/ . Agent-built benchmarks came out near-saturated without human specs; held-out solvers guard against overfitting, a safeguard Judgment doesn't mention.
- Motivational only: GDPval https://arxiv.org/abs/2510.04374 ; METR https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/ ; code mode https://www.anthropic.com/research/code-execution-with-mcp .
- No post links code, data, or a released benchmark (a web search to check elsewhere wasn't possible: budget exhausted).

---

## 5. Open problems, ranked by likely value to Judgment
1. **Valid analytics from cheap, noisy labels.** All three posts report raw agreement, then treat labels as truth for counts, trends, and RL curation. Contribution: prediction-powered or error-corrected prevalence and trend estimators (cheap labels everywhere plus a confidence-stratified human audit) with CIs, separating behavior change from judge-version change or drift.
2. **Certifying evidence sufficiency and search coverage**, which underpins both the 600× story and agent-judge recall. Contribution: window-expansion insufficiency tests, audit-size planning, conformal risk control on the fallback rule, coverage certificates for agent search.
3. **Trustworthy ground truth.** Contribution: an open, human-adjudicated long-horizon benchmark with natural failures at realistic prevalence (including clean runs), multi-agent traces, verdict accuracy, evidence F1, and FPR with CIs, plus Dawid–Skene-style estimation of each judge's error.
4. **Cost–accuracy frontier of judge cascades** (Jev → LLM → Agent → human). Contribution: calibrated per-rubric deferral, full cost accounting (fallbacks, code-writing, audits, backchecks), p95 cost and latency, and drift tests robust to reference-judge noise.
5. **Discovery beyond predefined evals, and robustness.** Contribution: evaluate search on questions no eval covers; auto-propose index columns from recurring searches; stress-test label noise and judge-targeted injection before judges become RL rewards.
