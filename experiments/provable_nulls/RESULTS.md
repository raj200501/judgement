# Provable nulls: results

Pre-registration: `PREREG.md`. Its SHA-256 `929c8026…` and timestamp 2026-12-09T03:15:15Z were recorded in
`results/prereg_sha256.txt` before any outcome association was computed. PREREG.md, `nc_lib.py` and `extract_llama.py`
are byte-identical to those hashes. CPU only; no LLM calls. The judge narration-injection arm was not run.
`run_all.sh` reruns everything in about 4.5 minutes; the largest single process used 2.1 GB RSS. A full rerun from
scratch reproduced every file in `results/` byte for byte. Check (d) was added to `explore.py` afterwards; rerunning
it reproduces `results/exploratory.md` byte for byte.

## TL;DR

1. **The identity assumption holds.** On the same task, a byte-identical final patch gives the same hidden-test outcome
   in 99.48% of 3,295 Llama groups (Wilson 95% CI 99.18–99.68; 17 groups mixed) and in 100% of 232 frontier groups
   (98.37–100). So labels built only from content after the last potential write have a causal effect of exactly zero.
2. **Llama-3.1-70B, within-task FE** (64,857 runs, 3,272 tasks): **6 of 8 eligible provable nulls are "drivers" at
   |z|>3.** NC false-positive rate 0.75, task-bootstrap 95% CI 0.75–0.75. 5 of the top-10 within-task drivers are NCs
   (CI 4–6), but they come from only two behavior families. The median |NC effect| is 4.7pp (4.1–5.5) against 2.4pp
   (1.8–2.9) for process behaviors. The #1 driver among all 25 labels is success vocabulary in the final message
   (+6.9pp, z=16.2).
3. **Landmarking does not fix it.** All 4 NCs that have a landmark version stay flagged under landmarks (median |β|
   3.3pp [2.6–4.0]) and under landmarks + state adjustment (4.1pp [3.1–5.1]). Under the state adjustment most real
   behaviors drop below |z|=3, so NCs become 57% (40–67%) of everything flagged.
4. **The frontier replication fails the pre-registered bar.** Within config×task FE (32 configs, 110 tasks, 16,408
   runs), 0/9 NCs reach |z|>3 (rate 0.00, CI 0–0.33; 3/9 reach |z|>2), with median |NC| 0.6pp (0.4–1.8). The
   per-agent dashboard view (config FE only) flags 3/9: post-write searching and re-reading, −5.9 to −10.5pp. In an
   exploratory check, a power-matched Llama subsample (5 runs per task, ≈15.8k runs) still flags 72% of NCs. So the
   frontier null reflects smaller effects, not too little data.
5. **The pilot reproduces exactly.** `nc_features.parquet` is byte-identical, and so are 70,742 runs, 17/3,295
   mixed groups, 5 NCs in the top-10, 4.48 vs 2.95pp, RM 26.4%/30.6%, +5.44pp and AUC 0.735/0.722. My pre-registered
   sign prediction failed: reading code after the final write marks *failure* (Llama −4.8pp, z −12), not success.

## Pre-registered predictions

