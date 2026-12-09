# Pre-registration: immortal-time (exposure-length) bias in agent "failure drivers", and the landmark fix

Written 2026-12-09, before any result of this experiment was computed. The scripts in this folder implement
this plan. Any change is listed under "Deviations" in RESULTS.md.

## Known in advance (unreviewed pilot, `experiments/temporal_pilot/`)

- p = 1% noise label: naive −7.66pp (z −18.1), within-task −2.17pp (z −8.6), landmark@10 +0.03pp (z +0.1).
- traceback≥3: within-task −4.27pp → landmark −0.50pp. "5 of 10 within-task harms vanish after landmarking"
  used landmarks t ∈ {10, 15, 20} only.
- Natural experiments (all nodes): create_repro next −3.2pp (z −7.1), search +1.2pp. Held-out slopes: node-FE 0.86,
  within-task 0.16.

## Data

- **Runs**: nebius/SWE-agent-trajectories (local copy), `model_name == swe-agent-llama-70b`, restricted to tasks
  (`instance_id`) with ≥ 4 such runs. Expected size: 74,277 runs and 3,387 tasks.
- **Outcome**: y = `target` (resolved).
- **Steps**: a step is one assistant turn, numbered 1..L (L = `n_steps`). The observation of step k is the
  user message that follows it.
- **Per-step flags**: `extract_steps.py` re-derives them with the regexes of
  `experiments/pilot/extract_features.py`. It checks that the per-run sums reproduce `nebius_features.parquet`
  and reports any mismatch.

## Labels

For each label, the onset s is the first step at which it is true (s = ∞ if never). A run is "ever" labeled if
s ≤ L.

- **Noise labels**: each step fires independently with probability p ∈ {0.2, 0.5, 1, 2, 5}%. 200 replicates per p.
- **Ten real behaviors**, with the definitions of `immortal_real.py`:
  - n_search≥6
  - no_matches≥3
  - traceback≥3
  - syntax_err≥1
  - edits≥3
  - created_repro
  - ran_tests
  - loop (3 identical consecutive commands)
  - claimed_fixed
  - python_runs≥3

  Onset = the step at which the cumulative predicate first holds.
- **Onset-permuted placebos**: for each of the 10 behaviors, its onset vector (∞ included) is permuted across runs
  of the same task. 200 permutations per behavior.

## Estimators

All are linear probability models. SEs are cluster-robust by task (CR0), and z = estimate / SE.

1. **NAIVE**: success rate of ever-labeled runs minus success rate of never-labeled runs.
2. **WT**: y regressed on "ever", with task fixed effects.
3. **LM** (stacked landmarks), t ∈ {5, 10, …, 40}:
   - risk set at t: runs with L ≥ t (still running at step t);
   - exposure: s ≤ t−1;
   - fixed effects for task×t strata; clusters = task.
4. **LM+S** (secondary; a simplified trial-emulation variant, not a clone–censor–weight emulation): LM plus the
   run's state over steps 1..t−1, entered as linear terms:
   - log(1 + characters of assistant text and observations);
   - number of edits;
   - number of searches;
   - number of error observations (traceback or syntax error).

   A count that defines the behavior itself is dropped from the state.

## (a) Placebo battery

For each estimator × label (each p, and each permuted behavior), report:
- share of replicates with |z| > 3 ("false driver");
- share with z < −3;
- share with |z| > 1.96;
- mean estimate (pp) with its 2.5–97.5% range across replicates;
- mean ever-prevalence.

## (b) Injection–recovery

**Carriers**: created_repro (early onset), edits≥3 (middle), claimed_fixed (late). If their median onset steps,
computed before any outcome analysis, order differently, the early/middle/late labels follow the medians.

**Main design**:
- Carrier onsets are permuted within task, so the label's only effect is the planted one. Each replicate uses a
  new permutation.
- Among runs whose carrier fires (s ≤ L):
  - for δ > 0, flip failures to successes with probability q = δ / P(y=0 | fired);
  - for δ < 0, flip successes to failures with q = |δ| / P(y=1 | fired).

  q is computed per replicate, so the planted effect on the treated (ATT) is exactly δ.
