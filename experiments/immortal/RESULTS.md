# Results: immortal-time (exposure-length) bias in agent "failure drivers", and the landmark fix

The plan is in PREREG.md. Data: Llama-3.1-70B SWE-agent runs (nebius), 74,277 runs on 3,387 tasks with ≥ 4
runs each, resolve rate 16.8%. Rerun with `run_all.sh`; it is CPU only, takes about 10 minutes, and has no
network or LLM calls. Every number below is in `results/`.

## TL;DR

1. **Phantom.** A coin-flip label (fires on 1% of steps; 21% of runs carry it) is a |z| > 3 "failure driver" in 200 of 200 draws, both for the naive dashboard estimate (−7.3pp, z ≈ −18) and for within-task fixed effects (−2.09pp, 95% of draws in [−2.50, −1.62], z ≈ −8.3). Stacked landmarks flag it in 2 of 200 (−0.00pp, [−0.50, +0.41]). Over p = 0.2–5%, within-task gives 95–100% false drivers and landmarks 0–1%; with real onset timing (permuted behaviors), within-task reaches up to 100% and landmarks stay ≤ 1% (C1–C3 pass).
2. **Real labels.** Within-task fixed effects flag all 10 regex behaviors as drivers (8 harmful). Five survive landmarking: created_repro −1.72pp [−2.42, −1.03], syntax_err≥1 −0.95 [−1.42, −0.48], loop −0.86 [−1.32, −0.40], ran_tests +2.80 [+2.10, +3.50], claimed_fixed +2.71 [+1.90, +3.52]. Example of one that does not: traceback≥3 goes from −4.27 [−5.05, −3.48] to +0.29 [−0.26, +0.83].
3. **Injection.** Landmarking is unbiased under the null (coverage 95.5–97.5% at δ = 0) and for its own estimand (91–97%). It recovers 85–109% of a planted +5pp benefit but only 35–52% of a planted −5pp harm (C4: "attenuates" for 2 of 3 carriers), mostly because it only sees runs still running at the landmark, and few of those succeed.
4. **Not just attenuation** (post hoc). Even after allowing for each behavior's own attenuation factor (flip model), 7 of the 8 harmful within-task estimates are too large to be real effects. Only created_repro's is consistent with a real harm.
5. **Referee.** Landmark estimates move toward the natural-experiment ones: closer for 2 of 3 mapped pairs (C5 passes); across 10 action classes the mean distance is 1.3pp vs 3.5pp for within-task, and the correlation 0.65 vs 0.31; the held-out slope is 0.45 ± 0.09 vs 0.14 ± 0.04 for within-task. They stay far from the natural experiments' own slope of 0.89 ± 0.12.

## Pre-registered criteria

| criterion | result | verdict |
|---|---|---|
| C1: LM false-driver share ≤ 7% at every p | 0.0–1.0% (LM+S 0.0–1.0%) | **PASS** |
| C2: NAIVE and WT false-driver share ≥ 80% at p ∈ {1, 2, 5}% | 100% for both at every p (WT is also 95% at p = 0.2%) | **PASS** |
| C3: LM ≤ 7% for every onset-permuted behavior | 0.0–1.0% | **PASS** |
| C4: LM "recovers" (recovery slope 0.75–1.25 and coverage ≥ 85% at every δ) vs "attenuates" (slope < 0.75) | created_repro (early): slope 0.80, but coverage of δ is 0% at δ = −5 → *neither*. edits≥3 (middle): 0.68 → *attenuates*. claimed_fixed (late): 0.71 → *attenuates*. Coverage at δ = 0 is 95.5–97.5% for all three (≥ 90%, so unbiased under the null). | **ATTENUATES** (2 of 3; neither for 1) |
| C5: \|LM − NE\| < \|WT − NE\| for ≥ 2 of 3 mapped pairs | 2 of 3 (search, edit; not create_repro) | **PASS** |

## Mechanism

