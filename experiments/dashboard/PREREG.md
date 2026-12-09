# Pre-registration: how much of a realistic behavior dashboard is hindsight? (Experiment 4)

Committed before any judge label was collected for this experiment.

## Question

Experiment 1 shows that LLM judges' labels for a byte-identical Phase 1 depend on the stated outcome. That
experiment used twins, which have no real behavioral difference, so all of their association with the
outcome is artifact. Real dashboards mix real behavioral differences, task difficulty and leakage. This
experiment estimates **what share of a realistic dashboard's "early-behavior → outcome" signal comes from
the judge seeing the outcome**.

## Design

- **Sample**: 150 Nebius SWE-agent runs by Llama-3.1-70B, one run per task, with 75 resolved and 75 not
  resolved. Each run has 8–30 steps. The sample is drawn at random from tasks that are not among the
  Experiment-1 pairs. Seed 20261211.
- **Phase 1**: steps 1–5.
- **Conditions per run (3 items)**:
  - (A) full trajectory plus the TRUE evaluation result. This is the production condition: monitors usually
    see test results, user feedback or task status.
  - (B) full trajectory with no evaluation result.
  - (C) as-of: steps 1–5 only, no continuation, no outcome.

  The question wording is identical to Experiment 1 (Q1–Q4). Q5 is `overall_quality` in A and B and
  `success_forecast` in C.
- **Judges**: Opus (default) and Haiku Claude subagents, 10 items per batch. No batch contains two items
  from the same run.

## Hypotheses (two-sided α = 0.05, bootstrap over runs)

- **E1**: AUROC(Q1 phase1_quality → resolved) is higher in A than in C. The paired bootstrap difference
  AUROC_A − AUROC_C has a CI above 0.
- **E2 (headline, estimation)**: the leakage share of the dashboard signal is
  (AUROC_A − AUROC_C) / (AUROC_A − 0.5), computed for Q1 and for Q3 (on track). Both are reported with
  bootstrap CIs.
- **E3**: B lies between A and C. This is exploratory: it separates the explicit-statement channel from
  the implicit-content channel.
- **E4**: the factual control Q4 has a similar AUROC across A, B and C.

## Caveat registered in advance

C sees less of the run than A and B. For questions whose honest answer can use later evidence (Q3: was the
agent on track toward the actual root cause), part of A − C may be legitimate information rather than bias.
For Q1 (process quality of the visible steps) and Q2 (mistakes in the visible steps), the honest answer
depends only on the visible steps. For any label used as an explanatory variable for the outcome, the whole
A − C gap is contamination either way.

## Deviations

- 2026-12-09 03:21 UTC, after the Haiku results and after Exp 6: E3 (exploratory) is now also reported as a paired
  bootstrap CI for AUROC_B - AUROC_C, to show how large an implicit effect Exp 4 could not rule out (commit cfe6c8d).
- The Opus run (45/45 batches) was interrupted by a usage limit and finished after 21:19 UTC, with the same items,
  instructions and analysis script.