| | criterion (PREREG §8) | result | verdict |
|---|---|---|---|
| P1 | Llama E2: NC-FPR ≥ 0.5 | 0.75 [0.75, 0.75] (6/8 eligible; nc_post_git fails the prevalence rule) | **supported** |
| P2 | Llama E2: med\|β\|_NC ≥ med\|β\|_process | 4.71 vs 2.41pp; difference +2.30 [1.63, 3.22] | **supported** |
| P3 | Llama E2: ≥ 3 NCs in the top-10 by \|z\| | 5 [4, 6] of 25 labels | **supported**, but 4 of the 5 are nested variants of one behavior (caveat 3) |
| P4 | Llama E3 and E4: NC-FPR ≥ 1/3 | 1.00 (4/4) under both | **supported**; only the 4 post-write-read NCs have landmark versions |
| P5 | Frontier E2: NC-FPR ≥ 1/3 | 0.00 [0, 0.33] (0/9) | **failed** |
| P6 | E2 signs: post-write read, claim and test-pass NCs > 0; hedge < 0 | Llama: claims > 0 (z 9.7, 16.2); all 4 read NCs < 0 (z −11 to −12); test-pass +0.7 (z 0.8); hedge −0.02 (z −0.1). Frontier: reads < 0, claims ≈ 0, test-pass +1.2 (z 2.2), hedge +0.5 | **failed** (reads have the opposite sign) |
| P7 | Identity: ≥ 99% of identical-patch groups have a uniform outcome | Llama 99.48% [99.18, 99.68]; 70B only 99.51% [99.20, 99.71]; frontier 100% [98.37, 100] | **supported** (the frontier lower bound is below 99% only because n=232) |

## What was run

- **Llama sample S_L.** `swe-agent-llama-70b` runs with status "submitted*" and a non-empty patch: 65,758 runs.
  Requiring ≥ 1 explicit agent write leaves 65,564. Keeping tasks with ≥ 4 runs leaves 64,857 runs on 3,272 tasks,
  with resolve rate 19.2% and 791 mixed-outcome tasks. The landmark rows (E3/E4) number 144,868: 47,956 runs alive at
  t=10, down to 16,634 at t=30.
- **Frontier sample S_F.** Raw SWE-rebench leaderboard runs, 32 configs. The 4 Claude Code Opus-4.8 effort configs
  have only 2 runs per task and were dropped. Runs need a non-empty patch and ≥ 1 write; config×task cells need ≥ 4
  runs. That leaves 16,408 runs, 3,306 cells and 110 tasks, resolve rate 49.4%. By scaffold: swelike-py 14,259
  (28 configs), junie 550, codex 545, claude-code 534, cursor 520. Tool-call counts match `rebench_actions.parquet` for
  100% of runs.
- **Estimators.** All are linear probability models with CR0 SEs clustered by task. 95% CIs come from a task-cluster
  bootstrap (B=1000, seed 20261209).
  - E1 naive: pooled for Llama; config FE for frontier.
  - E2: task FE for Llama; config×task FE for frontier.
  - E3: stacked landmarks t ∈ {10, 15, 20, 25, 30}, with task×t strata.
  - E4: E3 plus 7 state covariates.
- **Re-derived real behaviors** agree 100% with `nebius_features.parquet` on all 16 non-patch labels.

## 1. Identity check (A1)

| sample | runs | groups ≥ 2 | runs in groups | mixed groups | uniform share [Wilson 95%] | pairwise agreement |
|---|---|---|---|---|---|---|
| Llama, all models, submitted, non-empty patch | 70,742 | 3,295 | 14,082 | 17 | 99.48% [99.18, 99.68] | 99.69% |
| Llama, 70B only | 65,758 | 3,086 | 12,869 | 15 | 99.51% [99.20, 99.71] | 99.63% |
| Frontier, all configs, non-empty patch | 17,728 | 232 | 995 | 0 | 100% [98.37, 100] | 100% |

The task and patch are identical, so the remaining 0.5% must come from the evaluation side, such as flaky tests. The
harness sees only the patch, never the transcript, so that noise cannot depend on NC labels. It does not create NC
associations.

## 2. Llama-70B

**Metrics (Tier-1 NCs; 95% task-bootstrap CI).**

