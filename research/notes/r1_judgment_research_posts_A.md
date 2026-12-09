# R1-A: Judgment Labs research posts (Evals-as-Indexes, Beyond 1M+ Tokens, System One evals)

Compiled 2026-12-09. Read from the raw page HTML. Figure values were recovered from SVG aria-labels and the pages' chart-data JS, so the per-model numbers below are exact unless marked ≈. One caution: a WebFetch summary of the System One post swapped two cost cells. The values below come from the rendered table.

**How the posts fit together.** Code extracts the evidence for each eval, and a cheap judge (Jev or a small LLM) labels it. The labels are stored as columns in `telemetry.scores`, and a SQL data agent filters on them (evals-as-indexes). When a rubric's evidence is scattered across runs of more than 1M tokens, an Agent-as-a-Judge searches the trajectory with SQL. The Agent-as-a-Judge is also the fallback when the cheap path fails, and the reference used to detect drift. Every layer rests on cheap-judge labels whose error is reported only as raw agreement, never as calibrated error that feeds into downstream conclusions.

---

## 1. Evals-as-Indexes (Nov 4; A. Li, A. Rao)
https://www.judgmentlabs.ai/blogs/evals-as-indexes

**Problem.** The motivating question is "how often has this happened?" asked over billions of trace tokens. A SQL data agent working on raw spans has two options, and both fall short:
- Reading traces one by one fills its context (context rot), and earlier evidence gets compacted away.
- Keyword search (`LIKE`/grep) cannot find latent behaviors such as a policy violation.

Vector search retrieves passages but does not *evaluate* evidence spread across several spans. The authors' analogy is the engineered features in Meta's ads ranking.

**Method.**
- Eval outputs are stored as rows: judge, label, reason, trace_id and supporting span_ids.
- The agent pivots these into columns and filters on them, for example `requested_action='send_email'`, `action_outcome ∈ {not_done, failed, pending_approval, partially_completed}`, `failure_recovery != 'recovered'`. It then reads the supporting spans. Raw-span SQL remains available.
- The design assumes at most one result per eval per trace.
- The index reuses **18 existing online-monitoring evals**, giving **40,482 results**. Code first parses each trace to extract the evidence each eval needs, then **MiniMax M3.1 Flash and Jev** score it. Total cost was about **$60**, which is excluded from the per-search costs.

**Benchmark and ground truth.**
- Data: "perturbed internal traffic", 4K+ long-horizon traces (1B+ tokens) and 50+ questions. Each question has a reference answer, human-reviewed evidence trace IDs and a grading rubric.
- Construction followed an AutoBenchmark-style loop:
  - LLMs role-played PMs, engineers and CTOs to write the questions.
  - A research agent assembled the answers, evidence and rubrics, which humans reviewed.
  - Solver agents of varying strength were used to drop or rewrite vague or multi-answer questions.
  - Adversarial distractors were inserted: near-miss traces such as failures that were later recovered, and misleading follow-up turns.
- Metrics: evidence precision and recall against the reference IDs, rubric-weighted answer quality, and estimated cost, time, SQL calls and input tokens.
- Seven models were each run with and without the index.

**Numbers.** Averaged as the mean of per-model relative changes:

| Metric | Change with the index |
|---|---|
| Answer quality | +22.7% |
| Recall | +54.8% |
| Precision | +43.0% |
| Input tokens | −23.9% |
| Time | −21.4% |
| Cost | −20.8% |
| SQL calls | −11.8% |

Per model, without → with the index:

| Model | Recall (%) | Precision (%) | Cost per search | Notes |
|---|---|---|---|---|
| GPT-6 Astra | 28.2→46.9 | 28.9→39.8 | $7.70→$5.54 | |
| GPT-6 Sol | 19.0→32.5 | 21.5→36.5 | $1.67→$1.26 | |
| Opus 5.5 | 39.0→38.7 | 26.3→28.2 | $2.55→$1.83 | |
| Sonnet 5.5 | 24.6→36.1 | 23.1→35.3 | $0.72→$0.44 | |
| Kimi K3 | 48.2→85.6 | 36.5→52.0 | $0.84→$1.02 | input tokens rose 1.12M→1.74M |
| GLM 5.3 | 33.1→47.2 | 28.0→43.2 | $0.80→$0.45 | |
| DeepSeek Flash | 23.9→43.3 | 22.3→30.3 | $0.186→$0.179 | SQL calls rose 45.6→62.7; time rose 4.4→5.4 min |

