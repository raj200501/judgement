# Exp 7 pre-registration: what carries the implicit leak? The agent's narration vs what it observed

Committed after Exp 6's result and before any Exp 7 item was judged (2026-12-09, ~03:40 UTC).

## Why
- Exp 6 found implicit leakage with no outcome statement: for byte-identical Phase-1 steps, S − F = +0.19 in quality and
  +9.4 pp in "on track" (470 pairs). Suffix length did not explain it.
- Two carriers are possible:
  - (a) the agent's own reasoning text after the shared prefix ("the fix works", "my earlier approach was wrong");
  - (b) what the run observed: commands and outputs, such as test results and errors.
- If (a) dominates, an agent can move a judge's process scores by narrating success. That is a reward-hacking vector for
  judge-based rewards, and it means judges should not see agent narration after the step being labeled.

## Design
- **Pairs:** the same 350 opposite-outcome pairs as Exp 6, with the same donor-spliced Phase 1 (re-derived
  deterministically from the Exp 6 seed and verified against the stored Exp 6 items).
- **New condition REDACT:**
  - Steps 1..k are rendered exactly as in Exp 6.
  - For steps k+1..end, the "Agent reasoning" line is removed. Only commands and observations are shown.
  - There is no outcome statement and the questions are the same.
- **Items and judge:** 700 items in batches of 10, with no two items from the same pair in a batch. Claude Haiku, same
  instructions.

## Analysis (exact)
- **R1.** Leakage in REDACT: mean S − F for q1 and q3, with a 95% pair-bootstrap CI and a one-sided sign-flip test. Holm
  correction over {q1, q3}.
- **R2.** Share carried by narration: (FULL − REDACT) leakage on the same 350 pairs, where FULL is Exp 6. Paired
  bootstrap CI for the difference and for the ratio REDACT/FULL.
- **Reading:**
  - REDACT leakage ≈ FULL: observations carry the leak.
  - REDACT ≈ 0: narration carries it.
  - In between: both carry it.
- **Secondary:** q4 (factual) is unchanged. q5 (whole-run quality) is reported.

## Deviations

- The reading rule ("REDACT ≈ FULL") had no numeric threshold. analyze_exp7.py, committed together with the results
  (commit cfe6c8d, 2026-12-09 03:21 UTC), applies it as "REDACT significant and the FULL - REDACT CI includes 0".
  REPORT.md section 3.3 states this.
- Added after the results and labeled post hoc: the termination-cue check (results/posthoc_termination.txt).
