# R2 — Judgment Labs: recent research, product workflow, hiring, investors, roadmap (compiled 2026-12-09)

Sources: blog posts, docs (full nav at https://docs.judgmentlabs.ai/llms.txt), careers and recruiter listings, funding coverage, and GitHub `JudgmentLabs/judgeval`. "Unverified" means I saw it only in a search snippet. Quotes are kept short.

---

## A. Recent research posts

### A1. Eval Optimizer — https://www.judgmentlabs.ai/blogs/eval-optimizer (Nov 19, 2026; Polavarapu, Ueno, A. Li)
- **Method.** The user describes a metric in plain language. A router sets three things:
  - the **rubric**: written by a human, with labeled examples;
  - the **scope**: one turn, several turns, the full trajectory, or the environment (a repo or database);
  - the **tier**, cheapest first: deterministic code, then a small "decision model", then LLM-as-a-Judge, then Agent-as-a-Judge.

  An agent reads trajectories to find where evidence lives and writes preprocessing code to extract it. The judge is tested against labels (an "alignment check"), and a human verifies it before production. Judges escalate a tier when evidence overflows the context window or the cheap judge has low confidence.
- **Numbers.** "Up to 50×" cheaper for one customer: full-trajectory LLM judging on ~1 MB trajectories cost $0.045–0.075 per judgment, versus ~$0.0016 per eval with routing and preprocessing. **The post reports no agreement, F1, dataset or sample size.**
- **Limits and open problems.**
  - "The rubric stays human-led."
  - Drift (new questions, longer conversations, changed tools) can push evidence past a tier.
  - Generated preprocessing code must run safely and stay correct as formats change.
  - Off-the-shelf decision models were not trained on production data.
- **Future work.** Preprocessing-codegen deep dive, eval-specific inference, and fine-tuning small decision models on a customer's labeled trajectories.

### A2. TrajectoryStore — https://www.judgmentlabs.ai/blogs/trajectorystore (Dec 2; A. Zhang, Govindarasu, A. Li)
- **Method.** OTel copies resent chat history into every span, so storage grows roughly quadratically. TrajectoryStore instead content-hashes items (message, tool call, tool result) and stores each once. Each LLM call keeps an ordered hash list, which preserves the exact input even after compaction or edits.
- **Data.** Luna, Nov 14–21: 1,494 sessions, 79,360 calls.
- **Storage.** OTel 92 GB, deduplicated OTel 2.3 GB, TrajectoryStore 1.5 GB. About 98% of 19 GB of history was resent. The tables imply ~60×, not the headline 63×.
- **Search.** 30 questions, run twice per setup. Data read: 406 / 70 / 41 GB. SQL time: 806 / 127 / 81 s.
- **Limits.** One internal agent and 30 questions. Editing earlier messages hurts provider prompt caching.
- **Next problem.** Multi-agent provenance: "which agent saw what" and how its context was built.
- **Productized as "Conversations".** One context window per conversation, items deduplicated, recordable without tracing (https://docs.judgmentlabs.ai/documentation/reference/conversations).

### A3. Scaling agents without scaling harnesses — https://www.judgmentlabs.ai/blogs/scaling-agents-without-scaling-harnesses (Dec 8; Govindarasu, A. Zhang, A. Li)
- **Design.**
  - **Context:** the full run record, and the only state the model sees.
  - **Generator:** a model call that returns an "Intention".
  - **Resolver:** runs tools and decides whether to continue, wait for a human, sleep, complete or fail.
  - **Capabilities:** sandboxes, MCP tools, people.

  An agent is a model, a completion rule and a capability set. Context is checkpointed every step so crashed runs resume. Sandboxes start lazily and are snapshotted when idle. The same config runs locally, in Judgment's cloud, or in the customer's cloud.
- **Luna (their coding agent), Nov 8–Dec 8.** 1,226 PRs opened, 736 merged. 4,161 sessions. Longest continuous run 35 h (~5,000 calls). 99.3% of runs complete. Weekly hours went from 128 to 365.
- **Gaps.** No limitations section, baselines, cost, PR-quality measure, or handling of non-idempotent side effects.

### A4. Companion posts that set their evidence standard
- **System One evals** — https://www.judgmentlabs.ai/blogs/system-one-evals (Nov 23).
  - **Method.** Code extracts "addressable, bounded, sufficient" evidence, and **Jev** classifies it. Jev is a decision model built by TypeSafe, not Judgment, and LangChain benchmarked it separately (https://langchain.com/blog/jev-agent-evals-langsmith). Below 0.5 confidence the eval falls back to Agent-as-a-Judge.
  - **SWE-chat** (6 rubrics, 256 trajectories). Agreement 82.5% for Jev vs 79.8% for GPT-6 Luna. About 600× cheaper and 47× lower latency. **The gold labels were written by Opus 5.5, not humans.** Most rubrics tried were dropped because the deciding evidence fell outside the extracted window.
  - **Customer test.** 87 human-verified trajectories, 86.2% agreement.
  - **Admitted limits.** "Sufficiency is hard to guarantee": the model can be confidently wrong from incomplete evidence. Drift is handled by "scheduled backchecks".
- **Beyond 1M+ Tokens** — https://www.judgmentlabs.ai/blogs/evaluating-long-horizon-agents (Nov 17; Rao, A. Li).
  - **Scale.** 20% of trajectories on their platform exceed 1M tokens; the largest exceeds 1B.
  - **Test set.** 100 synthetic trajectories and 2 rubrics, labeled by a Sonnet 5.5 oracle with human review.
  - **Results.** Agent-as-a-Judge evidence F1 0.85 vs 0.70 for an LLM judge (≤1M tokens). At 2M tokens: 0.80 vs 0.60 at a third of the cost.
  - **Stated future work.** Rubric maintenance, semantic search over spans, subagents, and judges that check world state.

**Pattern across posts.** They optimize cost and latency per eval and report one agreement or F1 number. There are no confidence intervals and no label-noise analysis, and none shows how judge error moves the metrics customers watch.

---

## B. Product workflow (docs)

1. **Ingest.** OTel tracing with integrations (Claude Agent SDK, OpenAI Agents, LangGraph, Vercel AI, Temporal, MCP), plus Conversations, trace-health checks, and read-only virtual SQL.

2. **Discover failures (Issues)** — https://docs.judgmentlabs.ai/documentation/issues/overview
   - A *detection agent* "reads your recent traces, groups failures by root cause, and reports the ones that keep happening".
   - **Signals:** errors, tool failures, latency and cost outliers, negative judge labels, visibly bad behavior.
   - **Self-reports:** production agents can call a Runtime-MCP `report` tool with a category: `missing_access`, `tool_error`, `tool_missing`, `capability_gap`, `unclear_instructions` (https://docs.judgmentlabs.ai/documentation/tracing/runtime-mcp).
   - **When an Issue opens:** once a root cause recurs, or immediately if severe. Later evidence merges into the existing Issue.
   - **Fields:** severity, trend (First seen / Ongoing / Regressed), Description / Impact / Consider, cited traces, incidents chart.
   - **Running it:** needs custom instructions; runs on a schedule or cron; posts to Slack.
   - **Triage advice:** open at least two evidence traces to confirm they share a cause.
   - **Undocumented:** clustering method, confidence threshold, detection precision, and how impact is ranked.
   - **Onboarding:** new projects automatically get an Issues run and up to 5 suggested judges.

3. **Judges** — https://docs.judgmentlabs.ai/documentation/judges/create-a-judge
   - **Types:** Agentic (rubric plus ≥2 choices; reasoning level Lite/Normal/High — "You don't pick a model"), deterministic conditions, Python code, and external judges for customer feedback (one current score per target, no history).
   - **Creation:** the Judgment Agent drafts judges from a description or suggests them.
   - **System One setup:** surfaced as "opportunities" showing measured agreement with the Agent judge and estimated savings. An "optimistic eval" toggle exists but is undocumented.
   - **Versions:** draft → publish, major and minor.

4. **Alignment** — https://docs.judgmentlabs.ai/documentation/judges/align-a-judge
   - Reviewers mark each judge call **Agree/Disagree**; on Disagree they give the correct label and a comment.
   - The UI shows "the current agreement rate" badge, and judges can be sorted by alignment.
   - "Improve rubric" sends the selected reviews to the Judgment Agent, which drafts edits; a human publishes.
   - "Create golden dataset" turns reviewed traces into test fixtures.
   - **No metric definition** (raw agreement? kappa? per-class?), **no minimum label count, no threshold, no sampling design.** Reviewers see calls the judge already made.
   - Guidance: re-review a fresh batch after rubric changes or traffic shifts.

5. **Monitoring and alerts.**
   - **Online monitoring:** per-judge environments, run conditions (duration, cost, error, span attributes), 0–100% sampling, and session scoring that fires after inactivity or N traces. Only new traces get labels (https://docs.judgmentlabs.ai/documentation/judges/monitor-judge-results).
   - **Judge actions:** fire on one evaluation's result (Detected, a score threshold, or Matched). Each has a frequency rule ("≥N matches in last T", default 1/min) and a cooldown. Actions: email, Slack, add-to-dataset, run-another-judge. No webhooks or PagerDuty. These replaced "automations" in Oct 2026 (https://docs.judgmentlabs.ai/documentation/judges/judge-actions).
   - **Trends and rates:** go through **Scheduled Tasks**, saved Judgment-Agent prompts that run every 15 min to weekly and post to Slack. Templates: daily quality review, weekly failure summary, investigate regressions, suggest new judges.
   - **No baselines, thresholds, or change-detection statistics.** The LLM decides what counts as a trend.

6. **Tests and version comparison.**
   - **Cases:** an input, a deterministic environment (seed data, mocked tools, no wall clock, no simulated users), and checks (judge, op, expected). Cases can also run in containers via Harbor.
   - **Running:** `judgeval test run` gates CI. `--retry-failures` reruns failures once, and a pass on retry counts as a pass.
   - **Regression tests** must pass 100%: "A test you can't trust at 100% can't gate a merge."
   - **Experiments:** compare `--candidate` runs. The docs say to repeat runs and pre-set a bar like "9 of 10 cases across three runs" (https://docs.judgmentlabs.ai/documentation/tests/experiments).
   - `compare_test_suite_runs` compares pass rates. **No CIs, significance tests, variance metrics, or sample-size guidance.**

7. **Improvement loop** — https://docs.judgmentlabs.ai/documentation/issues/improvement-loop
   - **Detect.**
   - **Reproduce:** the suite must fail first.
   - **Fix:** "Fix with" hands the Issue to Codex, Claude Code, Cursor or Devin.
   - **Gate:** CI, with a `Judgment-Issue:` line in the PR.
   - **Monitor:** the judge's live label rate shows whether the fix held.

   The MCP server (https://mcp.judgmentlabs.ai, ~90 tools including `review_judge_verdict`, curation runs, test suites and scheduled tasks) lets external coding agents drive every step.

---

## C. Hiring

**Official careers page** — https://www.judgmentlabs.ai/careers. Two roles, SF on-site; headcount ~20–26.

1. **MTS, Agents** (https://judgmentlabs.ai/careers/dbd14605-7d13-4a56-8c85-119b09bb0ba3). The company is "infrastructure for continual learning in long-horizon AI agents". Problems the posting names:
   - "Parallel investigators working across thousands of production traces" (failure modes, tool errors, regressions, drift), with results merged.
   - A **verification platform**: "hosted simulated environments for stateful evals, trajectory replay, and monitors for unintended behavior changes".
   - "How do you make a thousand-step trajectory legible in minutes?"
   - Swarm UX for supervising many investigations.
   - Trajectories → datasets, judges and regression checks.
   - Coding agents calling Judgment as a subagent.
   - Qualifications include RL, post-training or ML fundamentals.
2. **MTS, Deployment Engineer** (https://judgmentlabs.ai/careers/d6613cd7-9b73-4ebb-85be-d6aa0584f1ee). Forward-deployed: embed agent behavior monitoring in customer codebases, turn ambiguous goals into eval strategies, and fix agents that "hallucinate, drift, and break in production".

**Recruiter listings (2026, partly expired).**
- **Research / Applied AI Engineer**, $225K–$400K (https://standout.work/jobs/research-engineer-at-judgment-labs). Scope:
  - retrieval and search for their agent;
  - "custom agent-specific harnesses" for analyzing trajectories;
  - a sandbox where an eval agent runs continuously;
  - turning noisy interaction data into eval signals;
  - post-training and "self-improving agent systems".
  
  Hiring bars: "Agency", "Depth of thought", "Ownership". The Built In copy was removed Oct 21, 2026.
- Forward-Deployed AI Engineer and Product Engineer ("self-learning agents") — unverified.

---

## D. Investors, press, founders

- **Round** (https://www.judgmentlabs.ai/blogs/announcing-32m-led-by-lightspeed, May 12, 2026).
  - Seed led by Lightspeed. Series A co-led by **Greenoaks and Lightspeed**, with Nova, Valor, Dynamic, Chris Manning, and the DoorDash and Mercor founders.
  - Wire copies omit Greenoaks and add SV Angel (https://pulse2.com/judgment-labs-closes-32-million-in-seed-and-series-a-funding-to-build-improvement-layer-for-ai-agents/).
  - The Information reports a $175M valuation (paywalled; snippet only).
  - Funds go mostly to AI researchers and engineers in SF, and partly to forward-deployed engineering.
- **Investor theses.** No public "why we invested" post was found from Lightspeed (partners Guru Chahal and James Alcorn; https://lsvp.com/company/judgment-labs/) or Greenoaks. The only investor quote is Alcorn's: "solving the hardest problem in the agent stack — how do you measure and improve something that thinks, plans, uses tools, and remembers?" Alcorn also reviewed the Oct 2025 "Climbing the Hills" essay.
- **Founders' framing.**
  - Shan: "Input-output evals miss so much of where agents go wrong."
  - The release says final answers can look fine while faults sit earlier in the trajectory: wrong search terms, skipped steps, guessing instead of asking, not stopping.
  - Customer E3 Group: "see exactly where our agents make mistakes, fix them, and measure the lift."
  - Backgrounds: Shan (22) from Stanford NLP under Manning, also Juniper Networks; Li (23) an early Together AI research hire; Camyre (23) from Datadog systems.
- **Talk.** Delta Podcast Ep. 59 (May 28, 2026; https://podwise.ai/dashboard/episodes/8089334). Chapters include "Rubric Discovery Signals", "Benchmarks That Evolve", "From Edits To Rubrics", "Self Improving Agent Loop", "JudgeEval Open Core Strategy", "Deep Context Evals". No transcript was accessible.
- **Not found.** TechCrunch coverage, founder X posts (X is unfetchable, and the backlist.sdan.io archive is blocked here), and any statement from Camyre. The shared search budget ran out.
- **Skeptics.**
  - FourWeekMBA: the Jev result is company-reported, on six questions the company chose.
  - AgentMarketCap (https://agentmarketcap.ai/blog/2026/07/13/judgment-labs-32m-agent-evaluation-infrastructure): no evidence that dedicated "judgment infrastructure" beats self-built evals at matched task complexity.

---

## E. GitHub roadmap signals — https://github.com/JudgmentLabs/judgeval

- **Issues.** 17 open, 10 of them stale July-2025 requests. **#839 (Nov 7):** `Evaluation.run` reads only the first page of results and "pairs scores with examples by position", which silently misattributes scores; the fix PR #837 is still open. Also streaming token-count bugs (#754, #759).
- **PRs** (827 total, 39 open). Themes for Nov–Dec 2026:
  - **Verification:** test-suite runner, environments as files, `@mockable` tools with canned errors, Harbor with retries, stored-trace runs, `Judge.metric()`, repinning checks to judge versions.
  - **Cheap judges:** "function judges" using `jev()`, tested in "Monty" (apparently a sandboxed Python runtime).
  - **Data:** conversation observations without traces; external feedback on conversations.
  - **Runtime:** draft **#841 live guardrails** — a binary-judge `Guard` that runs in shadow mode or blocks in enforce mode, with a timeout and `fail_mode="closed"`.
  - **Loop closure:** linking fix PRs to Issues.
  - **MCP:** "require injected intent in advertised tool schemas", i.e. asking agents why they call a tool.
  - Many PRs are authored by `luna-jl`, their coding agent.

---

## F. Synthesis

- **Weak validation.** Their frontier is cheap, long-context evaluation, but the validation behind it is thin: LLM-written gold labels, a few rubrics, and point estimates.
- **No statistics in the core workflows.** Alignment is a raw agree/disagree badge. Alerts are per-trace counts or LLM-written trend summaries. Version comparison is case-level pass/fail with one retry.
- **Discovery and impact ranking.** Both are LLM-agent judgments with undocumented precision, and the company is hiring to scale them into investigator swarms.
- **Stated next frontiers.**
  - Stateful simulated environments and trajectory replay.
  - Monitors for unintended behavior changes.
  - Multi-agent provenance.
  - Fine-tuned small decision models.
  - RL and post-training.
  - Runtime guardrails.
