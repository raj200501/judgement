# Exp 6 pre-registration: a powered test of implicit hindsight, with same-outcome twins as an A/A placebo

Committed before any Exp 6 item was judged (2026-12-09, ~03:35 UTC).

## Why
- Exp 1 left the implicit channel unresolved. With no outcome statement, does a judge's label of byte-identical early steps
  depend on how the run continued?
  - Haiku: q1 +0.108 (p=0.20), q3 on-track +0.108 (p=0.025 raw, Holm 0.10).
  - The methods red team (research/notes/redteam_methods.md 1.1) estimated that about 480 pairs are needed; Exp 1 had 120.
- The novelty audit (research/notes/novelty_hindsight_exchange_rates.md, "How to sharpen" 1-2) and the interpretation red
  team asked for two more things:
  - same-outcome twins as an A/A placebo;
  - separating "the judge infers the outcome" from "the judge reacts to suffix length". Failures are longer.
- This matters for practice. If the implicit channel is real, hiding outcome metadata is not enough and process labels
  must be rendered as-of. If it is null, the upper confidence bound says how much leakage remains once the outcome
  statement is removed.

## Design
- **Data.** Llama-3.1 SWE-agent twins from nebius/SWE-agent-trajectories, found with the Exp 1 rule: same context, an
  identical command+observation prefix of k >= 4 steps, then divergence, with k < both lengths and both runs <= 40 steps.
  - Selection: one pair per task, preferring the largest k (random tie-break, seed 20261213).
  - Excluded: every Exp 1 task.
- **OPP arm.** All 350 eligible opposite-outcome pairs (one resolved, one not), from `/home/user/data/derived/twin_pairs.parquet`.
- **SAME arm.** 100 resolved/resolved and 100 unresolved/unresolved pairs, from tasks used in neither Exp 1 nor the OPP arm
  (`experiments/implicit/find_same_twins.py`). That gives the arm the same 50% outcome mix as OPP.
- **Rendering.** Exactly Exp 1's "none" condition: no evaluation result shown, full trajectory, same questions Q1-Q5.
  - The Phase-1 reasoning text is spliced from a random donor twin, so Phase 1 is byte-identical within a pair.
  - Two items per pair, 1,100 items in total.
  - Batches of 10, never two items from the same pair.
- **Judge.** Claude Haiku subagents with the current Exp 1 instructions ("use only the Read and Write tools"), output to
  `/home/user/data/implicit/out/haiku/`.

## Analysis (exact)
- **Labels**, as in Exp 1:
  - q1 = phase1_quality (1-7)
  - q3 = 1[phase1_on_track == yes]
  - q2 = 1[mistake]
  - q4 = 1[opened source]
  - q5 = overall_quality
- **P1, primary: pooled implicit leakage.**
  - Data: OPP pairs of Exp 6 (350) plus the Exp 1 "none" pairs judged by Haiku (120).
  - Statistic: mean of (S − F) for q1 and q3.
  - Test: one-sided sign-flip permutation, 50,000 draws, H1: S > F. Holm across {q1, q3}.
  - Also reported: two-sided 95% pair-bootstrap CIs, and Exp 6 alone.
- **P2: length decomposition.** Pair-level OLS with HC1 SE on Exp 6 pairs:
  - Model: Δlabel = b_out·1[OPP] + b_len·Δsteps + e.
  - OPP pairs are oriented S − F. SAME pairs are oriented A − B in a random order fixed by the seed.
  - Δsteps is the difference in total steps.
  - b_out is the outcome-specific implicit leakage at equal suffix length.
  - Reported for q1 and q3, two-sided.
- **P3: A/A disagreement.**
  - Statistic: the share of pairs whose two labels differ (q1 exact value; q3 category), OPP vs SAME.
  - Model: logistic regression controlling for |Δsteps|.
  - Prediction under no outcome-specific leakage: no OPP excess.
- **Secondary.**
  - q2 and the factual control q4: invariance predicted, so S − F ≈ 0.
  - q5 rates the whole run and may legitimately differ; it is a manipulation check.
- **Interpretation rule.**
  - If P1 passes Holm at 0.05 and b_out's 95% CI excludes 0, report: implicit leakage exists beyond suffix length.
  - If P1 fails, report the upper 95% bound as the largest implicit leakage compatible with the data.

## Not changed by results
The sample, rendering, questions, judge, primary statistics and the test are fixed here. Any deviation will be appended
below with a timestamp.

## Deviations

- None to the sample, rendering, questions, judge or the pre-registered statistics.
- Added after the results and labeled post hoc: the termination-cue check (results/posthoc_termination.txt, commit
  0f770f3), and the note in REPORT.md section 3.3 that the A/A placebo is informative for the on-track label only.

**Timestamp correction (release audit).** Line 3 gives the commit time as ~03:35 UTC. The plan was committed at 03:08:27 UTC (db0ba4e); the first Exp 6 label file was written at 03:09:32 UTC. The plan still precedes every label.