Per-model answer quality appears only as a scatter plot. I reconstructed it from the SVG coordinates (≈±0.5 pp), and the reconstruction reproduces the 22.7% mean exactly:

| Model | Answer quality (%) |
|---|---|
| GPT-6 Astra | 80.6→84.0 |
| GPT-6 Sol | 78.2→81.8 |
| Opus 5.5 | 72.0→83.3 |
| Sonnet 5.5 | 67.1→76.5 |
| Kimi K3 | 47.8→65.9 |
| GLM 5.3 | 49.6→63.4 |
| DeepSeek Flash | 47.2→73.0 |

The featured walkthrough is a single Sonnet question:
- Search calls: 50→24
- Reference traces found: 2/9→7/9
- Search time: 8.1→2.3 min
- Input tokens: 4.3M→0.6M
- Answer quality: 71.7%→80.0%

**Stated limitations.**
- The index isn't worth it for small corpora, where the agent can skim everything.
- Unreliable evals hurt: over-firing buries real cases and under-firing hides them.
- Some open models "take eval results at face value", so their recall rose more than their answer quality.
- The authors advise validating evals against hand labels.

**Weak spots and open problems.**
1. *Index quality is never reported.* There is no precision or recall for the 18 cheap-model evals against human labels, and no curve of search quality against index noise. A cheap, decisive experiment would be controlled label-noise injection: flip x% of labels, then measure recall, answer quality and how often each model verifies the supporting spans.
2. *The benchmark may be aligned with the index.* Questions were written "grounded in the agent trace structure", and evidence was gathered by a research agent. The post does not say whether that agent could see the 18 evals, or what share of questions map onto an existing eval. Gains on questions with **no** matching eval, which is the discovery use case, are untested.
3. *The reference set may be incomplete.* The reference IDs come from one agent's search plus human review of what it found, not an exhaustive review of 4K traces. Valid finds outside that set count as false positives. A sampling-based estimate of how complete the reference set is would fix this.
4. *The averages hide heterogeneity.* A mean of relative changes is dominated by models with low baselines:
   - Frontier closed models gained about 3.5 pp of answer quality, while weak open models gained 14–26 pp.
   - Opus's recall did not change, and Kimi got more expensive.
   - There appears to be one run per model, with no confidence intervals or paired tests.
   - Absolute retrieval stays poor: with the index, recall is under 50% for every model except Kimi.
5. *Counting from labels is biased.* Even a perfect filter over noisy labels returns biased prevalence. For example, with true prevalence 2%, sensitivity 0.85 and false-positive rate 0.03, the observed rate is 4.6%. That is 2.3× inflation, and 63% of the flagged traces are false positives. Two further issues:
   - Monitoring evals run at a sampling rate (0–100% in the product), so index counts need inverse-probability weighting.
   - Judge-version changes create artificial trends.
   The post covers none of this.
6. *Granularity.* "At most one result per eval per trace" breaks down for long traces that contain many requests.

---

## 2. Beyond 1M+ Tokens (Nov 17; A. Rao, A. Li)
https://www.judgmentlabs.ai/blogs/evaluating-long-horizon-agents

**Problem.** The authors sort rubrics by where the evidence lives: in a single turn, in nearby turns, or scattered across the run. The scattered kind is what teams most want to catch and the hardest to judge (for example, a final report checked against earlier tool outputs, or a constraint set at the start). A full-context LLM-as-a-Judge has three problems with it:
- It doesn't fit: 20% of platform trajectories exceed 1M tokens, and the largest exceeds 1B.
- Accuracy degrades with length (context rot).
- Cost grows linearly with length.

**Methods compared.**
- **Screen each chunk, then judge.** Chunks overlap and are sized to the screener's context window. Screening repeats until the kept material fits the final judge. Two screeners were tried:
  - *LLM→LLM-as-a-Judge:* an LLM extracts exact quotes of evidence and counter-evidence from each chunk, and the same LLM then judges. When the trajectory fits, this is just a plain LLM-as-a-Judge.
  - *Jev→LLM-as-a-Judge:* Jev (jev-1.13.0, 64K window) labels each chunk relevant, irrelevant or uncertain. The LLM then reads the relevant and uncertain chunks in their original order.