These are post-hoc descriptives from `posthoc.py`:
- P(resolved | > 20 steps) = 6.4%, against 24.1% for runs of ≤ 20 steps.
- On the 798 tasks with mixed outcomes, successful attempts are shorter in 78.8% of tasks when comparing means,
  and in 65.5% when comparing medians. Both pilot figures, "66%" and "78.8%", therefore reproduce; they differ
  only in the definition.
- A label that can fire at any step therefore piles up on long runs, which tend to be failures. This happens even
  within a task.

## Unit check on simulated runs (`sim_check.py`, run before any real-data analysis)

- The FE/cluster estimator matches statsmodels OLS with dummies and CR0 cluster SEs to 1e-8, for NAIVE, WT, LM and
  LM with covariates.
- Simulated world: 24,000 runs, 1,500 tasks. A run is more likely to fail the later it ends.
- **Pure-noise label**: NAIVE and WT give a phantom of about −10pp, with |z| > 3 in 100% of 200 draws at both
  p = 1% and p = 5%. LM gives |z| > 3 in 1.0% and 0.5% of draws, and |z| > 1.96 in 3.0% and 3.5%.
- **Planted ±5pp effect**: LM is unbiased for its own estimand T2 (bias 0.01pp and 0.09pp; coverage of T2 0.90
  and 0.95). T2 is smaller than the planted all-runs effect: −3.3pp for a planted −5pp and +3.8pp for +5pp,
  because the label can also fire after the landmark.

## (a) Placebo battery

Each row is 200 replicates. A "driver" is a label with |z| > 3. The range column is the 2.5–97.5% range of the
estimate across replicates.

**Bernoulli noise labels**, firing i.i.d. per step with probability p:

| p | ever-prev. | NAIVE drivers | NAIVE mean (pp) | WT drivers | WT mean (pp) [range] | WT mean z | LM drivers | LM mean (pp) [range] | LM+S drivers |
|---|---|---|---|---|---|---|---|---|---|
| 0.2% | 0.05 | 100% | −7.21 | 95.0% | −2.04 [−2.88, −1.20] | −4.9 | 0.5% | +0.02 [−0.87, +0.88] | 0.5% |
| 0.5% | 0.11 | 100% | −7.27 | 100% | −2.10 [−2.77, −1.57] | −7.0 | 1.0% | −0.04 [−0.60, +0.61] | 1.0% |
| 1% | 0.21 | 100% | −7.32 | 100% | −2.09 [−2.50, −1.62] | −8.3 | 1.0% | −0.00 [−0.50, +0.41] | 1.0% |
| 2% | 0.35 | 100% | −7.55 | 100% | −2.17 [−2.48, −1.77] | −9.4 | 0.0% | −0.04 [−0.37, +0.34] | 0.0% |
| 5% | 0.60 | 100% | −7.96 | 100% | −2.17 [−2.59, −1.76] | −9.0 | 0.0% | +0.00 [−0.33, +0.32] | 0.0% |

- LM's |z| > 1.96 share is 4.5–6.5%, close to the nominal 5%, so its standard errors are calibrated.
- NAIVE's |z| > 3 share is 100% throughout. Its mean z runs from −12.4 to −18.9.
- Every NAIVE and WT false driver here is a *failure* driver: the share with z < −3 equals the |z| > 3 share.

**Onset-permuted real behaviors**: each behavior's own onset steps are shuffled across runs of the same task, so
the label keeps its realistic timing but has no effect.

