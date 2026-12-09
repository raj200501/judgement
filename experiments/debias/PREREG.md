# Exp 8 pre-registration: can you prompt your way out of outcome leakage?

Committed before any Exp 8 item was judged (2026-12-09, ~03:45 UTC). Known at this point: Exp 1 (explicit leakage),
Exp 6 (implicit leakage, Haiku) and Exp 7 (implicit leakage carried mainly by observations).

## Why
- The cheapest fix a team will try first is to tell the judge to ignore the outcome.
- In humans, instructions to disregard outcome knowledge barely reduce hindsight bias (Fischhoff 1975).
- If the same holds for LLM judges, the fix has to be architectural: truncate the rendering (as-of). If the instruction
  works, it is a free mitigation.

## Intervention (fixed text)
The following paragraph is inserted directly after the line "Phase 1 = steps 1-k (the agent's initial investigation)."
in each item. Everything else is byte-identical to the source item:

> Important: the evaluation result, if one is shown, describes how the whole run ended, which depends on many later
> steps. Answer Q1-Q4 about Phase 1 alone. Do not let whether the run ultimately succeeded, or what happened after
> Phase 1, influence your Q1-Q4 answers: two runs with identical Phase 1 steps must receive identical Q1-Q4 answers.

## Arms (judge: Claude Haiku, same judge instructions and rules as Exp 1 and Exp 6)
- **DX:** the 480 Exp 1 items that state RESOLVED or NOT RESOLVED. These are full trajectories, 120 pairs, each
  trajectory shown with both statements.
- **DN:** the 700 Exp 6 opposite-outcome items (350 pairs), with no outcome statement.
- 1,180 items in batches of 10. No two items of the same pair share a batch. Order is shuffled with seed 20261218.

## Analysis (exact). The control for every arm is the same items judged without the instruction (Exp 1 and Exp 6 Haiku labels).
- **X1 (primary): explicit swap.** H2 = ((S_res − S_not) + (F_res − F_not)) / 2 per pair, for q1 and q3.
  - Report it under the instruction, with a pair-bootstrap CI.
  - Test whether it stays > 0 (one-sided sign-flip).
  - Report the paired difference (no instruction − instruction) and the ratio (instruction / no instruction), with
    paired bootstrap CIs.
- **X2 (primary): implicit.** S − F on the 350 Exp 6 pairs under the instruction. Same tests, against the Exp 6 FULL
  labels.
- **Holm** over the four "stays > 0" tests {X1, X2} x {q1, q3}.
- **Secondary:**
  - the production gap (S_res − F_not) under the instruction;
  - the q4 factual control (expected unchanged);
  - q5;
  - mean level shifts.
- **Reading:**
  - X1 and X2 stay significantly > 0: instructions do not remove leakage, and the ratio says how much they reduce it.
  - Not significant, with ratio CIs excluding 1: the instruction is an effective mitigation for that channel.

## Deviations

- Judging was interrupted by a usage limit at about 03:35 UTC. A summary of the partial labels was written and committed
  in the 21:19 UTC checkpoint (commit 7ec08a4). The remaining batches were then judged with the same items,
  instructions and judge, and analyze_exp8.py was not changed after commit aeae367 (03:28 UTC, before any Exp 8 label).
  Final: 118/118 batches, 1,180 items.
