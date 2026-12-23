# How the experiments were chosen

Starting just before the first judge experiments (Exp 1-3) and overlapping them, 18 generator agents, each with its own lens (causal
inference, statistics, safety, RL, economics, a founder's view and others), proposed research directions for the thesis,
54 in all, several backed by pilot analyses on real data. A tournament then grouped them into 24 clusters and scored
each on novelty, impact, feasibility, surprise and rigor, re-running pilots where it could. Its top two picks, immortal
steps and provable nulls, became the report's phantom-driver studies; the hindsight-leakage work already under way
ranked sixth and continued alongside them.

| File | What it is |
|---|---|
| `INDEX.md` | One entry per idea, with its one-liner, projected headline, novelty claim and self-scores |
| `gen_<lens>.json` | The full proposals of each generator |
| `GENERATOR_BRIEF.md`, `TOURNAMENT_BRIEF.md` | The instructions the generators and the tournament judges worked from |
| `tournament_A.json` | The tournament's clusters, scores, top 12, integration plan and notes |
| `tools/` | Helper scripts used to build the index |

Projected numbers in these files are hypotheses written before the experiments, not results.