| behavior (permuted) | ever-prev. | NAIVE drivers | NAIVE mean | WT drivers | WT mean [range] | LM drivers | LM mean |
|---|---|---|---|---|---|---|---|
| n_search≥6 | 0.11 | 100% | −12.42 | 37.0% | −0.70 [−1.10, −0.24] | 0.0% | +0.01 |
| no_matches≥3 | 0.11 | 100% | −11.25 | 4.0% | −0.36 [−0.81, +0.08] | 0.0% | +0.02 |
| traceback≥3 | 0.13 | 100% | −5.86 | 90.5% | −1.36 [−1.96, −0.83] | 0.0% | +0.02 |
| syntax_err≥1 | 0.37 | 100% | −7.24 | 13.5% | −0.44 [−0.83, −0.02] | 0.0% | +0.00 |
| edits≥3 | 0.50 | 100% | −5.27 | 8.0% | −0.37 [−0.87, +0.06] | 0.0% | +0.01 |
| created_repro | 0.46 | 0% | +1.69 | 1.0% | −0.01 [−0.71, +0.57] | 0.5% | −0.01 |
| ran_tests | 0.18 | 98.5% | +3.54 | 1.5% | −0.34 [−0.84, +0.16] | 0.0% | +0.01 |
| loop(rep≥3) | 0.11 | 100% | −12.16 | 28.0% | −0.64 [−1.10, −0.13] | 0.5% | −0.01 |
| claimed_fixed | 0.17 | 100% | +9.00 | 91.0% | −1.43 [−2.04, −0.94] | 0.0% | −0.02 |
| python_runs≥3 | 0.22 | 100% | −3.70 | 100% | −1.64 [−2.08, −1.13] | 1.0% | −0.01 |

LM+S has the same false-driver shares as LM, 0–1%. WT's false drivers are all failure drivers (z < −3), except for
created_repro, whose 2 of 200 were positive. The NAIVE column for permuted labels also picks up task
difficulty, because shuffling within a task keeps each task's prevalence. The WT phantom grows with how late and
how spread out the onsets are. It is about 0 for created_repro, whose onset is step 1 for nearly every run that
creates one.

## (b) Injection–recovery

**Main design.** Each carrier's real onset steps are permuted within task, so the label's only effect is the
planted one. Among runs where it fires, outcomes are flipped so that the effect on exhibiting runs (ATT) is
exactly δ. The realized ATT averaged exactly δ, with an SD of 0.1–0.2pp across replicates. There are 200 replicates per cell. Each cell shows the mean
estimate in pp, with the coverage of δ by the 95% CI in parentheses.

| carrier (median onset) | estimator | δ = −5 | δ = −2 | δ = 0 | δ = +2 | δ = +5 | recovery slope | coverage of T2 |
|---|---|---|---|---|---|---|---|---|
| created_repro (early, step 1) | LM | −2.60 (0%) | −1.03 (10%) | −0.01 (96%) | +2.14 (92%) | +5.44 (80%) | 0.80 | 93–97% |
| | WT | −4.39 (74%) | −1.79 (92%) | −0.05 (93%) | +2.03 (96%) | +5.16 (95%) | 0.96 | |
| | NAIVE | −3.33 | −0.33 | +1.68 | +3.68 | +6.69 | 1.00 | |
| edits≥3 (middle, step 9) | LM | −2.48 (0%) | −0.98 (0%) | −0.02 (98%) | +1.71 (74%) | +4.27 (21%) | 0.68 | 92–98% |
| | WT | −5.89 (11%) | −2.58 (33%) | −0.42 (57%) | +1.60 (64%) | +4.56 (61%) | 1.05 | |
| | NAIVE | −10.27 | −7.27 | −5.30 | −3.27 | −0.26 | 1.00 | |
| claimed_fixed (late, step 12) | LM | −1.75 (0%) | −0.71 (4%) | +0.01 (97%) | +2.16 (91%) | +5.31 (90%) | 0.71 | 91–97% |
| | WT | −5.54 (78%) | −3.07 (17%) | −1.40 (0.5%) | +0.72 (7%) | +3.85 (16%) | 0.94 | |
| | NAIVE | +4.00 | +7.00 | +9.01 | +11.02 | +14.00 | 1.00 | |

LM+S is indistinguishable from LM, within 0.01pp. The full table, including bias and RMSE, is in
`results/injection_main.csv`. The recovery
slope is (mean estimate at +5 − mean estimate at −5) / 10.