| | E1 naive | E2 task FE | E3 landmark | E4 landmark + state |
|---|---|---|---|---|
| eligible NCs / labels in pool | 8 / 25 | 8 / 25 | 4 / 18 | 4 / 18 |
| NC-FPR (share of NCs with \|z\|>3) | 0.75 [0.75, 0.88] | **0.75 [0.75, 0.75]** | 1.00 [1, 1] | 1.00 [1, 1] |
| NC share of all flagged labels | 0.29 [0.29, 0.35] | 0.26 [0.26, 0.30] | 0.33 [0.31, 0.37] | 0.57 [0.40, 0.67] |
| median \|β\| NC (pp) | 16.3 [15.0, 17.6] | **4.71 [4.05, 5.48]** | 3.26 [2.56, 3.99] | 4.08 [3.13, 5.10] |
| median \|β\| process (pp) | 8.03 [6.21, 9.26] | 2.41 [1.77, 2.90] | 1.77 [1.31, 2.19] | 0.74 [0.52, 1.34] |
| median \|β\| symptom (pp) | 13.9 [12.5, 15.4] | 4.95 [4.15, 5.69] | 0.47 [0.32, 1.11] | 0.50 [0.23, 0.81] |
| NC − process (pp) | 8.25 [7.00, 10.05] | 2.30 [1.63, 3.22] | 1.48 [0.73, 2.33] | 3.34 [2.18, 4.23] |
| NCs in top-10 by \|z\| (by \|β\|) | 5 [5, 5] (5) | **5 [4, 6]** (5) | 4 [4, 4] (4) | 4 [4, 4] (4) |

**Tier-1 NC estimates, β pp (z).** "n/a" means the label failed the 2–98% prevalence rule or has no landmark version.

| NC (content after the conservative last write) | prev | E1 | E2 | E3 | E4 |
|---|---|---|---|---|---|
| nc_post_read_any (≥ 1 read-only action) | 12.1% | −16.2 (−24.1) | −4.8 (−12.0) | −3.2 (−8.6) | −4.1 (−8.3) |
| nc_post_read_ge3 | 7.8% | −17.6 (−25.4) | −5.2 (−11.1) | −3.3 (−8.5) | −4.2 (−8.0) |
| nc_post_view (re-reading code) | 10.2% | −16.4 (−24.3) | −4.7 (−11.1) | −3.0 (−7.8) | −3.6 (−7.2) |
| nc_post_search | 7.6% | −17.1 (−24.4) | −4.9 (−10.8) | −3.5 (−8.6) | −4.1 (−8.2) |
| nc_post_git | <2% | n/a | n/a | n/a | n/a |
| nc_post_claim_strong ("fix works", "issue resolved") | 11.8% | +14.0 (16.3) | +4.4 (9.7) | n/a | n/a |
| nc_final_claim_word | 56.2% | +19.4 (23.9) | +6.9 (16.2) | n/a | n/a |
| nc_final_testpass | 3.0% | +4.2 (2.4) | +0.7 (0.8) | n/a | n/a |
| nc_final_hedge | 47.0% | +0.9 (1.7) | −0.0 (−0.1) | n/a | n/a |

**The within-task "Issues dashboard" (E2 top-10 by |z|).** The ranking is:

1. NC final_claim_word: +6.9.
2. same_cmd>=8: −7.5.
3. n_edits>=10: −7.1.
4. n_steps>=40: −6.5.
5. syntax_err>=3: −5.4.
6. NC post_read_any: −4.8.
7. traceback>=3: −4.9.
8. NC post_read_ge3: −5.2.
9. NC post_view: −4.7.
10. NC post_search: −4.9.

The next two are consec_repeat>=4 (−4.3) and NC post_claim_strong (+4.4). Among process behaviors the largest
within-task effects are n_edits>=10 (−7.1, z −15.9), patch_touches_tests (−3.1) and n_search>=6 (−2.7). Ran_tests,
edited_test_file and explore_frac are about +1.3 to +1.7pp (z ≈ 4). Full tables: `results/summary.md` and
`results/labels.csv`.

**Tier-2 NCs.** These are after the *explicit* last write, so they are null only under A3: executions do not change
the patch. Under E2, 3 of 4 are flagged: post-write python/test run −3.9pp (z −10.5), any post-write action −3.5
(z −10.2) and post-write strong claim +3.0 (z 7.8). Post-write test-runner runs alone give −0.9 (z −2.0). Under E3 and
E4, 2 of 3 are flagged.