- **Agent-as-a-Judge** (after Zhuge et al.). The harness has these parts:
  - The trajectory is a SQL table `spans`, one row per turn, with full-text search.
  - A stateless "code mode" execution service, plus a key-value store, keeps bulk results out of the agent's context.
  - Metadata (type, turn, parent, tool name) supports pre-filtering, and business context about the judged agent helps with vague rubrics.
  - There is no sandbox: queries run in the database. Vector search is "coming soon".

**Benchmark.**
- Built with the evals-as-indexes synthetic pipeline, from internal traffic of *their own* Agent-as-a-Judge.
- Sonnet 5.5 was the "oracle" that collected the evidence, with human review, and distractors were added.
- 100 trajectories: 20 each at 100K, 500K, 1M, 1.5M and 2M tokens.
- Two "find every instance" rubrics: hallucination (claims the tool outputs don't support) and policy adherence (skipped skill steps).
- Metric: turn-level evidence F1 against the planted failures.
- Failures are dense: 55% of chunks contain one, and there are 120 failures across the twenty 2M-token runs.
- Models: GPT-6 Luna, Haiku 5.5, GLM 5.3 and DeepSeek V4.1, plus Sonnet 5.5 as the oracle (excluded from the averages).

**Numbers.** I recomputed every average from the chart data, and all of them check out.

| Range | Agent-as-a-Judge F1 | LLM-as-a-Judge F1 | Jev→LLM F1 | Agent cost vs LLM |
|---|---|---|---|---|
| Up to 1M | 0.85 | 0.70 | 0.66 | 42% lower |
| Past 1M | 0.21 higher than LLM | — | 0.27 lower than Agent | 62% lower |
| At 2M | 0.80 ($0.49 per eval) | 0.60 ($1.48 per eval) | — | — |

Per-model Agent-as-a-Judge F1, from 100K to 2M:
- DeepSeek: 0.995→0.94.
- Haiku: 0.89→0.73.
- Luna: 0.82→0.74, non-monotonic (0.85, 0.74, 0.81 along the way).
- GLM: 0.96→0.78, dipping to 0.64 at 1M.
- Sonnet (oracle): about 0.98–0.995.

Other results:
- A single LLM call is strong at 100K or below: GLM 0.98, Haiku 0.94, Sonnet 1.00. By 500K every model is at 0.61–0.68.
- The Jev screener kept 77% of chunks with a failure and 36% of clean chunks, so it cut only 29–45% of the trajectory. In 42% of failure pairs, only one half survived screening.
- Jev itself costs $0.042/MTok, yet Jev→LLM cost 70–97% as much as LLM-as-a-Judge at 2M.
- Median cost at 2M, Agent vs LLM: Luna $0.10 vs $0.71; Haiku $0.09 vs $0.39; DeepSeek $0.52 vs $0.80; GLM $1.26 vs $4.03.
- At 100K, the agent costs *more* for Luna ($0.023 vs $0.018) and DeepSeek ($0.14 vs $0.069).

**Stated open questions.**
- Maintaining rubrics: a specific rubric tells the agent when it can stop.
- Semantic or vector search over spans.
- Subagents and decision models inside the harness, for example having the agent fetch both halves of a suspected failure and Jev score them together.
- Checking the environment's state, not just the trajectory.

**Weak spots and open problems.**
1. *The ground truth is synthetic and circular.* Sonnet 5.5 built the evidence and then scores 0.98–0.995 as a judge. The failures were planted in the company's own judge-agent traffic, and how the 2M-token runs were constructed is not disclosed. The planted errors in the worked example are explicit contradictions (3,063 vs 3,036 records; "3 failed" tests), which is exactly what full-text SQL finds. The benchmark may therefore favour the search harness over natural, semantic failures.
2. *Prevalence is unrealistic and there are no clean runs.* With failures in 55% of chunks, F1 says little about false alarms on production traffic, which is mostly clean. For any fixed per-turn false-positive rate, precision collapses as failures get rarer. The claim that Jev "would cut more" when failures are rare is limited by its 36% false-keep rate: at 5% failure density it would still keep about 38% of chunks, and about 90% of those would be clean.
3. *Statistics.*
   - There are 20 runs per length and a single run of each stochastic agent, with no confidence intervals.
   - The curves are non-monotonic (GLM goes 0.96, 0.79, 0.64, 0.82, 0.78). That noise is as large as the claimed widening of the gap past 1M (0.15→0.21).
   - Cost averages are means of medians, and GLM dominates them (57–67% of summed cost up to 1M). Without GLM, the saving up to 1M is about 24%, not 42%.
   - For DeepSeek, Agent-as-a-Judge costs more than LLM-as-a-Judge up to 1M ($0.98 vs $0.78 summed over the three lengths).
   - Medians hide the heavy tails of agent cost, and agent latency isn't reported.
4. *The baselines are confounded.* Each model's context limit and chunk size are not stated, so context rot cannot be separated from chunk-splitting (Sonnet goes from 1.00 at 100K to 0.64 at 500K). The screeners carry no state across chunks (no running ledger of claims, no recursive-LM-style fan-out), so the "local, not global" failure is partly built in.
5. *The metric is ambiguous.* It is unclear how turn-level citation F1 scores four hallucinations that all sit in one span (a412). Real failures that weren't planted count as false positives. And evidence F1 is not the same as trajectory-level verdict accuracy, which is what monitoring and rewards actually consume.
6. *Adversarial robustness is unaddressed.* An agent judge reading untrusted spans can be steered by injected text or misleading self-reports. Once judges become rewards, as the company's thesis intends, policies have an incentive to do exactly that. Nothing here evaluates it.
7. *Narrow scope.* There are two rubrics, one domain and no multi-agent traces, and no benchmark or code is released.

---

## 3. System One evals (Nov 23; S. Polavarapu, A. Li)
https://www.judgmentlabs.ai/blogs/system-one-evals

**Problem.** Teams ask many narrow questions of every trajectory ("was the user frustrated?", "did the agent consider something malicious?"). They need the answers for monitoring, curating RL data and bulk transformations. Frontier LLMs and agents are too slow and costly for this, and small models can't fit the trajectories. But narrow questions usually need only narrow evidence.

**Method.**
1. **The System One model is TypeSafe's Jev.**
   - It takes a state and a typed question and returns a choice, per-option probabilities and a confidence score. It generates no text.
   - Its window is 64K by default; a 262K long-context mode is slower and less accurate.
   - Its reasoning is limited, so compound rubrics are split into separate evals.
   - It is claimed to be calibrated through RLCD ("80% → right 80% of the time").
   - A rubric is eligible if it needs no explanation, is an easy call, and has small evidence.
2. **Preprocessing.** The "Judgment Agent" reads the rubric and explores the project's trajectories. It checks that the evidence is *addressable, bounded and sufficient*, then writes extraction code, tests it on real trajectories and attaches it to the judge. Otherwise the judge stays on Agent-as-a-Judge. The authors recommend checking sufficiency against a reviewer who reads full trajectories, ideally a human.
3. **Routing.** An eval falls back to Agent-as-a-Judge when the script errors or times out, when the evidence exceeds the window, or when Jev's confidence is below 0.5.
4. **Infrastructure.** The code runs in Cloudflare Dynamic Workers:
   - No network access; data is read through a read-only RPC stub to vSQL.
   - A trusted worker injects the tenant scope.
   - Immutable scripts are reused with `.get()`, which cuts Worker creation charges from $2.00 to $0.002 per day for 1,000 runs. The risk is global state leaking between runs.
5. **Maintenance.**
   - A rubric change creates a new judge version.
   - Schema validation sends broken cases to Agent-as-a-Judge.
   - Scheduled backchecks compare a sample against Agent-as-a-Judge and rerun the sufficiency review if agreement drops.

**Experiments.**

*Customer analytics agent, topic classification.* 87 trajectories, the longest about 900K tokens. Labels were human-verified, the evidence was the opening question, and there were no fallbacks (the authors call it the best case).

| Setup (GPT-6 Luna unless noted) | Agreement | Cost per 1k evals | Mean latency |
|---|---|---|---|
| Agent-as-a-Judge, full trajectory | 86.2% (75/87) | $0.74 | 15.0 s |
| LLM-as-a-Judge, full trajectory | 83.8% (62/74; 13 trajectories didn't fit) | $33.70 | 5.7 s |
| LLM, opening question only | 83.9% (73/87) | $0.19 | 1.85 s |
| Jev, opening question only | 86.2% (75/87) | $0.05 | 123 ms |

The production claim is more modest: preprocessing has cut eval cost by "up to 80%" for customers.

*SWE-chat.*
- 256 trajectories, each with at least 100 tool calls and 3 user messages, and no more than 3 per repository. The median trajectory has about 180 tool calls and 117K tokens; the largest is about 757K.
- Six rubrics were kept, each with its extracted evidence:
  - explicit constraint: the first 3 user messages
  - user frustration: all user messages
  - command purpose: the command
  - assistant plan and assistant hedging: the message
  - completion claim: the end-of-turn message
- 1,536 evals in total. Opus 5.5's labels were treated as the gold standard.

| Setup | Agreement | Cost per 1k evals | Median latency |
|---|---|---|---|
| GPT-6 Luna, full trajectory (high effort) | 79.8% | $21.76 | 6.9 s |
| GPT-6 Luna, extracted evidence | 81.4% | $0.11 | 1.7 s |
| Jev 1.13, extracted evidence | 82.5% | $0.04 | 0.15 s |

Preprocessing cut the median input from 117K tokens to under 500. Per rubric (agreement, %):

| Rubric | Jev | Luna, full | Luna, extracted |
|---|---|---|---|
| Explicit constraint | 82 | 73 | 79 |
| Assistant hedging | 86 | 80 | 80 |
| Assistant plan | 85 | 82 | 83 |
| Completion claim | 80 | 79 | 79 |
| Command purpose | 90 | 89 | 93 |
| User frustration | 73 | 75 | 74 |

Most of the saving is preprocessing itself (about 200×); Jev adds roughly 3× on cost and 11× on latency.

**Weak spots and open problems.**
1. *Sufficiency is the crux, and the pipeline cannot verify it.*
   - Neither the code nor Jev can see evidence that wasn't extracted.
   - Jev's confidence measures how concentrated its answer is given the input, so the <0.5 fallback can't catch the main failure mode. The authors concede it can give a "confident answer from an incomplete picture."
   - Sufficiency is judged on a sample, by an LLM agent. With 87 clean audits, the lowest insufficiency rate you can certify is about 3.4% (rule of three); certifying 1% takes about 300.
   - Open needs: automatic insufficiency detection (expand the window and look for label flips; counterfactual evidence ablation) and sequential audit designs.
2. *Rubrics and the go/no-go decision were selected on the evaluation data.*
   - SWE-chat rubrics were kept only if the extracted evidence proved sufficient. The others were dropped, and how many is not reported.
   - The customer sufficiency review appears to use the same 87 trajectories that are then reported.
   - So the results hold only for eligible rubrics. The share of real rubrics that are eligible is never given, and it is the number that drives the business case (a 600× headline vs "up to 80%" in production).
3. *The gold labels are weak.*
   - SWE-chat "accuracy" is agreement with Opus 5.5. It is unclear whether Opus saw the full trajectory or the extracted evidence; if the latter, the preprocessed setups are favoured.
   - Every setup disagrees with Opus about 20% of the time, so the ceiling is unknown.
   - There is no human adjudication, no kappa, no confusion matrices and no base rates. Exact-match scoring is used on ordinal labels (frustration, hedging).
   - SWE-chat ships its own human-validated LLM labels for intent and pushback, which were not used as a cross-check.
4. *Statistics.* 75/87 has a 95% CI of 77–92%, so the four customer setups are statistically indistinguishable. The full-trajectory LLM was scored on a different denominator (74). With 256 evals per rubric, the CI is about ±5 pp, and no paired tests are reported.
5. *Calibration is claimed, not shown.*
   - There is no reliability diagram or ECE on these tasks, and TypeSafe publishes none either.
   - TypeSafe's docs define choice confidence as (p_max − 1/n)/(1 − 1/n). A fixed 0.5 threshold therefore means escalating when p_max < 0.75 for a binary rubric but < 0.58 for a 6-way one. It is never tuned per rubric.
   - There are no risk–coverage curves, and the production fallback rate and its cost are unreported.
6. *Drift checks compare against an imperfect reference.* Backchecks compare two noisy judges, and Agent-as-a-Judge was itself only 86% accurate on the customer test. No sample size, threshold or sequential test is given, and a change in disagreement can't be attributed to either judge.
7. *Many SWE-chat rubrics are span-local.* For command purpose, plan, hedging and completion claim, the evidence is the span itself, so sufficiency is close to automatic. It only matters for the trajectory-level rubrics (constraint, frustration), and frustration is where the full-context model won.

---

## 4. One-hop sources
- **SWE-chat** (Baumann et al., COLM 2026): https://arxiv.org/abs/2604.20779; data at https://huggingface.co/datasets/SALT-NLP/SWE-chat (gated, ODC-BY).
  - About 18K real sessions from 707 repositories, with 229K prompts and 2M+ tool calls, collected from public repos via the Entire.io CLI.
  - LLM labels (intent, pushback, persona, success) were checked against human expert labels.
  - Users push back on about 46% of prompts.
  - It is a natural public testbed for replicating the System One results with human labels.
- **Jev** (TypeSafe): https://typesafe.ai/blog/introducing-system-one-models-and-jev and https://docs.typesafe.ai/confidence.md.
  - $0.042/MTok input, free output, 70–500 ms latency, up to 255 choices.
  - RLCD is not described in any detail, and there is no ECE or reliability evidence.
  - The vendor's own evals use LLM reference answers (the average of GPT-6 Astra and Fable 5.1).
  - The docs say thresholds "depend on your domain".
- **Agent-as-a-Judge** (Zhuge et al., 2024): https://arxiv.org/abs/2410.10934.
  - DevAI benchmark: 55 tasks, 365 requirements.
  - The agent judge reached 84–92% alignment with human consensus, versus 60–84% for an LLM judge; individual humans reached 85–89%.
  - A memory module *hurt* through error propagation, which is relevant to Judgment's key-value-store design.
- **Context Rot** (Chroma, 2025): https://www.trychroma.com/research/context-rot.
  - All 18 models degrade with input length, even on simple tasks, and distractors hurt.
  - Focused (~300-token) prompts beat full (~113K-token) prompts on LongMemEval.
  - The study does not disentangle length from difficulty.
- **AutoBenchmark** (Meta RAM): https://facebookresearch.github.io/RAM/blogs/autobench/.
  - Agent-built benchmarks came out nearly saturated without human specifications.
  - It uses held-out solvers and LLM review to guard against overfitting. Judgment's "AutoBenchmark-style" loop doesn't mention either safeguard.
- **Cited only as motivation:**
  - GDPval: https://arxiv.org/abs/2510.04374
  - METR: https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/ and https://metr.org/blog/2026-05-19-frontier-risk-report/
  - Anthropic's code mode: https://www.anthropic.com/research/code-execution-with-mcp
  - Meta ads: https://engineering.fb.com/2024/11/19/data-infrastructure/sequence-learning-personalized-ads-recommendations/
- None of the three posts links code, data or a released benchmark. I couldn't run a web search to check for a release elsewhere because the search budget was used up.

---

## 5. Open problems ranked by likely value to Judgment
1. **Statistically valid analytics from cheap, noisy labels.**
   - *Gap:* all three posts report raw agreement, then treat the labels as truth for counts, filters, trends and RL curation.
   - *Contribution:* prediction-powered or measurement-error-corrected estimators for prevalence and trends. These combine cheap labels on everything with a small human audit stratified by Jev confidence. They put confidence intervals in the UI and separate real behavior change from judge-version change or judge drift.
   - *Testbed:* SWE-chat plus human labels.
2. **Certifying evidence sufficiency and search coverage.**
   - *Why it matters:* it underpins the 600× cost story and Agent-as-a-Judge recall.
   - *Contribution:*
     - insufficiency detectors that expand the window and look for label flips
     - audit-size planning
     - conformal risk control on the fallback rule, bounding the error rate among evals that aren't escalated
     - coverage certificates for agent search
3. **Trustworthy ground truth and benchmark methodology.**
   - *Gap:* Opus as gold, Sonnet as oracle, dense planted failures, the company's own agent traffic, and samples of 20–87.
   - *Contribution:* an open, human-adjudicated long-horizon judge benchmark. It would have natural failures at realistic prevalence, including clean runs; multiple domains and multi-agent traces; and report verdict accuracy, evidence F1 and false-positive rate with multi-seed CIs. A Dawid–Skene-style latent-truth model across judges would let each judge's error be estimated cheaply.
4. **The cost–accuracy frontier of judge cascades** (Jev → LLM on extracted evidence → Agent → human).
   - *Gap:* thresholds are untuned. Fallback rates and overheads (agent-written code, audits, backchecks) are unreported, and medians hide the tails.
   - *Contribution:* learned deferral with calibrated per-rubric thresholds, full cost accounting, p95 latency and cost, and sequential drift tests that are robust to noise in the reference judge.
5. **Discovery beyond predefined evals, and robustness.**
   - *Gap:* indexes only cover known behaviors, data agents over-trust the labels, and agent judges read untrusted text.
   - *Contribution:* evaluate search on questions that no eval covers, and propose new index columns automatically from recurring searches or clusters. Add stress tests for label noise and for injection into the judge, which are needed before judges become RL rewards.