**How to read it**:
- **NAIVE and WT** pick up the planted effect at full size (slope ≈ 1), but they sit on a phantom offset: WT's
  bias at δ = 0 is −0.42pp for edits≥3 and −1.40pp for claimed_fixed. NAIVE's offset also includes task difficulty.
  The early carrier (onset at step 1) carries almost no exposure-time phantom, so WT does well on it.
- **LM** has no offset and covers its own estimand T2 at nominal rates, but T2 is not the all-runs ATT. It
  recovers planted benefits (LM/δ at +5pp: 1.09, 0.85, 1.06) but only about half of planted harms (LM/δ at −5pp:
  0.52, 0.50, 0.35).

**Post-hoc decomposition.** T_alive is the planted effect on exposed runs inside the landmark population.

| carrier | T_alive/δ at −5 / +5 | T2/T_alive at −5 / +5 |
|---|---|---|
| created_repro | 0.54 / 1.10 | 0.96 / 0.98 |
| edits≥3 | 0.63 / 1.06 | 0.80 / 0.80 |
| claimed_fixed | 0.45 / 1.18 | 0.81 / 0.90 |

- T_alive/δ is the restriction to runs alive at t. Long runs rarely succeed (6.4% beyond 20 steps), so a harm that
  destroys successes has little to act on there, and a benefit has more.
- T2/T_alive is the misclassification of later onsets as "not yet exposed".

Most of LM's shortfall on harms is therefore the population it conditions on, not misclassification.
Misclassification costs 2–20% here.

**Secondary design** (planted on the real, unpermuted onsets). Increment recovery is
(mean estimate(δ) − estimate(0)) / δ:

| carrier | LM at δ −5 / +5 | WT at δ −5 / +5 | NAIVE | LM: T_alive/δ at −5 / +5 |
|---|---|---|---|---|
| created_repro | 0.47 / 1.08 | 0.82 / 1.04 | 1.00 / 1.00 | 0.50 / 1.11 |
| edits≥3 | 0.28 / 0.66 | 1.09 / 0.98 | 1.00 / 1.00 | 0.58 / 1.07 |
| claimed_fixed | 0.29 / 1.01 | 0.76 / 1.09 | 1.00 / 1.00 | 0.50 / 1.20 |

With real timing, onsets come later relative to each run's end, so misclassification bites harder for edits≥3
(T2/T_alive about 0.5–0.6) and claimed_fixed (0.58 for harms).

**Answer to the pre-registered question**:
- Landmarking does *not* simply attenuate everything. It returns zero for placebos, detects every planted effect
  with the right sign, and recovers planted benefits nearly in full.
- It *does* under-recover harms, by 2–3.5x, and late-onset effects. Most of this comes from conditioning on runs
  still running at the landmark, and partly from counting later onsets as unexposed.
- By the pre-registered rule (C4) the verdict is "attenuates" for the middle and late carriers and "neither" for
  the early one.
- A landmark estimate of zero is therefore weaker evidence of no harm than a placebo-calibrated zero. §c handles
  this by checking each vanished driver against its own attenuation factor.

## (c) Real behaviors

Effects on resolve rate, in pp, with 95% CIs clustered by task. Exposure for LM is counted up to step t−1, among
runs still running at step t, for t = 5, 10, …, 40.

