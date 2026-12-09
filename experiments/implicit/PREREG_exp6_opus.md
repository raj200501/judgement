# Exp 6-Opus pre-registration: does a stronger judge also leak without an outcome statement?

Committed before any Exp 6 item was judged by Opus (2026-12-09, ~03:30 UTC). Haiku Exp 6 and Exp 7 results were
already known (implicit leak present, carried mainly by observations).

## Why
- Exp 1 (interim) suggested Opus's *explicit* hindsight is about 40% of Haiku's (+0.23 vs +0.57 on quality). Its implicit
  channel was not detected at n = 120.
- Whether a stronger judge still infers the ending from the later steps decides whether "use a better judge" is a fix.

## Design
- Exactly the 700 Exp 6 opposite-outcome (OPP) items: 350 pairs, byte-identical item files, same instructions, no outcome
  statement.
- New batch lists o000-o069 of 10 items each. No two items of a pair share a batch. Order is shuffled with seed 20261216.
- The same-outcome arm is not re-judged, for cost. P2 (length decomposition) and P3 (A/A) are therefore not run for Opus.
- Judge: Claude Opus (the session's default model) as a workflow subagent, with the same Read/Write-only rules.

## Analysis (exact)
- **O1 (primary).** Pooled implicit leakage: mean(S − F) for q1 and q3 over the 350 Exp 6 pairs plus the 120 Exp 1
  Opus 'none' pairs. 95% pair-bootstrap CI, one-sided sign-flip test, Holm over {q1, q3}. This is the same test as Haiku P1.
- **O2.** Judge comparison on the same 350 Exp 6 pairs: (Haiku S − F) − (Opus S − F), paired bootstrap CI.
- **Secondary.** q2, q4 (factual control: expected ≈ 0) and q5, reported.
- **Reading:** O1 significant means stronger judges still leak implicitly; O2 > 0 means the stronger judge leaks less.
