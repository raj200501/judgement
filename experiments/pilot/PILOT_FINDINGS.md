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

## 6. Frontier-model data: SWE-rebench leaderboard (python_spring2026; 18,468 runs, 110 tasks, 36 configs, 5 runs/task)
rebench_extract.py / rebench_branchpoints.py. Resolve rates 0.7% (DeepSeek V3.2) .. 63% (Claude Code Opus 4.8 xhigh).
Exact-prefix branch points are MUCH rarer for frontier agents: 1,650 mixed-outcome branch nodes total (13-84 per config),
mean depth 0.1-1.8 — mostly the root (choice of first action). Most-common first action covers only 1-5% of runs for
Claude Opus 4.8 / GPT-5.6 / GLM-5.2 (diverse commands) vs 50-64% for Qwen3.5/DeepSeek V4/MiniMax.
=> Exact natural experiments generalize only to EARLY decisions for diverse frontier agents with 5 samples; deeper
causal estimates need approximate state matching (with bias diagnostics) or deliberate forking (re-running from a
recorded prefix), which Judgment can do in production but we cannot here (no money).

## 7. Corrections + novelty verdict (after adversarial review)
- BUG FIXED: branch keys omitted `model_name`, so 13.7% of branch nodes mixed Llama 8B/70B/405B runs (model choice is
  not sampling randomness). With model in the key: create_repro −8.7pp (z −7.4); search +3.2pp (z +5.2); mechanism:
  exit_context +8.6pp (z +8.1), +7.3 steps (z +9.9), +1.0 syntax-error edits (z +5.5). Held-out calibration slopes:
  node-FE 0.81±0.23, naive_traj 0.11±0.20, within-task 0.55±0.51, naive-rows 0.78±0.20. Conclusions unchanged.
- NOVELTY (research/notes/novelty_check_natural_experiments.md): PARTIALLY NOVEL. The prefix-tree branch-contrast
  estimator without extra rollouts exists in RL credit assignment: P2T/TEMPO (2509.18314), GiGPO (2505.10978, state-only
  matching), "GRPO is Secretly a PRM" (2509.21154), SALT (2510.20022). Not novel: tree structure, estimator, "no extra
  rollouts". Residual novelty: causal/statistical reading for observability analytics of passive logs + showing
  dashboard analytics mislead. Identification threat: sampling temperature undocumented for nebius data.

## 8. SECOND CORRECTION — outcome selection (caught by the statistician ideation agent)
Sections 3-5/7 restricted branch nodes to those with MIXED outcomes (0 < success rate < 1). That conditions on the
outcome and inflates effects ~2.5-3x. All scripts now default to KEEP_ALL=1 (every branch node; nodes with uniform
outcomes contribute zero within-node contrast, as they should). Corrected numbers (model in key, all nodes):
- 29,622 branch nodes, 4,077 task x model groups, 210k node-trajectory rows.
- create_repro next: −3.2pp (se 0.45, z −7.1); search: +1.2pp (z +5.2); navigate +0.8pp (z +2.2).
- Mechanism of create_repro: context-overflow exit +7.7pp (z +11.3); +6.6 steps (z +12.2); +0.6 syntax-error edits (z +5.3).
- Naive association on the same rows: create_repro −0.3pp (no signal).
- Held-out calibration slopes (5-fold by task): node-FE 0.86 ± 0.24; dashboard-style naive 0.03 ± 0.02;
  within-task trajectory-level 0.16 ± 0.08; naive pooled over node rows 0.10 ± 0.04.
Bottom line survives and sharpens: natural-experiment estimates transfer to new tasks (slope ~0.9); every
observational alternative is near-useless for predicting which choice wins (slopes 0.03-0.16).