- δ ∈ {−5, −2, 0, +2, +5} pp, with 200 replicates per carrier × δ cell.

**Metrics**:
- mean estimate;
- bias vs δ;
- RMSE;
- coverage of δ by the 95% CI;
- recovery slope = (mean estimate at δ = +5 − mean estimate at δ = −5) / 10pp.

For LM we also report its own estimand T2: the task×t fixed-effects coefficient of the expected planted change on
landmark exposure (exact in the simulation). We report the coverage of T2 as well.

**Secondary design**: plant the effect the same way on the real (unpermuted) onsets. Here we report only the
increment recovery, (est(δ) − est(0)) / δ, because the real baseline effect is unknown.

## (c) Real behaviors

- Estimates and 95% cluster-robust CIs from NAIVE, WT, LM and LM+S for the 10 behaviors. Per-landmark LM estimates
  go in a CSV.
- A "driver" has |z| > 3.
- A WT driver "survives landmarking" if LM has |z| > 3 with the same sign.

## (d) Natural-experiment referee

- **Nodes (primary)**: all branch nodes of the per-context prefix trie, built with
  `hindsight_audit.twins.branch_nodes` and no outcome filter:
  - context = instance | issue | system prompt | model, for contexts with ≥ 4 runs;
  - step key = command + observation hash;
  - depth ≤ 12.
- **Nodes (secondary)**: all 70B rows of `decision_nodes.parquet`, also with no outcome filter.
- **Classes**: next-action classes come from `aclass` in `experiments/decisions/find_decision_nodes.py`.
- **NE estimates**:
  - `natural_experiments.node_effects`: class vs siblings at the same node, clustered by context;
  - `joint_effects`.
- **Primary comparison**: mapped behaviors from (c), compared with the NE estimate for their class:
  - created_repro ↔ create_repro;
  - n_search≥6 ↔ search;
  - edits≥3 ↔ edit.

  python_runs≥3 ↔ run_python and ran_tests ↔ run_tests are also reported.
- **Secondary comparisons**: observational estimates whose exposure uses the same classes as the NE:
  - NAIVE and WT: "run ever took c";
  - LM-ever: "took c at a step ≤ t−1", with the LM design above;
  - LM-point: "the action at step t is c", for t = 1..12 and L ≥ t, with task×t strata.
- **Held-out calibration**: 5 folds by task, seed SEED. For each estimator, fit the class effects on the training
  tasks. Then regress the held-out node-demeaned outcomes on the node-demeaned predictions. The NE uses joint
  node-FE (`joint_effects`); the observational estimators use the same protocol. We also report
  `heldout_calibration` as shipped. Metrics: slope ± cluster SE, and correlation.

## Pass/fail criteria (pre-registered)

- **C1**: LM false-driver share ≤ 7% at every p. LM+S is reported against the same bar.
- **C2**: NAIVE and WT false-driver shares ≥ 80% at every p ∈ {1, 2, 5}%.
- **C3** (secondary): LM false-driver share ≤ 7% for every onset-permuted behavior.
- **C4** (injection), verdict per carrier:
  - LM "recovers" the planted effect if its recovery slope is in [0.75, 1.25] and its coverage of δ is ≥ 85% at
    every δ;
  - LM "attenuates" if the recovery slope is < 0.75.

  To be called unbiased under the null, LM's coverage of δ = 0 must be ≥ 90% for every carrier.
- **C5** (referee): "LM moves toward the natural experiments" if |LM − NE| < |WT − NE| for at least 2 of the 3
  primary mapped pairs on the primary node set. Held-out slopes are reported without a threshold.

## Seeds and checks

- SEED = 20261209. Each replicate stream is `np.random.default_rng([SEED, family, item])`.
- `sim_check.py` runs before any real-data analysis. It simulates runs with known truth: a per-step success hazard,
  a failure hazard that rises with the step, and a pure-noise label plus a planted-effect label. It checks that
  NAIVE and WT show the phantom, that LM does not, and that the estimator code matches statsmodels OLS with dummies.