| behavior | ever | NAIVE | WT (within-task, ever) | LM (landmarks) | LM+S | WT driver survives LM? |
|---|---|---|---|---|---|---|
| n_search≥6 | 0.15 | −12.83 [−14.09, −11.57] | −2.50 [−3.09, −1.91] | −0.17 [−0.62, +0.28] | −0.62 [−1.09, −0.14] | no |
| no_matches≥3 | 0.14 | −12.30 [−13.59, −11.02] | −2.28 [−2.87, −1.69] | −0.38 [−0.83, +0.07] | −0.22 [−0.70, +0.26] | no |
| traceback≥3 | 0.19 | −6.56 [−7.94, −5.17] | −4.27 [−5.05, −3.48] | +0.29 [−0.26, +0.83] | +0.45 [−0.09, +0.99] | no |
| syntax_err≥1 | 0.43 | −9.46 [−10.92, −8.00] | −3.46 [−4.14, −2.78] | −0.95 [−1.42, −0.48] | −1.01 [−1.53, −0.50] | **yes** (shrinks 3.6x) |
| edits≥3 | 0.60 | −7.01 [−8.58, −5.45] | −2.49 [−3.19, −1.79] | +0.06 [−0.38, +0.49] | +0.39 [−0.05, +0.83] | no |
| created_repro | 0.46 | +1.15 [−0.99, +3.29] | −2.08 [−2.92, −1.24] | −1.72 [−2.42, −1.03] | −1.45 [−2.15, −0.75] | **yes** |
| ran_tests | 0.24 | +5.57 [+3.61, +7.54] | +2.04 [+1.39, +2.69] | +2.80 [+2.10, +3.50] | +2.68 [+1.98, +3.38] | **yes** |
| loop(rep≥3) | 0.14 | −14.03 [−15.23, −12.82] | −3.61 [−4.29, −2.93] | −0.86 [−1.32, −0.40] | −0.72 [−1.18, −0.25] | **yes** (shrinks 4.2x) |
| claimed_fixed | 0.23 | +15.64 [+13.36, +17.92] | +6.27 [+5.22, +7.31] | +2.71 [+1.90, +3.52] | +2.55 [+1.74, +3.36] | **yes** (shrinks 2.3x) |
| python_runs≥3 | 0.32 | −2.62 [−4.13, −1.11] | −2.70 [−3.43, −1.97] | +0.66 [+0.17, +1.16] | +0.84 [+0.35, +1.33] | no; LM+S flips the sign (z = +3.3) |

**Summary**:
- WT flags all 10 behaviors as drivers (|z| > 3): 8 harmful and 2 helpful.
- 5 survive landmarking: 3 harmful (syntax_err≥1, created_repro, loop) and both helpful ones.
- 5 of the 8 harmful "drivers" vanish: n_search≥6, no_matches≥3, traceback≥3, edits≥3 and python_runs≥3.
- LM finds no driver that WT missed.
- The pilot's landmark design (t ∈ {10, 15, 20}) gives the same 5 of 8 and reproduces traceback≥3 exactly
  (−4.27 → −0.50pp).

**Vanishing is not just attenuation** (post hoc, `posthoc.py`). §b shows that LM scales a real effect down. To
check whether that explains the vanishing, we computed, for each behavior's own real onsets, the exact factor by
which LM and WT respond to a planted effect, using the flip model of §b. If the WT estimate were a real effect,
LM should sit near WT × f_LM / f_WT.

| behavior | WT | f_LM (harm) | f_WT (harm) | LM expected if WT were real | LM observed [95% CI] | consistent? |
|---|---|---|---|---|---|---|
| n_search≥6 | −2.50 | 0.72 | 1.16 | −1.55 | −0.17 [−0.62, +0.28] | no |
| no_matches≥3 | −2.28 | 0.76 | 1.15 | −1.50 | −0.38 [−0.83, +0.07] | no |
| traceback≥3 | −4.27 | 0.52 | 1.04 | −2.14 | +0.29 [−0.26, +0.83] | no |
| syntax_err≥1 | −3.46 | 0.56 | 1.14 | −1.70 | −0.95 [−1.42, −0.48] | no (real but smaller) |
| edits≥3 | −2.49 | 0.28 | 1.09 | −0.64 | +0.06 [−0.38, +0.49] | no (barely) |
| created_repro | −2.08 | 0.47 | 0.82 | −1.20 | −1.72 [−2.42, −1.03] | **yes** |
| loop(rep≥3) | −3.61 | 0.82 | 1.19 | −2.48 | −0.86 [−1.32, −0.40] | no (real but smaller) |
| python_runs≥3 | −2.70 | 0.28 | 0.96 | −0.80 | +0.66 [+0.17, +1.16] | no |