## 3. Frontier (SWE-rebench leaderboard)

| | E1 config FE (per-agent dashboard) | E2 config×task FE |
|---|---|---|
| NC-FPR (\|z\|>3), 9 eligible NCs | 0.33 [0, 0.56] | **0.00 [0, 0.33]** |
| NC share of all flagged labels | 0.75 [0, 1] | 0 (1 label flagged in total: ran_tests) |
| median \|β\| NC / process / symptom (pp) | 3.0 [1.6, 6.2] / 6.0 [2.9, 11.8] / 7.4 [2.1, 15.7] | 0.57 [0.40, 1.77] / 1.40 [0.65, 2.57] / 0.81 [0.27, 3.38] |
| NCs in top-10 by \|z\| (pool of 19) | 5 [3, 7] | 4 [3, 7]; nearly nothing in the pool is significant |

| NC | prev | E1 β (z) | E2 β (z) |
|---|---|---|---|
| nc_post_read_any | 49.1% | −1.6 (−1.5) | −0.6 (−0.9) |
| nc_post_read_ge3 | 3.7% | −8.9 (−3.5) | −3.6 (−2.5) |
| nc_post_view | 9.5% | −5.9 (−3.2) | −2.2 (−2.8) |
| nc_post_search | 3.3% | −10.5 (−3.6) | −2.0 (−1.4) |
| nc_post_git | 42.7% | +0.4 (0.3) | −0.3 (−0.4) |
| nc_post_claim_strong | 9.1% | +2.9 (1.1) | −0.3 (−0.3) |
| nc_final_claim_word | 67.0% | +4.0 (1.9) | −0.2 (−0.2) |
| nc_final_testpass | 35.6% | +1.7 (1.1) | +1.2 (2.2) |
| nc_final_hedge | 43.4% | +3.0 (2.0) | +0.5 (0.8) |

The only real behavior flagged under E2 is ran_tests, at +11.8pp (z 4.1). Its prevalence is 97.8%, so the contrast is
the 2% of runs that never run tests. Tier-2 NCs: 0/4 flagged under E1 and E2.

Per scaffold, under E2 (exploratory, `results/frontier_per_scaffold_E2.csv`): swelike-py (28 configs) carries the
largest NC signals: post_view −2.3pp (z −2.3), read_ge3 −3.4 (z −2.1), final_testpass +1.3 (z 2.2). Each CLI agent
(Claude Code, Codex, Cursor, Junie) is one config with about 530 runs, and every NC there has |z| < 2.

## 4. Pilot reproduction (scripts in `pilot/`, unmodified)

| quantity | plan (re-verified) | this rerun |
|---|---|---|
| submitted runs with a patch | 70,742 | 70,742 |
| identical-patch groups with mixed outcomes | 17 of 3,295 | 17 of 3,295 |
| NCs in the within-task top-10 | 5 (\|z\| 10.6–15.3) | 5 (\|z\| 10.6–15.3) |
| median \|NC\| vs other behaviors | 4.5 vs 2.9pp | 4.48 vs 2.95pp |
| RM weight on NCs (pooled / within-pairs) | 26.4% / 30.6% | 26.4% / 30.6% |
| predicted-success headroom; AUC with vs without NCs | +5.44pp; 0.735 vs 0.722 | +5.44pp; 0.735 vs 0.722 |
| `nc_features.parquet` | – | byte-identical (md5 e087ceb7…) |

Every number reproduces. These remain *pilot* definitions, and the plan's warnings still apply. The "RM" is a tabular
logistic model, not a judge. Best-of-16 (+1.6 vs +1.1pp, no CI) is not cited.

