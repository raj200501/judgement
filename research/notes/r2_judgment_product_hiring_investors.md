# R2 — Judgment Labs: recent research, product workflow, hiring, investors, roadmap (compiled 2026-12-09)

Scope: three Nov–Dec 2026 blog posts (plus two companion posts), the docs, careers and recruiter listings, funding coverage, and the GitHub repo `JudgmentLabs/judgeval`. Quotes are kept short. Anything marked "unverified" comes from a search snippet or aggregator I could not open.

---

## A. Recent research posts: method, numbers, limits

### A1. "Eval Optimizer: The Right Judge for Every Eval" (Nov 19, 2026; Polavarapu, Ueno, A. Li). https://www.judgmentlabs.ai/blogs/eval-optimizer
- **Method.** The user describes a metric in plain language. A router then sets three things. (1) The rubric: pass/fail definitions plus labeled examples, written by a human. (2) The scope: one turn, several turns, the full trajectory, or the environment (a repo or database). (3) The tier, cheapest first: deterministic code, then a "decision model" (narrow label, small context, no explanation), then LLM-as-a-Judge, then Agent-as-a-Judge.
- The optimizer reads trajectories to find where the evidence sits and writes preprocessing code to extract it. It then runs an "alignment check" against labels, and a human verifies the judge before it goes live. A judge escalates to the next tier when its evidence overflows the context window (e.g., a turn usually under 16K tokens that occasionally runs far past it) or when the cheaper judge returns low confidence. Compute savings come from batching, answering several questions per pass, and reusing setups.
- **Numbers.** "Up to 50×" cheaper for one customer. That customer's trajectories average ~1 MB. Full-trajectory LLM judging cost $0.045–0.075 per judgment; routing plus preprocessing cost ~$0.0016 per eval (30–50×). **The post reports no agreement, F1, sample sizes or datasets.**
- **Stated limits and open problems.** "The rubric stays human-led." Production drift (new questions, longer conversations, changed prompts and tools) can push evidence past a tier's capacity. Generated preprocessing code has to run safely at scale and stay correct as trajectory formats change. General decision models were not trained on production data.
- **Future work.** A deep dive on preprocessing code generation and sandboxed execution. Eval-specific inference that reuses shared work across rubrics and trajectories. Fine-tuning small decision models on a customer's labeled trajectories.

### A2. "TrajectoryStore: Agent data has a new form" (Dec 2; A. Zhang, Govindarasu, A. Li). https://www.judgmentlabs.ai/blogs/trajectorystore
- **Problem.** Agents resend their chat history on every call. OTel stores a copy per span, so storage grows roughly quadratically with the number of calls.
- **Method.** History is split into items (message, tool call, tool result). Each item is content-hashed and stored once. Each LLM call keeps an ordered list of item hashes, which preserves the exact input even after compaction or edits. Fields are stored separately so filters avoid JSON parsing.
- **Data.** One week of Luna traces (Nov 14–21): 1,494 sessions and 79,360 LLM calls.
- **Storage.** Standard OTel 92 GB, deduplicated OTel 2.3 GB, TrajectoryStore 1.5 GB. For all of November: 265 / 7.2 / 4.5 GB. Of 19 GB of chat history, only 0.37 GB was first-time content (~98% resent). The tables imply ~59–61×, not the headline 63×.
- **Search.** A data agent answered 30 questions, twice per setup. Data read: 406 / 70 / 41 GB. SQL time: 806 / 127 / 81 s (~10×).
- **Limits.** One internal agent and 30 questions. Deduplicated OTel is smaller on LLM calls alone. Editing earlier messages hurts provider prompt caching.
- **Next problem (stated).** Multi-agent systems: record "which agent saw what" and how its context was built.
- **Productized as "Conversations".** One conversation is one context window, and each distinct item is stored once per conversation. Conversations can be recorded without tracing (`Trajectory.record`) and come with "Conversation health" checks. https://docs.judgmentlabs.ai/documentation/reference/conversations