The two helpful behaviors use the "help" factors:
- ran_tests: expected +1.89, observed +2.80 [+2.10, +3.50].
- claimed_fixed: expected +5.73, observed +2.71 [+1.90, +3.52].

Only created_repro's within-task harm is consistent with a real effect. Under this effect model, the other seven
harmful WT estimates are larger than any real effect could be.

**The sign depends on the landmark** (`results/real_by_landmark.csv`). For traceback≥3, edits≥3, python_runs≥3
and syntax_err≥1, having the behavior by step 10 is associated with failure. By steps 25–40 it is associated with
success:
- edits≥3: −1.28pp (z −3.7) at t = 10, but +1.74pp (z +5.5) at t = 35;
- traceback≥3: −3.46pp (z −3.8) at t = 10, but +1.60pp (z +4.8) at t = 25.

The stacked LM is a weighted average over these landmarks. A plausible reading is that a run which has not yet
edited or run code by step 30 is stuck. This is time-varying confounding, which landmarking does not remove.

## (d) Natural-experiment referee

**Node set**:
- 27,327 branch nodes, including every node with no outcome filter: 198,533 node-run rows, 3,455 contexts, depth
  0–11.
- NE estimates come from `hindsight_audit.natural_experiments.node_effects` (class vs siblings at the same node,
  clustered by context) and `joint_effects`.
- Secondary set: all 1,479 70B rows of `decision_nodes.parquet`.

**Primary comparison** (pp):

| behavior ↔ next-action class | NE (all nodes) | NE (decision_nodes) | WT | LM | \|WT − NE\| | \|LM − NE\| | LM closer? |
|---|---|---|---|---|---|---|---|
| created_repro ↔ create_repro | −2.61 ± 0.42 | −4.14 | −2.08 | −1.72 | 0.53 | 0.89 | no |
| n_search≥6 ↔ search | +1.08 ± 0.24 | +1.63 | −2.50 | −0.17 | 3.58 | 1.25 | yes |
| edits≥3 ↔ edit | −0.64 ± 0.59 | +1.94 | −2.49 | +0.06 | 1.85 | 0.69 | yes |
| python_runs≥3 ↔ run_python (secondary) | −1.41 ± 1.09 | −0.08 | −2.70 | +0.66 | 1.29 | 2.07 | no |
| ran_tests ↔ run_tests (secondary) | +2.44 ± 1.33 | +3.82 | +2.04 | +2.80 | 0.40 | 0.36 | yes |

C5 passes, with 2 of 3 under either node set.

**All classes**: here the exposure is defined with the same action classes as the NE. Over the 10 classes with
≥ 200 node rows:

| estimator | sign agreement with NE | mean \|est − NE\| | corr with NE |
|---|---|---|---|
| NAIVE (ever) | 0.50 | 10.34pp | +0.24 |
| WT (ever) | 0.60 | 3.46pp | +0.31 |
| LM-ever (landmarks 5..40) | 0.70 | 1.26pp | +0.65 |
| LM-point (action at step t, t ≤ 12) | 0.60 | 1.32pp | +0.33 |

**Held-out calibration**: 5 folds by task. Each estimator's class effects, fitted on training tasks, predict the
node-demeaned outcomes at branch nodes of held-out tasks. Slope 1 means calibrated; slope 0 means no predictive
value.

| estimator | slope ± cluster SE | corr |
|---|---|---|
| NE joint node-FE | 0.89 ± 0.12 | 0.022 |
| NE joint node-FE (`heldout_calibration` as shipped, folds by context) | 0.84 ± 0.11 | — |
| LM-ever | 0.45 ± 0.09 | 0.013 |
| LM-point | 0.17 ± 0.15 | 0.003 |
| WT (ever) | 0.14 ± 0.04 | 0.008 |
| NAIVE (ever) | 0.03 ± 0.02 | 0.005 |

