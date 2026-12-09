# Pilot findings (nebius/SWE-agent-trajectories, 80,036 trajectories, 3,591 tasks, Llama-3.1 8B/70B/405B SWE-agent)

Data: median 16 attempts per task; 807 tasks have mixed outcomes; overall resolve rate 16.7%; 1 system prompt.
Behavior features are code-detectable predicates (regex over SWE-agent commands/observations) — see extract_features.py.

## 1. Naive "failure analytics" are inflated by task-difficulty confounding (confounding_pilot.py)
Linear-probability effect of behavior B on resolve, pooled ("naive", what dashboards show) vs. task fixed-effects
("within-task": compare attempts on the SAME task), cluster-robust SEs by task. 25 behaviors.
- Within-task effects are typically 20–50% of naive (median ratio ~0.44). E.g. `n_search>=6`: naive −12.9pp vs within
  −2.8pp; `no_matches>=3` −12.3 vs −2.5; `files_edited>=3` −5.2 vs −0.7 (n.s.).
- Some barely confounded: `traceback_obs>=3` −6.7 vs −4.6. So RANKINGS of "what to fix" change, not just magnitudes.
- Direction changes: `created_repro` naive +1.1pp (n.s.) → within-task −2.4pp (z=−5.1); `explore_frac>=0.4`
  naive −1.0 (n.s.) → within +1.2 (z=+3.6).
- Spearman(naive, within) over behaviors = 0.94: gross ordering preserved, magnitudes/close calls are not.

## 2. Production-feasible adjustment barely helps (bucket_adjust_pilot.py)
Simulating production (ONE attempt per task, 20 draws): scenario buckets (KMeans k=50/200 on TF-IDF of issue text) and a
cross-fitted prognostic difficulty score (TF-IDF logistic, AUC 0.63) reduce MAE vs within-task gold only from 0.0325
(naive) to ~0.027; estimates remain ~1.5x inflated. Text alone doesn't capture difficulty.

## 3. Natural experiments from LLM sampling randomness (prefix_tree_stats.py, branchpoint_effects.py)
Attempts on the same task often share an IDENTICAL action+observation prefix (deterministic env) then diverge because of
sampling randomness. At such branch points the next-action choice is as-if randomized given the observable history.
- 6,352 informative branch nodes (mixed outcomes) across 847 tasks, depth 0–11 (mostly ≤5).
- Node-fixed-effects estimates (cluster SE by task) of choosing action class next:
  `create_repro` −8.9pp (z=−6.4); `search` +3.4pp (z=+5.1); `navigate` +1.9pp (z=+2.0); others n.s.
- Contrast: naive pooled association of "created a repro script at some point" = +1.1pp (n.s.); within-task = −2.4pp.
  I.e. the observational analyses would tell you reproducing is harmless/slightly good; the natural experiment says it
  causally hurts THIS agent (plausible mechanism: Llama-70B burns context on repro-script edit loops; 31% of runs exit
  on context overflow). Caveat: estimates are policy-relative advantages (effect of choosing A at h, then continuing
  with the same policy), and the latent reasoning text differs across branches.

## 4. Mechanism (mechanism_check.py) — same branch nodes, other outcomes
Choosing `create_repro` next causes: resolve −8.95pp (z −6.4); context-overflow exit +9.8pp (z +7.7);
+7.9 steps (z +9.4); +1.0 syntax-error-rejected edits (z +4.4). Reproduce-first burns this agent's context budget.

## 5. Held-out validation (heldout_branch_validation.py) — 5-fold split by task
Estimate per-action-class effects on train tasks, predict node-demeaned outcomes at branch nodes of held-out tasks.
Calibration slope (ideal 1.0) / correlation:
- node fixed-effects (natural experiment): slope +0.82 ± 0.15, corr +0.040
- dashboard-style "trajectory has behavior" naive association: slope +0.09 ± 0.08, corr +0.007 (≈ useless)
- within-task trajectory-level FE: slope +0.49 ± 0.26, corr +0.014
- naive pooled over branch-node rows only: slope +0.79, corr +0.040 (restricting to branch nodes already balances tasks)
Reading: estimates computed the way observability dashboards compute them do not predict which decision wins on new tasks;
natural-experiment estimates do, and are roughly calibrated.