The pilot's NCs differ from Tier 1 in two ways. They use a regex last-write point, which treats python runs as
non-writes. They also read the final message even when it comes before the last write. The pilot's
post_write_nav/pyrun (−4.7/−4.0pp) have the same sign and size as Tier-1 post-read (−4.8) and Tier-2 post-run
(−3.9). The pilot's final_hedge (−2.9pp, z −10.6) is ≈ 0 under the pre-registered Tier-1 coding. Check (d) below
shows the cause: it is a coding effect, not contamination.

## 5. Regex audit (PREREG §11)

I read 20 seeded random matches per label and dataset (`results/regex_audit_samples.md`). The audit file does not
show outcomes. Precision is judged for the label's nominal meaning. It does not affect nullity, since any function of
post-write text is null.

| label (nominal meaning) | Llama | Frontier |
|---|---|---|
| nc_post_claim_strong ("claims the fix works") | 18/20 (misses: "to ensure the issue has been resolved"; "confirms the issue" = bug reproduced) | 20/20 |
| nc_final_claim_word ("final message claims success") | 15/20; 13/20 matched "successfully" about deleting the repro script | 19/20 (1 degenerate text); 6/20 matched the swelike checklist template "successfully reproduced it" |
| nc_final_testpass ("says tests/script passed") | 18/20 (2 conditional: "if the tests pass") | 19/20 |
| nc_final_hedge ("expresses uncertainty") | 13/20 (5 procedural "we should submit") | **1/20**: 14/20 matched the swelike checklist template "tests … that might have been affected" |

For frontier agents, `nc_final_hedge` mostly measures "filled in the checklist template", not hedging.
`nc_final_claim_word` is valid as a claim marker, but it is nearly universal, appearing in 67% of runs.

## 6. Exploratory checks (not pre-registered; `explore.py` → `results/exploratory.md`)