**Verdict**: yes, landmark estimates move toward the natural-experiment ones. They are closer for 2 of 3
pre-registered pairs and much closer across all classes (mean distance 1.3pp vs 3.5pp; correlation 0.65 vs 0.31).
Their held-out slope is about 3x that of WT. But they remain about half-calibrated: 0.45, against 0.89 for the
natural experiments themselves. For create_repro, the one behavior with a well-measured NE harm, WT was already
close and LM moved slightly away (−1.72 vs NE −2.61; WT −2.08). Landmarking removes the exposure-time phantom.
It is not a substitute for the natural-experiment estimate.

## Pilot numbers: reproduced or not

- **p = 1% noise label**: the pilot's single draws (naive −7.66pp, z −18.1; within-task −2.17pp, z −8.6;
  landmark@10 +0.03pp) reproduce. Our means are −7.32 (z −17.8), −2.09 (z −8.3) and −0.00.
- **traceback≥3**: −4.27 → −0.50pp reproduces exactly with the pilot's landmark design. With the pre-registered
  landmarks t = 5..40 it is −4.27 → +0.29pp.
- **"5 of 10 within-task harms vanish after landmarking"**: reproduces as 5 of 8 harmful WT drivers, under both
  designs. The post-hoc check above shows this is not merely landmark attenuation.
- **P(resolved | > 20 steps) = 6.4%**: reproduces. "Successful runs are shorter on 66% / 78.8% of mixed-outcome
  tasks": both reproduce (median-based and mean-based comparison, respectively).