### A3. "Scaling agents without scaling harnesses" (Dec 8; Govindarasu, A. Zhang, A. Li). https://www.judgmentlabs.ai/blogs/scaling-agents-without-scaling-harnesses
- **Design.** Four parts. Context: the full run record, which is the only state the model sees. Generator: a model call that returns an *Intention*. Resolver: runs tools and decides whether to continue, wait for a human, sleep, complete or fail. Capabilities: sandboxes, MCP tools, people.
- An agent is defined by three choices: a model, a completion rule and a capability set. Context is checkpointed after every step, so crashed runs resume. Sandboxes start lazily and are snapshotted when idle. The same config runs locally, on Judgment's cloud, or in the customer's cloud. The harness runs Luna (coding agent), Agent Judge, Slack agents and background agents.
- **Luna, Nov 8–Dec 8.** 1,226 PRs opened and 736 merged ("41%" of merges into the main repo). 4,161 sessions. Longest continuous work: 35 h (~5,000 model calls). Longest session span: 26 days. 437 sessions ran over 4 h, mostly waiting on humans. 99.3% of runs completed. Weekly hours went 128 → 365.
- **Gaps.** No limitations section, no baselines, no costs, no PR quality measure. The post does not cover how non-idempotent side effects are handled on replay, and it describes no context compaction.
- **GitHub corroboration.** `luna-jl` authors many judgeval PRs, often re-opening a human's draft (see E).

