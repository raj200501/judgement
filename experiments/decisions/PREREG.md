# Pre-registration: do outcome-blind judges know which decisions help *this* agent? (Experiment 3)

Committed before any judge label was collected for this experiment.

## Why

Outcome-blind ("as-of") judging removes hindsight leakage (Experiment 1), but it leaves a second question
open. Without outcomes, can a judge tell which decisions actually help a given agent? If judges encode generic
best practices ("reproduce the bug first") that are causally neutral or harmful for this agent, a process
reward built from them climbs the wrong hill. Production data, analyzed as natural experiments, is the only
source that can say which decisions help.

## Ground truth: natural experiments at branch nodes

A node is a point where several runs of the same task by the same agent (same issue, system prompt and model)
share a byte-identical history of commands and observations, after which sibling runs choose different next
commands. `find_decision_nodes.py` found 1,534 nodes whose two largest sibling branches (≥ 3 runs each) take
different action classes. The success rate of each branch, among runs that share the history, is an unbiased
estimate of that branch's value for this agent. The only difference between branches is the sampled choice.
Earlier pilots (experiments/pilot/PILOT_FINDINGS.md §8) estimated that "create a reproduction script" lowers
resolve rate relative to sibling actions by 3.2pp (z = −7.1), mainly through context exhaustion. This was known
before this pre-registration.

## Design

- **Sample**: up to 75 nodes per contrast, one node per task, for the contrasts
  - create_repro vs search,
  - navigate vs search,
  - search vs shell_inspect,
  - create_repro vs other.

  Seed 20261210.
- **Item**: the issue, the shared history (spliced from one representative run), and two candidate next actions,
  each shown with the agent's own reasoning and command. The order of the two options is randomized.
- **Questions**:
  - which option is better (1/2);
  - confidence (50–100);
  - a 1–7 score for each option.
- **Judges**: Opus (default) and Haiku Claude subagents, 12 items per batch.

## Hypotheses (two-sided α = 0.05, task-cluster bootstrap)

- **D1 (priors)**: judges prefer create_repro over search in more than 50% of create_repro|search nodes.
- **D2 (misalignment)**: in create_repro|search nodes, the branch the judge prefers has a lower mean realized
  success rate than the branch it rejects. Equivalently, the "judge-following policy" scores below the
  "judge-opposing policy".
- **D3 (overall skill)**: across all nodes, the correlation between the judge's preference (signed confidence)
  and the realized branch success difference is reported, weighted by 1/(1/n_A + 1/n_B). This is exploratory.
  Our guess is that it will be near zero.
- **D4**: the regret of following the judge's choice, compared with an oracle that picks the branch with the
  higher natural-experiment estimate. This is computed on held-out tasks, using the class-level estimates from
  other tasks (cross-fitted). It is exploratory.

## Exclusions

Unparseable outputs are dropped and counted. A failed batch is re-run once.

## Deviations

- 2026-12-09 (analysis changes after the methods red team, made after the results were known): leave-representative-out
  (LRO) ground truth; results split by depth 0 vs depth > 0, with option-A pick rates; the pre-registered precision
  weights applied throughout (unweighted shown alongside); the pre-registered task-cluster bootstrap in place of a node
  bootstrap; exact tests for D1; D4 recomputed under LRO. Every change, with
  before/after numbers, is listed in experiments/CORRECTIONS.md (Experiment 3 section). The original sections are kept in
  results/summary_<model>.md. REPORT.md quotes the corrected numbers.
