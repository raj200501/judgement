# Tournament brief (shared by evaluator agents)

Context: /home/user/judgement/research/00_judgment_labs_thesis.md, /home/user/judgement/ideas/GENERATOR_BRIEF.md (incl.
crowded areas & open gaps), /home/user/judgement/experiments/pilot/PILOT_FINDINGS.md, research notes in
/home/user/judgement/research/notes/. Literature search: WebSearch budget is likely exhausted — use the arXiv API
(/home/user/judgement/research/SEARCH_TIPS.md) and WebFetch on arxiv.org/abs/<id>.

Scoring rubric (1-10 each, be harsh; 5 = typical workshop paper, 8 = strong main-conference paper, 10 = field-changing):
- NOVELTY: after searching, how much of the core contribution is genuinely new (method, finding, or framing)?
- IMPACT_FOR_JUDGMENT: would Judgment Labs' founders/research team change their product or research because of it?
  Does it map to a product surface (monitoring, issues, judge alignment, offline tests, automations, TrajectoryStore,
  System One / Eval Optimizer, RL from production)?
- FEASIBILITY_HERE: can we produce a convincing demo in this container (4 CPU, 15GB RAM, no GPU, no money; local data:
  80k SWE-agent trajectories w/ 16+ attempts/task; 18.5k SWE-rebench frontier-model runs w/ 5 runs/task x 36 configs;
  HF datasets; Claude sub-agents as the only LLM, hundreds-to-low-thousands of calls) within ~1-3 days of agent work?
- SURPRISE: is there a plausible headline result that would surprise experts?
- RIGOR: can claims be made statistically/causally sound, with a falsification test?
Output JSON only, to the path given in your task.