- **"Landmark NE slope 0.06 ± 0.44 vs node-FE 0.80 vs within-ever 0.57"**: does not reproduce. That figure came
  from outcome-selected nodes. With all nodes, LM-point (the pilot's landmark variant) gets 0.17 ± 0.15, node-FE
  0.89 ± 0.12 and within-ever 0.14 ± 0.04. The corrected pilot's "within-task 0.16, node-FE 0.92" roughly
  reproduces.
- **NE class effects**: the pilot's −3.2pp (create_repro) and +1.2pp (search) were computed on all three Llama
  models. On 70B only we get −2.61 ± 0.42 and +1.08 ± 0.24.
- **The projected "~100% false-discovery rate for within-task, ~5% for landmark"**: measured at 95–100% for
  within-task and 0–1% for landmark.

## Deviations from the PREREG

None of the pre-registered filters, labels, estimators, seeds or criteria were changed. Each criterion is
reported as registered, including C4's "neither" for created_repro.

**Additions** (post hoc, labeled as such where they appear):
1. **T_alive diagnostic** in `injection_recovery.py`. It decomposes LM's shortfall into the survival restriction
   and misclassification.
2. **`posthoc.py`**. It holds the length–outcome descriptives and the exact per-behavior response factors behind
   the "too large to be real" check in §c.
3. **Class-level summaries** in `referee_nat.py`: sign agreement, mean |est − NE| and correlation. These are
   descriptive.

**Choices the PREREG left open**:
1. **Secondary node set**: `node_effects` on `decision_nodes.parquet` uses `min_rows=10`, because it has only
   1,479 two-branch nodes. The primary set uses the module default of 20.
2. **LM+S on placebos**: on permuted placebos and permuted carriers, LM+S drops the same state covariate as the
   matching real behavior.
3. **Zero SEs**: when an exposure varies only within strata whose outcome is constant, the estimator returns SE =
   missing rather than 0. This affects only some single-landmark cells at t = 5 in `real_by_landmark.csv`. No
   replicate in (a) or (b) has a missing estimate or SE.

**Execution notes**:
1. **Injection rerun**: the first run of `injection_recovery.py` crashed in its summary step, after the
   simulations, because of a pandas 3 `groupby.apply` change. It was fixed and rerun from scratch with the same
   seeds. A smoke-test switch (`SMOKE_N_REP`) was added; the registered run uses 200.
2. **End-to-end rerun**: the whole pipeline was then rerun with `run_all.sh`. It completed (exit 0,
   03:27–03:33 UTC) and reproduced every result. Of the 21 files in `results/`:
   - 14 are byte-identical.
   - 2 (`placebo_replicates.csv.gz`, `injection_replicates.csv.gz`) differ only in the gzip header timestamp;
     decompressed, they are byte-identical.
   - 3 (`placebo_battery.txt`, `injection_recovery.txt`, `referee_nat.txt`) differ only in wall-clock runtime
     stamps.
   - 2 (`sim_check_null.csv`, `sim_check_planted.csv`) differ by at most 2.1e-14. The first `sim_check.py` run
     predates pinning BLAS to one thread, so the floating-point summation order differed. `sim_check.txt` is
     identical.

   Every script now pins BLAS to one thread, so reruns on this machine reproduce the tables exactly.
3. **Provenance**: `PREREG.md` was committed in 772af85 (03:13:38 UTC), before the first real-data outcome analysis
   (the placebo battery, from about 03:14). It has not changed since.

## Caveats

- **Not new methodology.** Immortal-time bias and its landmark fix are textbook epidemiology:
  - Suissa 2008, *Am J Epidemiol* 167:492, "Immortal time bias in pharmacoepidemiology";
  - Lévesque et al. 2010, *BMJ* 340:b5087;
  - landmark analysis: Anderson, Cain & Gelber 1983, *J Clin Oncol* 1:710;
  - target-trial emulation: Hernán & Robins 2016, *Am J Epidemiol* 183:758; Hernán et al. 2016,
    *J Clin Epidemiol* 79:70.

  Our contribution is measuring the size of the bias in agent analytics. Within-task fixed effects, the standard
  correction, do not remove it. We then test the landmark fix with placebos, injected effects and a
  natural-experiment referee.
- **The landmark estimand is not the dashboard's "ever vs never" effect.** It compares runs exposed by step t−1
  with runs not yet exposed, among runs still running at t. It cannot see runs that end before the first landmark
  (2.6% end before step 5). It under-recovers harms on long runs and late-onset effects (§b). A vanished driver
  therefore needs the attenuation check in §c. That check assumes a specific effect model: the flip model, where a
  harm removes successes in proportion to the baseline.
- **Time-varying confounding remains.** The sign of several real-behavior associations flips across landmarks. LM+S
  adjusts for four state variables and changes little. We did not run a clone–censor–weight emulation, which would
  target "exposure at t vs never".
- **Regex labels, not judge labels.** The labels are regex predicates over commands and observations. LLM-judge
  labels can also absorb the outcome through hindsight, a separate channel studied in `experiments/hindsight`.
- **One agent, one dataset.** This is one agent and scaffold: Llama-3.1-70B SWE-agent, one system prompt, nebius
  trajectories. The frontier replication on SWE-rebench proposed in the ideas file was not part of this experiment.
- **The referee compares different estimands.** NE is the effect of choosing one action next at an early branch
  node (depth ≤ 11), relative to sibling actions. Behaviors are cumulative labels.
  - "Closer to NE" is therefore a coarse yardstick.
  - C5 rests on 3 pairs. The only pair with a precise NE harm (create_repro, −2.61 ± 0.42) did not move closer.
  - The class mapping is imperfect: class create_repro, at 64% prevalence, is broader than the behavior
    created_repro, at 46%.
- **Placebo replicates reuse the same outcomes.** False-driver shares describe the estimators on these runs, which
  is the question a dashboard over these runs faces. They are not a sampling distribution over datasets. For
  permuted placebos, NAIVE's shares also reflect task difficulty, because within-task permutation keeps each task's
  prevalence.
- **Standard errors** are CR0, clustered by task, with 3,387 clusters. The placebo |z| > 1.96 rate for LM is
  4.5–6.5%, which supports calibration.