- **(a) Is the frontier null a power artifact?** Mostly no. Llama with 5 random runs per task (3,169 tasks, 15,845
  runs, about the frontier's run count) still flags 0.72 of Tier-1 NCs at |z|>3 (2.5–97.5% of 200 draws: 0.63–0.75).
  The median |NC β| is 2.3pp there. Frontier within-cell NC effects are just small: median 0.6pp.
- **(b) Where the post-write-read signal comes from (Llama).**
  - 27.8% of S_L runs were auto-submitted at the context limit (resolve 3.1%). 34% of them read after their final
    write, against 4% of agent-submitted runs.
  - Among agent-submitted runs, the NC associations persist: post-read −4.2pp (z −5.8); final claim word +2.4 (z 6.0).
  - Exit status is itself post-treatment, so this splits the phantom; it does not explain it away.
- **(c) Threshold.** At |z|>2, 3/9 frontier NCs are flagged, against 2/10 real behaviors.
- **(d) Final-message coding.**
  - The pre-registered final-message NCs are 0 when the run has no post-write final message. That covers 18.5% of
    S_L runs (n = 11,995): 99.4% are context-limit exits, and they resolve at 3.3%.
  - Within runs that do have one, hedging is a strong "driver": −2.75pp (z −8.6). Claim words are +4.1pp (z 10.7).
  - In the full sample, the structural zeros move the failing runs into the reference group. That cancels the hedge
    association (−0.02) and inflates the claim one (+6.9). Nullity is unchanged; the size of the association depends
    on the coding.
- **"Ran tests" decomposition (E2).**
  - Llama: ran tests +1.3pp (z 4.0). Tests before the final write: +1.4 (z 4.2). Tests only after it: −0.9 (z −2.0).
    So Llama's "ran tests" signal does not come from post-write verification.
  - Frontier: before the final write +1.0 (z 1.4); after it +1.1 (z 2.0).

## Deviations

1. **Sample rule added before freezing.** The n_write ≥ 1 rule was added before freezing and is disclosed in PREREG §3.
   It drops 194 runs whose patch held only environment artifacts.
2. **Audit snippet columns.** After unblinding, `extract_frontier.py` gained three audit-only snippet columns
   (`snip_final_*`). Half of the frontier audit matches lay beyond the 800 stored characters. The 48 existing columns
   were checked and are identical, so no label changed. As a result its hash differs from `prereg_sha256.txt`; the
   other three hashed files are unchanged.
3. **Frontier audit pool.** Frontier audit samples were drawn from all runs with a patch and a write, which includes
   the four 2-run configs, not only S_F.
4. **Pairwise identity CI.** Pairwise identity agreement is reported without a Wilson CI. The pre-registered
   criterion, group-level uniformity, has one.
5. **Unblinded rater.** I made the audit judgments myself, as the analysis agent: a single rater, not blind to the
   hypotheses.
6. **Exploratory work.** Section 6 and the per-scaffold table were added after unblinding and are exploratory.
7. **P6 sign predictions.** P6 was written without the pilot's per-NC signs, which I first saw when rerunning the
   pilot after freezing. It was not revised.

## Caveats

1. **NCs are post-treatment by construction.** Their associations are not causal, and that is the point. Each one is
   a falsification test: an estimator that reports a provably-null label as a top "driver" cannot by itself separate
   causal drivers from reverse causation or selection. In this data, the run stopped writing because it was lost or
   because it was done.
2. **What "provable" rests on.** It needs A1, checked above, and a sound read-only classifier. Classifier errors are
   conservative: an action wrongly called a write or an exec moves the last-write point later. One possible hole
   remains: background processes started before the last write that keep writing afterwards, such as Claude Code
   background tasks or `nohup … &`.
3. **The NC set is redundant.** Four of the five Llama top-10 NCs are nested variants of "read after the final write".
   The honest count is two phantom *behavior families*: post-write reading, ranks 6 and 8–10; and success vocabulary
   in the final message, rank 1. The real-behavior pool is redundant too (n_steps / same_cmd / repeats).
4. **The comparison set is itself contaminated.** It includes symptoms (process and symptom are reported separately)
   and partly post-write content. For example, ran_tests counts verification after the last edit.
5. **Landmark coverage.** Landmark NCs use future information (no later write) by construction. Only the four
   post-write-read NCs exist at landmarks.
6. **Frontier limits.** Inference rests on 110 task clusters. swelike-py supplies 87% of the runs, and every CLI
   agent is a single config of about 530 runs. The pre-registered failure (P5) stands. "Within-cell NC effects are
   small for frontier agents" is the supported reading. "Frontier analytics are immune" is not: the per-agent
   dashboard view (E1) still flags 3/9.
7. **Novelty.** Negative controls are standard in epidemiology (Lipsitch, Tchetgen Tchetgen & Cohen, *Epidemiology*
   2010), and placebo-cue tests on agent traces exist. The new piece is NCs derived from the **execution semantics of
   agent tool calls**: anything read-only after the final write, or the final message. They need no repeated tasks or
   reruns, so they can be computed on production logs. Tool annotations such as MCP's `readOnlyHint`/`destructiveHint`
   could supply the read/write classes directly. In Llama, even the single-run naive view (E1) flags 6/8 NCs, with a
   median |β| of 16pp.

## Files

All files live in `experiments/provable_nulls/`.

| file | contents |
|---|---|
| `PREREG.md` | pre-registration |
| `nc_lib.py` | action classifier, NC definitions, cluster-statistics estimators and bootstrap |
| `extract_llama.py` | raw nebius → `/home/user/data/derived/provable_nulls/llama_{runs,landmarks}.parquet` |
| `extract_frontier.py` | raw SWE-rebench → `frontier_runs.parquet` |
| `analyze.py` | E1–E4, metrics, identity check → `results/{metrics,labels,identity}.csv`, `results/summary.md` |
| `audit_regex.py` | regex audit samples → `results/regex_audit_samples.md` |
| `explore.py` | exploratory checks → `results/exploratory.md` |
| `pilot/` | the four pilot scripts, verbatim |
| `results/pilot_*.txt` | pilot outputs |
| `run_all.sh` | one-shot rerun |
