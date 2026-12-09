# Exp 5 pre-registration: do branch-point natural experiments replicate on a different, stronger agent?

Committed before any outcome in this dataset was examined (2026-12-09, ~03:00 UTC). Only the dataset card, the
released `config.toml` and the message schema were read before this file was written.

## Why
Every natural-experiment result so far comes from one agent family: Llama-3.1 SWE-agent (nebius/SWE-agent-trajectories),
mostly the 70B model. The novelty audit (research/notes/novelty_hindsight_exchange_rates.md, C5) lists this as the main
objection. Two parts of C5 were judged new:
- (i) branch-point natural experiments in passive logs as a causal-validity yardstick for judges and rubric items;
- (ii) the empirical *reproduce-first reversal*. At the first action, creating a reproduction script instead of
  searching lowers the resolve rate by -6.6 pp [-9.2, -4.2] (256 depth-0 nodes, Llama SWE-agent). That agent's own
  system prompt tells it to reproduce first.

The audit also asked for documented identification conditions (same model, prompt, temperature and harness) and
exact histories.

## Data
- nebius/SWE-rebench-openhands-trajectories: CC-BY-4.0, not gated. 67,074 runs over 6,306 tasks.
- One agent: Qwen3-Coder-480B-A35B with OpenHands 0.54.
- The released `config.toml` sets `temperature = 0.7` and `top_p = 0.8`.
- Outcome: `resolved` (0/1).

## Parsing
- Each assistant message is one step.
  - **thought** = its text content.
  - **action** = its tool call(s), each written as `name` + arguments JSON with sorted keys and joined in order.
  - **observation** = the text of the tool messages that follow it, up to the next assistant message.
- **Context** = instance_id + hash(system message) + hash(first user message). Runs whose prompts differ are never pooled.

## Action classes (fixed here; mirror the Llama classifier)
| class | rule |
|---|---|
| create_repro | `str_replace_editor` `create` whose path basename matches `repro\|bug\|issue\|test` (case-insensitive) |
| create_other | any other `create` |
| navigate | `str_replace_editor` `view` of a file (its observation is a `cat -n` listing) |
| shell_inspect | `view` of a directory; bash whose first command, after stripping leading `cd ... &&`, is `ls`, `cat`, `head`, `tail`, `pwd`, `tree`, `wc` or `cd` |
| search | bash whose first command is `grep`, `find`, `rg`, `ag` or `git grep` |
| run_tests | bash running `pytest`, `tox`, or `python` with "test" in the command |
| run_python | other `python` commands |
| edit | `str_replace`, `insert` or `undo_edit` |
| think | the `think` tool |
| submit | `finish` |
| other | everything else |

## Branch nodes
- **Primary (exact history).** A node is a depth d (0-11) at which at least 2 runs of one context share a byte-identical
  rendered history: every thought, action and observation before step d.
  - Children are grouped by the class of the next action. This differs from the Llama analysis, which grouped by the
    exact command, because OpenHands `create` arguments contain the whole file body.
  - A node is a decision node when its two largest class branches each hold at least 3 runs.
  - At such a node the next action was chosen by sampling alone, given an identical input. That is the identification
    condition the audit asked for.
- **Secondary (action+observation history, thoughts ignored).** As in the Llama analysis. Reported as a robustness
  check, because differing earlier thoughts are a possible confounder.

## Estimand and tests
- Per node: diff = (success rate of branch X) - (success rate of branch Y).
- Weight: w = 1/(1/n_X + 1/n_Y).
- Estimate: the weighted mean over nodes, with a 95% CI from 10,000 bootstrap resamples clustered by task.

Hypotheses:
- **R1, primary: replication of the reproduce-first reversal.**
  - Test: create_repro minus search at exact-history nodes is < 0. One-sided, alpha 0.05, using the cluster-bootstrap
    upper bound.
  - Power: if fewer than 30 such nodes exist, R1 is reported as **underpowered**, not failed. The secondary definition
    is then reported instead.
- **R2: sign agreement across all contrasts.** For every class contrast with at least 30 nodes in both agents, report
  both estimates and the share with the same sign. No directional prediction.
- **R3: mechanism.** At the same nodes, test whether choosing create_repro raises:
  - the rate of hitting the iteration limit (`exit_status` contains "maximum iteration");
  - the number of steps.
  This is the OpenHands analogue of Llama's context exhaustion (`exit_context`).
- **R4: out-of-sample calibration.**
  - Method: fit joint node-fixed-effects class effects (hindsight_audit.natural_experiments.joint_effects) with
    5-fold cross-fitting by task. Regress held-out node diffs on the predicted contrasts.
  - Prediction: slope > 0. A slope near 1 means the effects are real and transferable within this agent.
- **R5: the naive dashboard vs natural experiments.**
  - Naive estimate: the across-run association between "the run contains class X anywhere" and success, within-task
    demeaned, which is what an analytics dashboard shows.
  - Report its rank correlation with the R2 natural-experiment estimates.

## What would change the story
- **R1 replicates.** "Reproduce first" is causally negative at the first decision for both a weak and a strong agent, even
  though common rubrics and prompts reward it. That is a strong, general warning against instruction-following rubric
  items.
- **R1 reverses.** The causal value of a rubric item is agent-specific. That is the case for validating rubric items on
  each customer's own production data, Judgment's thesis. It is reported as heterogeneity, not as a failure.
