# Judgment Labs — thesis brief (compiled 2026-12-09)

## Company facts
- Judgment Labs (judgmentlabs.ai), SF. Founders: Alex Shan (CEO), Andrew Li (Chief Scientist), Joseph Camyre (CTO).
- Raised $32M (Seed led by Lightspeed; Series A co-led by Greenoaks + Lightspeed; Nova, Valor, Dynamic, Chris Manning,
  founders of DoorDash and Mercor). Announced May 12, 2026. Funds mainly for hiring AI researchers/engineers in SF.
- Open-source SDK `judgeval` (Apache-2.0, ~1.1k stars, v1.15.1 Dec 8 2026): "The Continuous-Improvement Stack for Agents.
  Detect failures, triage root causes, and ship fixes backed by production data." OpenTelemetry tracing, agent judges
  (binary / classification judges; numeric scores), online monitoring, SQL over traces (`Judgeval.sql`), MCP server,
  integrations (OpenAI, Anthropic, Google GenAI, Together, LangGraph, Claude Agent SDK, MCP). Repo topics include grpo/rl.
- Homepage: "Find and fix what your agents get wrong." "Surface recurring failures, search for anything, and test fixes
  offline. Judgment is the monitoring and improvement layer for long-horizon agents." Features: tracing built for
  long-horizon agents; "Discover the issues hiding in production"; "Find any pattern"; Offline Evals ("Catch regressions
  before they ship"); Scheduled Tasks; Automations; "Judge Alignment — Check that your judges detect signals the same way
  you would." Claims 33x cheaper tracing than LangSmith, 6x cheaper than Braintrust. Customers: Fluidstack, Listen Labs,
  Monaco, Atomicwork, Bespoke Labs, Fondo, Zingage, Strala, Roadrunner, Melius...
  Demo examples: "Full refunds issued for partially damaged orders" issue; "Missed Escalation" judge.

## Core thesis (their words, condensed)
- "Production data is the highest-signal source for improving agents." Turning it into improvements "is still mostly
  manual" (reading traces, scanning logs, writing evals, mapping failures back to prompts/tools/retrieval/agent logic).
- "Climbing the Hills That Matter" (Oct 2025, Li & Shan): evals are "the steering wheel". Generic out-of-the-box judges
  "quietly point you at the wrong hill"; static handcrafted rubrics drift as user distributions shift. Learn WHAT to
  optimize from production behavior ("Every correction is a vote"). Agent Behavior Monitoring (ABM) layer with 4 blocks:
  1. Capture agent trajectories from production (permissioned logs: reasoning, actions, env responses, outcomes).
  2. Bucket behavior patterns & failure modes into scenario-aligned buckets (task type, behavior issues, tool stats,
     user satisfaction, end-state outcome) -> cohorts of similar trajectories.
  3. Mine preferences into rubrics (approvals, edits, retries, pairwise comparisons -> "small, stable rubrics with
     operational definitions").
  4. Turn scores into rewards (reliable judges -> reward models for RL / SFT; online scorers detect regressions).
  "Just as post-training makes a model useful, post-building makes an agent reliable." "Evals actually become your moat."
  NOTE: no formalism, no experiments, no treatment of judge reliability, confounding, Goodhart, or validation.
- "A Missing Primitive for AI Agent Improvement" (Jul 2026): LABELS = a judge's assessment of a trace/session; semantic
  tags for recurring patterns. Three kinds: USER behaviors (repeated asks, complaints, escalation requests), AGENT
  behaviors (stopping after one empty search, claiming a failed action succeeded, leaking/editing data it shouldn't),
  ENVIRONMENT behaviors (empty tool results, stale knowledge, schema mismatches, timeouts/rate limits). Labels make traces
  searchable ("behavior-indexed search"); slices -> datasets -> automations (alerts, triage root-cause agents) -> tests.
  Monitoring is manual setup today: create a judge, enable online monitoring with sampling rate 0-100%, session scoring.

## Recent research direction (Nov–Dec 2026 blog posts) — where their head is NOW
1. "Evals-as-Indexes: Searching a Billion Tokens of Agent Data" (Nov 4): labels/evals used as indexes for SQL search by a
   data agent: +23% answer quality, 21% faster, 21% cheaper.
2. "Beyond 1M+ Tokens: New Ways to Evaluate Long-Horizon Agents" (Nov 17): Agent-as-a-Judge beats LLM-as-a-Judge:
   +0.15 evidence F1 up to 1M tokens at 42% lower cost; +0.21 beyond 1M at 62% lower cost.
3. "Not every eval needs a frontier model" (Nov 19): Eval Optimizer — router that picks/sets up/tests a judge (code,
   decision models, or agents) from a description; up to 50x cheaper per eval for one customer.
4. "Long-Horizon Trajectories, Small Questions: Evaluating Agents with System One Models" (Nov 23): small "System One"
   models evaluate & index long-horizon trajectories at ~600x lower cost and 47x lower latency than LLMs reading the full
   trajectory.
5. "TrajectoryStore: Agent data has a new form" (Dec 2): dedup of resent chat history; 63x less data for their coding
   agent's trajectories, 10x faster search.
6. "Scaling agents without scaling harnesses" (Dec 8): one harness runs every Judgment agent incl. "Luna" (their coding
   agent: 736 merged PRs in a month, 35h continuous session).

## Gaps we see (hypotheses to test — not established)
- Their pipeline produces LOTS of cheap, noisy labels; nothing published on the statistical validity of conclusions drawn
  from them (prevalence, trends, drift alerts, "which failure matters"), nor on how judge error propagates.
- "Find the right hill" is asserted, not operationalized: no method to decide which behaviors actually drive user/task
  success (vs. merely co-occurring with hard tasks) — i.e., confounding by task difficulty / scenario.
- Behavior discovery appears manual (judges defined by hand); "Discover the issues hiding in production" is a product claim.
- "Test fixes offline" — no published method for counterfactual/offline estimation of a fix's effect on production.
- Turning judges into rewards (block 4) raises judge exploitability / Goodhart issues they never discuss.