### A4. Companion posts that define their evidence standard
- **System One evals (Nov 23; Polavarapu, A. Li).** https://www.judgmentlabs.ai/blogs/system-one-evals
  - **Method.** Code extracts "addressable, bounded, sufficient" evidence. The decision model **Jev** (built by TypeSafe, not Judgment) classifies it. The eval falls back to Agent-as-a-Judge when confidence is below 0.5. Preprocessing runs in sandboxed Cloudflare Dynamic Workers.
  - **SWE-chat results** (6 rubrics, 256 trajectories). Agreement: 82.5% for Jev vs 79.8% for GPT-6 Luna reading the full trajectory. Cost: $21.76 → $0.04 per 1k evals (~600×). Latency: 6.9 s → 0.15 s (~47×).
  - **Weak gold labels.** The SWE-chat gold labels came from Opus 5.5, not humans. Only the customer test (87 trajectories, 86.2% agreement) used human-verified labels.
  - **Rubric selection.** Most rubrics tried were dropped because the deciding context fell outside the extracted window.
  - **Admitted risk.** "Sufficiency is hard to guarantee": the model can answer confidently from incomplete evidence. Drift is handled by "scheduled backchecks".
  - **Not proprietary.** LangChain separately benchmarked Jev in LangSmith on Sep 20, 2026 (https://langchain.com/blog/jev-agent-evals-langsmith).
- **"Beyond 1M+ Tokens" (Nov 17; Abi Rao, A. Li).** https://www.judgmentlabs.ai/blogs/evaluating-long-horizon-agents
  - **Scale.** 20% of trajectories on their platform exceed 1M tokens; the largest exceeds 1B.
  - **Test set.** 100 *synthetic* trajectories (100K–2M tokens) and 2 rubrics. Labels came from a Claude Sonnet 5.5 oracle with human review. Metric: evidence F1.
  - **Results.** Agent-as-a-Judge scored 0.85 F1 vs 0.70 for an LLM judge up to 1M tokens. At 2M tokens: 0.80 vs 0.60, at $0.49 vs $1.48.
  - **Stated future work.** Rubric maintenance, semantic search over spans, subagents over trajectory slices, and judges that query world state (e.g., database contents).

**Cross-cutting.** Every post optimizes cost and latency per eval and reports a single agreement or F1 number. None reports confidence intervals or label-noise analysis, and none shows how judge error moves the monitoring metrics customers see. Gold labels are often written by an LLM.

---

## B. Product workflow (docs, Dec 2026)

Full nav: https://docs.judgmentlabs.ai/llms.txt

**1. Ingest.** OTel/OTLP tracing with framework integrations (Claude Agent SDK, OpenAI Agents SDK, LangGraph, Vercel AI, Temporal, MCP). Also "Conversations" without traces, "Trace health" checks on instrumentation quality, and virtual SQL over everything (MCP `sql_query`; results capped at 10,000 rows / 25 MiB per an open PR).

**2. Failure discovery: Issues.** https://docs.judgmentlabs.ai/documentation/issues/overview
- A *detection agent* "reads your recent traces, groups failures by root cause, and reports the ones that keep happening".
- **Inputs.** Errors, tool failures, latency and cost outliers, negative judge labels, and failures visible in agent behavior. Optionally, Runtime-MCP **self-reports**: the production agent calls `report` with a category of `missing_access`, `tool_error`, `tool_missing`, `capability_gap`, `unclear_instructions` or `other` (https://docs.judgmentlabs.ai/documentation/tracing/runtime-mcp).
- **When an Issue opens.** Once a root cause recurs, or immediately if a single trace shows severe harm. Later evidence merges into the existing Issue.
- **Issue fields.** Severity (Critical/High/Medium/Low). Trend (First seen / Ongoing / Regressed). Description / Impact / Consider. Cited evidence traces. Incidents chart.
- **Configuration.** Detection requires custom instructions. It runs on a schedule (daily, interval or cron) or on demand, costs Judgment Units, and posts reports to Slack. Stale Issues auto-close after N days (default 10).
- **Triage advice.** Open at least two evidence traces to confirm they share a cause (https://docs.judgmentlabs.ai/documentation/issues/triage-and-fix).
- **Not documented.** Clustering method, confidence threshold, precision/recall of detection, and how "impact" is ranked.
- **Onboarding.** New projects auto-run Issues and get up to 5 suggested judges (changelog, Oct 2026).

**3. Judges.** https://docs.judgmentlabs.ai/documentation/judges/create-a-judge
- **Types.** Agentic Judge (rubric plus ≥2 choices, reasoning level Lite/Normal/High: "You don't pick a model; the level decides"). Deterministic-condition judges. Python Code judges. External judges (customer feedback: binary, numeric or categorical; one current score per judge and target; no history).
- **Creation.** From a plain-language description via the Judgment Agent, from agent suggestions, by hand, or through MCP `create_judge`.
- **System One setup.** A preprocessing script plus a decision model, falling back to the Agent judge. A background assessment surfaces "System One Judge opportunities" with measured agreement vs the Agent judge and estimated savings. An "optimistic eval" toggle exists, but its mechanism is undocumented.
- **Versions.** Draft → publish; major and minor versions; tests can repin checks to a judge version.

**4. Judge alignment.** https://docs.judgmentlabs.ai/documentation/judges/align-a-judge
- **Reviews.** A reviewer marks each judge call **Agree/Disagree**. On Disagree they pick the correct label and can add a comment. The Alignment tab shows "the current agreement rate" badge, and the Judges list can be sorted by alignment.
- **Rubric fixes.** "Improve rubric" sends the selected reviews to a Judgment Agent chat, which drafts targeted rubric edits for a human to publish. "Create golden dataset" saves the reviewed traces for test suites.
- **Not specified.** The metric (raw agreement vs kappa vs per-class precision and recall), a minimum label count, an acceptance threshold, and sampling guidance for which traces to review. Reviews are of judge calls already made, so they are judge-selected rather than random.
- **Guidance given.** Re-review a fresh batch after each rubric change or traffic shift. The label-a-dataset flow likewise gives no label count or agreement statistics.

**5. Monitoring and alerts.**
- **Online monitoring** (https://docs.judgmentlabs.ai/documentation/judges/monitor-judge-results): per-judge environments, run conditions (duration, cost, error, span name or attribute, with AND/OR), 0–100% sampling, and session scoring triggered after inactivity or N traces. Only traces that arrive after monitoring is enabled get labels.
- **Judge actions** (https://docs.judgmentlabs.ai/documentation/judges/judge-actions):
  - Action groups combine a result condition (Detected/Not detected, a score threshold, or Matched) with environments, a frequency rule ("matched at least N times in last T", default 1 in 1 min) and a cooldown.
  - Actions are email, Slack, add-to-dataset, or run-another-judge (chained, loop-safe). There are no webhooks or PagerDuty.
  - Actions react to one evaluation at a time, and errored evaluations match nothing. Judge actions replaced "automations" in Oct 2026.
- **Aggregates and trends.** These go through **Scheduled Tasks**: saved Judgment Agent prompts (Fast or Deep Research) that run every 15 min to weekly or on a cron and post to Slack. Templates: daily quality review, weekly failure summary, investigate regressions, slow traces, cost review, suggest new judges. **No baselines, thresholds or significance tests are documented**, and trend alerts are whatever the LLM concludes (https://docs.judgmentlabs.ai/documentation/judgment-agent/scheduled-tasks).

**6. Tests and version comparison.**
- **Test suites.** Each case has an input, a test environment, and checks (judge, op, expected). Environments are deterministic seed data plus mocked tools, with no live services and no wall clock. There are no LLM-simulated users. Cases can also run in containers via Harbor (reward 1/0).
- **Running.** `judgeval test run` exits 0, 1 or 2 for CI. `--retry-failures` reruns failures once, and "a case that passes on retry counts as passed" (https://docs.judgmentlabs.ai/documentation/tests/run-a-test-suite).
- **Regression tests** must pass 100%: "A test you can't trust at 100% can't gate a merge."
- **Experiments.** A `--candidate` label runs before and after a change. The guide says to repeat runs before trusting small differences and to pre-set a bar such as "9 of 10 cases across three runs" (https://docs.judgmentlabs.ai/documentation/tests/experiments).
- **Comparison is case-level pass/fail.** MCP `compare_test_suite_runs` compares pass rates. No CIs, significance tests, variance metrics or sample-size guidance.

**7. Improvement loop.** https://docs.judgmentlabs.ai/documentation/issues/improvement-loop
- **Detect** → **Reproduce**: the suite must fail first.
- **Fix**: "Fix with" hands the Issue to Codex, Claude Code, Cursor or Devin.
- **Gate**: CI, with a `Judgment-Issue:` line in the PR.
- **Monitor**: the same judge's label rate on live traffic shows whether the fix held.
- Judgment never sees source code. The MCP server (https://mcp.judgmentlabs.ai, ~90 tools including issues, judges, `review_judge_verdict`, curation runs, test suites, scheduled tasks and dashboards) lets external coding agents drive every step.

---

## C. Hiring (priorities revealed)

**Official careers page** (https://www.judgmentlabs.ai/careers). Two roles, both SF on-site. Headcount ~20–26 (Built In; Simplify lists 26 as of Nov 2026).
1. **MTS, Agents** (https://judgmentlabs.ai/careers/dbd14605-7d13-4a56-8c85-119b09bb0ba3). The company is framed as "infrastructure for continual learning in long-horizon AI agents". The role names these problems:
   - Judgment Agent investigations run by "parallel investigators working across thousands of production traces" (failure modes, tool errors, regressions, drift), with their results merged.
   - A **verification platform**: "hosted simulated environments for stateful evals, trajectory replay, and monitors for unintended behavior changes".
   - Investigation interfaces: "How do you make a thousand-step trajectory legible in minutes?"
   - Swarm UX for supervising many parallel investigations.
   - Trajectories → datasets, judges and regression checks as a single workflow.
   - Claude Code, Codex and OpenCode calling Judgment as a subagent.
   - Qualifications include RL, post-training or ML fundamentals.
2. **MTS, Deployment Engineer** (https://judgmentlabs.ai/careers/d6613cd7-9b73-4ebb-85be-d6aa0584f1ee). A forward-deployed role: embed ABM in customer codebases, turn ambiguous goals into eval strategies, and handle agents that "hallucinate, drift, and break in production". The posting lists "interest in becoming a technical founder".

**Recruiter and aggregator listings (2026, partly expired).**
- **Research Engineer / Applied AI Engineer.** $225K–$400K base, via David Joseph & Co. (https://standout.work/jobs/research-engineer-at-judgment-labs). Scope:
  - Retrieval and search for their agent.
  - "Custom agent-specific harnesses" for analyzing trajectories.
  - A sandboxed environment where an eval agent runs continuously.
  - Turning messy interaction data into reliable eval signals.
  - Post-training and optimization workflows, and "self-improving agent systems".
  - Hiring bars: "Agency", "Depth of thought", "Ownership". The Built In version was removed Oct 21, 2026 (https://builtin.com/job/research-engineer/8599775).
- **Forward Deployed AI Engineer** ($200–400K, expired), **Product Engineer** ("self-learning agents"), and **Applied/Senior Applied Research Engineer**. These come from search snippets only and are unverified.

---

## D. Investors, press, founders

**Round** (https://www.judgmentlabs.ai/blogs/announcing-32m-led-by-lightspeed, May 12, 2026).
- Seed led by Lightspeed. Series A co-led by **Greenoaks and Lightspeed**, with Nova, Valor, Dynamic, Chris Manning, and the founders of DoorDash and Mercor.
- Press copies of the Business Wire release omit Greenoaks and add SV Angel (https://pulse2.com/judgment-labs-closes-32-million-in-seed-and-series-a-funding-to-build-improvement-layer-for-ai-agents/, https://salestechstar.com/price-optimization-revenue-management/judgment-labs-closes-32m-in-seed-and-series-a-funding-to-build-the-continuous-improvement-layer-for-ai-agents/).
- The Information reports a **$175M valuation**, with Lightspeed leading the seed and co-leading the A with Greenoaks (paywalled; seen via search snippet).
- Use of funds: mostly AI researchers and engineers in SF, with a smaller share for forward-deployed engineering.

**Investor theses.** I found **no public "why we invested" post** from Lightspeed or Greenoaks. Lightspeed's profile page has no text and lists partners Guru Chahal and James Alcorn (https://lsvp.com/company/judgment-labs/); greenoaks.com is a stub.
- The only investor statement is from James Alcorn: "Judgment is solving the hardest problem in the agent stack — how do you measure and improve something that thinks, plans, uses tools, and remembers?"
- Alcorn also reviewed the Oct 2025 "Climbing the Hills" essay.

**Founder statements.**
- Shan: "Input-output evals miss so much of where agents go wrong"; teams building deep agents "didn't have tools that understood what their agents were actually doing."
- The release's problem framing: chatbot-era evals assume one input and one output, while agent final answers can look fine and hide earlier faults: wrong search terms, skipped steps, guessing instead of asking a clarifying question, continuing when the agent should stop.
- Customer quote from E3 Group: "see exactly where our agents make mistakes, fix them, and measure the lift."

**Backgrounds** (press). Shan, 22: Stanford NLP under Manning, and earlier Juniper Networks. Li, 23: early research hire at Together AI. Camyre, 23: systems engineer at Datadog. The three have been friends since childhood.

**Talks.** Delta Podcast Ep. 59, "Alex Shan, Judgment Labs CEO" (May 28, 2026, 45 min; https://podwise.ai/dashboard/episodes/8089334). Chapter titles: "Why Existing Tools Fail", "Deep Agent Observability Model", "JudgeEval Open Core Strategy", "Production Grounded Evals", "Rubric Discovery Signals", "Benchmarks That Evolve", "Legal Redlines Case Study / From Edits To Rubrics", "Monitoring First Strategy", "Self Improving Agent Loop", "Deep Context Evals", "Future Data Intelligence". No transcript was accessible.

**Not found.** A TechCrunch article. Founder X posts (X is not fetchable; the archive site backlist.sdan.io is blocked in this session). Any Camyre public statement. A snippet says Andrew Li posted the Judgment Agent launch on Nov 5, 2026 (unverified). The shared web-search budget ran out mid-task.

**Third-party skepticism.**
- FourWeekMBA notes the System One benchmark is company-reported, on 256 SWE-chat sessions and six questions the company chose.
- AgentMarketCap (https://agentmarketcap.ai/blog/2026/07/13/judgment-labs-32m-agent-evaluation-infrastructure) notes there is no comparative evidence that dedicated "judgment infrastructure" reduces production failures vs self-built evals at matched task complexity.

---

## E. GitHub roadmap signals (`JudgmentLabs/judgeval`)

**Issues** (https://github.com/JudgmentLabs/judgeval/issues). 17 open, 10 of them stale July-2025 docs and integration requests.
- Recent, substantive: **#839 (Nov 7, 2026)**: `Evaluation.run` reads only the first page of results and "pairs scores with examples by position". This is a silent score-misattribution bug; the fix PR #837 is still open.
- Other recent issues: #754/#759 (streaming token counts and missing spans for Anthropic and Google) and #778 (an EvalPort/OpenEval adapter proposal).

**PRs** (827 total, 39 open; https://github.com/JudgmentLabs/judgeval/pulls). Themes for Nov–Dec 2026:
- **Verification stack.** A built-in test-suite runner, test environments as files, `@mockable` tools with canned errors, environment inheritance and versioning (open), Harbor plus retries, `test_runs.start(stored_traces=True)`, `Judge.metric()` for trace metrics, and repinning checks to judge versions (open).
- **Cheap judges.** "Function judges" using `jev()`, scaffolded and tested in "Monty" (apparently a sandboxed Python runtime), including function judges that grade conversations.
- **Data model.** Conversation observations with or without traces, external-judge feedback targeting conversations, and deprecation of forked and linked traces.
- **Runtime intervention.** Draft **#841 "live guardrails" v0**. `Guard` checks tool inputs and outputs with a binary judge. In *shadow* mode it runs in the background; in *enforce* mode it blocks within `timeout_s`, with `fail_mode="closed"`.
- **Loop closure.** Linking fix PRs to Issues (open). Eval backfill methods replacing `evaluate_traces`.
- **MCP analytics.** Native MCP call capture and "require injected intent in advertised tool schemas", which appears to inject a field asking the agent *why* it is calling a tool.
- **Authorship.** Many merged PRs are authored by `luna-jl`, their coding agent, often duplicating JJwilkin's drafts.

---

## F. Synthesis for an outside researcher

1. **Their stated research frontier is engineering-first.** The frontier is cheaper and longer-context evaluation: tier routing, System One preprocessing, Agent-as-a-Judge, and a deduplicated trajectory store. Rigor lags: LLM-made gold labels, a handful of rubrics, one agreement number with no CIs.
2. **Alignment, alerting and test comparison lack statistics.** Alignment is a raw agree/disagree badge with no defined metric, label count or reviewer sampling design. Alerts are per-trace counts with a cooldown, or LLM-written trend summaries. Test comparison is case-level pass/fail with a single retry.
3. **Discovery is an LLM agent with undocumented precision.** Root-cause grouping and "rank by impact" are agent judgments, and the company is hiring to scale this into parallel investigator swarms.
4. **Hiring priorities.**
   - Stateful simulated environments, trajectory replay, and monitors for unintended behavior changes.
   - Legibility of thousand-step trajectories.
   - RL and post-training to close the loop.
   - Fine-tuned small decision models.
   - Runtime guardrails.
5. **Open multi-agent problems they name.** Provenance of "which agent saw what", semantic search over spans, and environment-state verification.
