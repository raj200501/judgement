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
