# Idea-generator brief (shared by all ideation agents)

## Goal
Propose research contributions that would make Judgment Labs' founders (Alex Shan, Andrew Li, Joseph Camyre) and
research team say "we need this / we need to hire whoever did this". The contribution must be NOVEL (not already
published or shipped), IMPACTFUL for Judgment Labs' thesis (continuous-improvement layer for long-horizon agents from
production data), and DEMONSTRABLE in this container.

## Read first
- /home/user/judgement/research/00_judgment_labs_thesis.md (thesis, product, recent research posts)
- /home/user/judgement/research/notes/*.md (literature reviews, competitive landscape, datasets/compute) — skim all,
  read the ones closest to your lens carefully.
- /home/user/judgement/experiments/pilot/*.csv and the pilot scripts (a finished pilot on 80k SWE-agent trajectories:
  naive behavior->success associations are inflated ~2-5x vs within-task (instance fixed-effects) estimates; text-based
  scenario buckets & a TF-IDF prognostic difficulty score (AUC 0.63) recover little of the gap). You may build on this
  or ignore it — do NOT anchor on it if your lens suggests something better.

## Hard constraints for the demo
- No money: no paid APIs, no cloud credits, no purchases. Compute = this container: 4 CPU cores, 15GB RAM, no GPU,
  ~60GB disk, Python 3.13 venv at /home/user/venv (pip/uv installs OK), huggingface.co datasets/models downloadable.
- Local data already downloaded: /home/user/data/nebius_swe_agent/*.parquet (80,036 SWE-agent trajectories, 3,591
  task instances, median 16 attempts/instance, outcome label `target`=resolved, Llama-3.1 8B/70B/405B agents);
  derived per-trajectory features at /home/user/data/derived/nebius_features.parquet.
  Other HF datasets (see r8 notes): SWE-rebench leaderboard/openhands trajectories, OpenHands user feedback, TRAIL,
  Who&When, AgentRewardBench, tau/tau2-bench trajectories, SWE-smith trajectories, etc.
- LLM calls: the only LLM available for experiments is Claude itself via sub-agents (expensive but allowed in the
  hundreds-to-low-thousands of calls; each sub-agent can read files and write JSON). Small local models on CPU
  (embedders like bge-small/MiniLM; ~0.5-1.5B LMs via llama.cpp, slow) are fine. Design experiments accordingly.
- Must be finishable to a convincing level in ~1-3 days of agent work.

## Output (write JSON to the path given in your task; a list of exactly 3 idea objects)
Each idea object:
{
 "title": short, memorable,
 "one_liner": the claim in one sentence,
 "pitch": 1 paragraph — the problem Judgment Labs has (or will have), why it matters to them, what we'd show,
 "judgment_alignment": which of their posts/product features/thesis blocks it advances and HOW (be specific),
 "novelty": what is new; "closest_prior_work": list of {"ref": "...", "delta": "how ours differs"},
 "method": concrete technical approach (algorithms, estimators, models, guarantees),
 "experiment_plan": concrete steps with datasets, sample sizes, LLM-call budget, CPU feasibility, metrics, baselines,
 "headline_result_if_it_works": the single chart/number that would make the founders sit up,
 "falsification": what result would kill the idea,
 "risks": main risks (novelty, feasibility, validity),
 "self_scores": {"novelty":1-10, "impact_for_judgment":1-10, "feasibility_here":1-10}
}
Be concrete and critical. Prefer ideas with a surprising empirical finding + a principled method + an open-source
artifact. Avoid generic "build a dashboard" ideas. Avoid ideas that need GPUs, paid APIs, or human annotators.

## Already-crowded areas (from our literature reviews — do NOT propose these as the core novelty)
- PPI-style correction of judge error for a single mean, incl. multi-fidelity cascades (MultiPPI, ICLR 2026; Active
  MultiPPI), anytime-valid/e-value PPI (Kilian et al. NeurIPS 2025; prediction-powered e-values ICML 2025; PPRM ICML
  2026), one-level clustered PPI++ (Oct 2026), "Who Drifted" (2606.15474: cheap judge everywhere + sampled strong judge +
  human anchors to separate product drift from judge drift). Per-item judge guarantees: Trust-or-Escalate/CSE, BARGAIN,
  LOTUS, SUPG; ACTIS (2611.35595) shows cascade tuners often unsound.
- Task-difficulty confounding in agent failure analysis is DOCUMENTED on benchmarks: 2610.05572 (difficulty-only oracle
  pooled AUROC 0.945; failure monitors ~0.51 within-task), 2604.02547 ("failed runs are longer" reverses within task),
  2602.19008 (repeated runs, one predefined behavior). Our pilot replicates this; it is not by itself novel.
- Single-trace failure attribution (Who&When, A2P, AgenTracer, ECHO, GraphTracer, AgentRx); Causal Agent Replay
  (2606.08275: do()-intervention + re-execution for one failed run). Replay validity is poor when actions change
  (2608.08239: only 3% of replayed states remain valid).
- FDR-controlled behavior discovery on QUERYABLE models: DISCO (2611.27104). HypotheSAEs (holdout + Bonferroni).
- Compiling behaviors into temporal-logic contracts over atomic predicates: ContrAgent (2609.18128), AgentSpec,
  ShieldAgent, PAJAMA (2607.22561). Agent-as-a-judge beating LLM-as-judge on long traces: AJ-Bench, AgentHorizon, RLMs.
- Rubrics-as-rewards (RaR, RLCF, Rubric Anchors, OnlineRubrics) and rubric hacking (2605.12474, 2606.04923); strict
  3-judge ensembles still accept 55% of bad answers (2607.05904). Offline->online agreement audits (2609.25408).
- Clustering-based issue discovery is commoditized (Braintrust Topics, LangSmith Insights/Engine, Arize Signal, Docent,
  Galileo Signals, Raindrop). Cheap "System One" judges are commoditized (TypeSafe Jev integrated by many vendors).

## Weak spots in Judgment's own published research (from r1/r2)
Gold labels are LLM-made (Opus/Sonnet 5.5), not human; judge scored against labels from its own family (0.98-0.995);
87-trajectory test can't separate setups (CI overlap); no CIs anywhere; injected failures at 55% of chunks, no clean runs;
evals-as-indexes gains concentrated in weak models, recall <50%; "judge alignment" = bare agreement-rate badge; version
comparison = pass/fail with one retry; alerts have no error control; 20% of their traces exceed 1M tokens.

## Strongest open gaps reported (candidate directions, not exhaustive)
Causal graphs among behavior labels across sessions (low scoop risk); difficulty-adjusted behavior effects in production
WITH judge-label noise (medium); scenario buckets as adjustment sets + warning that Judgment's buckets include
post-treatment variables ("user satisfaction", "end-state outcome") (low-med); offline estimation of a fix's effect
(medium); gaming of behavior-label rewards in long-horizon RL (med-high); hierarchical multi-level labels (span/trace/
session) (med-low); FWER/FDR-controlled alerting across many behavior x slice alarms with a shared label budget (med);
judge-error drift tests (med); trace-level guarantees as length grows (FP compounding) (low-med); question-locality
routing theory for System One (low-med); incremental evaluation of growing sessions (low-med); "hindsight/outcome bias":
judges label behaviors differently when the trace reveals failure, inflating behavior-failure associations.
Pilot (experiments/pilot/PILOT_FINDINGS.md) adds: natural experiments at sampling branch points give calibrated causal
estimates (held-out slope 0.82) where dashboard-style associations fail (slope 0.09).
