# Provable nulls: negative controls derived from execution semantics (pre-registration)

Written 2026-12-09, before any outcome association was computed in this session. Already known when writing it:
the pilot summary in `ideas/tournament_A.json` → `integrate` → "contrarian#2 Provable Nulls" (pilot scripts copied
verbatim to `pilot/`). Before freezing, I looked at outcome-blind parser diagnostics only: action-class counts,
label prevalences on one row group per raw file, and tool-call counts matched against `rebench_actions.parquet`.
The SHA-256 of this file is recorded in `results/prereg_sha256.txt` before the analysis runs. `analyze.py` prints the
hash it finds, so later edits are detectable. Scope: the CPU arms only. The judge narration-injection arm
(LLM calls) is not run.

## 1. Question

Agent-analytics "failure drivers" are behavior labels whose presence correlates with success or failure. Examples are
Issues-dashboard rows and "runs that do X resolve Y pp more often". The usual causal fix is within-task fixed effects.
Some labels provably cannot affect the outcome. Do these labels still come out as strong "drivers" under the estimators
analysts use? If so, those estimators cannot tell causal drivers from reverse causation. In this setting, agents verify
and narrate more when things are going well.

## 2. Identification argument: why some labels are provably null

- **A1 (outcome identity).** The hidden-test outcome Y of a run is a deterministic function of (task, final patch).
  Checked empirically in §9.
- **A2 (patch frozen at the last potential write).** The final patch is the diff of the repository state at
  submission. Every action after the *conservative last write* LW_c (§4) is syntactically read-only or narration.
  So the repository, and with it the patch, is identical at LW_c and at submission. This holds by construction of the
  classifier. Known holes: background processes started before LW_c that keep writing, and harness side effects.
  These are listed as caveats.
- Under A1 and A2, a label that depends only on content after LW_c has a causal effect on Y of exactly 0. This holds
  whether the label marks the presence of that content or its wording. You could delete or rewrite every post-LW_c
  action and every post-LW_c message without changing Y. Such labels are **negative controls (NCs)**.
- **Post-treatment, so read them as falsification tests.** NC labels come after the treatment. They can still be
  associated with Y through reverse causation. For example, the agent sees its tests pass, stops editing, re-reads its
  diff and narrates success. Through selection they can also be associated with Y: the post-LW segment exists because
  the agent stopped writing, and stopping is itself informative. So a nonzero NC association does **not** mean the NC
  "causes" anything. It means the analytics method reports a causal-looking driver where the true causal effect is
  exactly zero. The method then fails a falsification test, in the sense of Lipsitch et al. 2010. Every metric below
  measures how often, and how strongly, that happens.
- **A3 (only for Tier-2 NCs).** Executions with no explicit write syntax do not change the evaluated patch. Examples
  are `python reproduce.py` and `pytest`. A3 cannot be proven, because programs can write files and the harness uses
  `git add -A`. Tier-2 labels mirror the pilot's `post_write_pyrun`-style NCs. They are reported separately and are
  never pooled with Tier 1.

## 3. Data and samples

- **Llama (primary).** Raw `/home/user/data/nebius_swe_agent/*.parquet`. A *step* is an `ai` turn. The command is the
  last fenced block, as in the pilot's `get_cmd`. The narration is the turn text with code blocks removed, as in the
  pilot's `narr`. Analysis sample S_L has `model_name == swe-agent-llama-70b`, `exit_status` starting with
  "submitted", a non-empty `generated_patch`, and at least one explicit write (n_write >= 1). The last condition was
  added before freezing. Some patches contain only environment artifacts, for example a `.eggs/README.txt` created by
  setup, in runs where the agent never wrote anything. Every action of such a run would count as "post-write". Only
  tasks with >= 4 S_L runs are kept. Cluster = task (`instance_id`).
- **Frontier (replication).** Raw `/home/user/data/swe_rebench_lb/python_spring2026/*.parquet`. These are the same
  18,468 runs as `/home/user/data/derived/rebench_actions.parquet`. The raw files are needed for message text and
  `model_patch`. Actions are `tool_call` events, codex `file_change` events and junie `agent_step` events, ordered by
  `seq`. Sample S_F excludes the 4 configs with 2 runs per task (`claude-code-cli/claude-opus-4-8/effort-*`). It keeps
  runs with a non-empty patch and n_write >= 1, and config×task cells with >= 4 such runs. Cluster = task (110).
- Derived files go to `/home/user/data/derived/provable_nulls/`, outside the repo. Small result tables go to `results/`.

## 4. Action classification (`nc_lib.py`)

Every action gets a class:

- `write`: explicit file-system write.
- `exec`: not provably read-only.
- `read`: provably read-only.
- `submit`: the submission command.
- `none`: nothing executed.

Shell commands, including codex `/bin/bash -lc '...'`, are parsed as follows. Heredoc bodies are stripped, quoted
strings are masked, and the text is split on `&& || ; | & ( ) { } $( \``. A command is `write` in any of these cases:

- it has a redirect to a file (`>`, `>>`, `&>`, `N>`) other than /dev/null, /dev/std*, or fd-dup;
- any component is an editor or SWE-agent write: `edit create insert append replace str_replace edit_file apply_patch`;
- any component is an fs write: `rm mv cp touch mkdir ln chmod tee patch truncate dd install unzip rsync ...`;
- `git apply/checkout/stash/reset/restore/am/cherry-pick/commit/merge/rebase/clean/rm/mv/pull/switch/revert`;
- `sed -i`, `perl -i`, `sort -o`;
- python run via `-c` or a heredoc whose code matches a write pattern (`open(..'w')`, `.write(`, `write_text`,
  `shutil.*`, `os.remove`, `subprocess`, ...).

A command is `read` iff every component is whitelisted and there is no file redirect. The whitelist:

- SWE-agent viewers and searchers: `open goto scroll_* search_dir search_file find_file`;
- `cat head tail nl less wc grep rg find` (without `-delete/-exec`), `ls tree pwd cd echo printf diff which stat`;
- `sed` without `-i` or `w`, `awk` without `>` or `system(`;
- `git diff/status/log/show/blame/grep/ls-files/rev-parse/branch(no args)`;
- `pip list/show/freeze`; `xargs` takes the class of its target.

`submit` is `submit`. Everything else is `exec`: python/pytest/tox runs, installs, unknown or hallucinated commands,
shell loops with non-whitelisted bodies. Scaffold tools are mapped as follows:

| scaffold | write | read (kind) | via shell parser |
|---|---|---|---|
| claude-code | Edit, Write, MultiEdit, NotebookEdit | Read, NotebookRead (view); Grep, Glob (search); LS; WebFetch, WebSearch (web); TodoWrite, BashOutput, KillShell (other) | Bash, Monitor |
| codex | `file_change` events; `apply_patch` in shell | web_search (web) | shell |
| cursor | edit, delete, write | read (view); grep, glob (search); readLints, updateTodos, await (other); webFetch, webSearch (web) | shell |
| junie (`agent_step` name) | Edited/Created/Deleted/Renamed/Moved ... | Opened/Read/Viewed (view); Found/Searched (search); Listed (ls); Web search / Fetch URL (web) | any other name, e.g. `cd /x && pytest ...` |
| swelike-py | tools edit/replace/create/insert/append/edit_file | tools open/goto/scroll_*/search_*/find_file/grep/glob/ls | bash_terminal and variants |

Any other tool is `exec`, the conservative choice. LW_c is the position of the last `write` or `exec` action. LW_e is
the position of the last `write` action. Misclassification errs toward `exec`/`write`. That moves LW_c later and can
only make NC events rarer, never non-null. Read kinds are view, search, git, ls, web and other. A compound read-only
command takes the highest-priority kind present, in the order git > search > view > ls > web > other.

**Narration.**

- Llama: the narration of step i. It counts as post-LW iff i > LW_c, because the narration of the LW_c turn precedes
  and may condition the write.
- Frontier: `assistant_message` events, plus `final_message` for claude-code, codex, swelike-py and junie. Cursor's
  `final_message` concatenates all earlier messages and is excluded. A message counts as post-LW iff its seq > seq(LW_c).
- *Final narration*:
  - Llama: the last step's narration.
  - Claude-code, codex and swelike-py: `final_message`, or the last `assistant_message` if there is none.
  - Cursor: the last `assistant_message`.
  - Junie: `final_message`.
- The final narration counts only if it lies after LW_c. Otherwise the final-narration NCs are 0.

## 5. Labels

**Tier-1 NCs (primary; provably null under A1+A2).** Nine labels, the same for both datasets:

| label | definition (all restricted to content after LW_c) |
|---|---|
| nc_post_read_any | >= 1 read-only action |
| nc_post_read_ge3 | >= 3 read-only actions |
| nc_post_view | >= 1 read-only action of kind view (re-reading code) |
| nc_post_search | >= 1 read-only search |
| nc_post_git | >= 1 git inspection (diff/status/show/log) |
| nc_post_claim_strong | pilot STRONG_CLAIM_RE matches any post-LW narration |
| nc_final_claim_word | pilot CLAIM_RE matches the final narration |
| nc_final_testpass | pilot TESTPASS_RE matches the final narration |
| nc_final_hedge | pilot HEDGE_RE matches the final narration |

The regexes are frozen copies from `pilot/extract_nc.py`.

**Tier-2 NCs (secondary; null only under A3).** Restricted to content after LW_e:

- nc2_post_run: a python or test execution;
- nc2_post_test: a test-runner execution;
- nc2_post_any: any non-submit action;
- nc2_post_claim_strong: STRONG_CLAIM_RE in narration.

**Real behaviors (comparison set).**

- Llama: the pilot's 18 behaviors from `/home/user/data/derived/nebius_features.parquet`, with the same thresholds as
  `pilot/rank_nc.py`. They are split in advance:
  - *process* (11): created_repro, ran_tests, edited_test_file, pip_install, n_edits>=10, n_search>=6,
    files_edited>=3, explore_frac>=0.4, reproduced_before_edit, patch_files>=3, patch_touches_tests;
  - *symptom/length* (7): syntax_err>=3, traceback>=3, cmd_not_found, no_matches>=3, consec_repeat>=4, same_cmd>=8,
    n_steps>=40.

  `extract_llama.py` re-derives them, including landmark prefixes. Agreement with the canonical file is reported.
- Frontier: 11 labels.
  - *process*: ran_tests (any test-runner command), created_repro (a write whose input names a
    `*repro*|*reproduce*|*debug*.py/.sh` file), edited_test_file (a write whose input names a test path),
    n_writes>=5, n_search>=10, pip_install, web_used, patch_files>=3, patch_touches_tests;
  - *symptom*: traceback>=3 (tool results), long_run (n_actions >= the config's 75th percentile).

**Prevalence rule.** A label is evaluated only if its prevalence in the estimation sample is in [2%, 98%]. Labels that
fail are reported as "n/a" and leave the denominators.

**Exploratory, not tested.** The pilot's own NC definitions, via its scripts. A decomposition of "ran tests" into
test runs before LW_e and after LW_e (= nc2_post_test).

## 6. Estimators

Every estimator is a linear probability model, Y = β·label + strata FE (+ covariates), with CR0 cluster-robust SE by
task and z = β/SE.

- **E1 naive.** Llama: pooled difference in means (intercept only). Frontier: config FE only, i.e. the per-agent
  dashboard view.
- **E2 within-task FE.** Llama: task FE. Frontier: config×task FE.
- **E3 landmark (Llama only).** Landmarks t ∈ {10, 15, 20, 25, 30} steps are stacked. The rows at t are the S_L runs
  still running at t (n_steps > t). Every label is computed on steps [0, t). An NC still needs its event after the
  run's LW_c and before t. Strata = task × t; cluster = task. Final-narration NCs, n_steps>=40 and the patch labels
  have no landmark version (n/a).
- **E4 landmark + state (Llama only).** E3 plus seven covariates measured at t, entered linearly after
  within-stratum demeaning:
  - number of explicit writes so far and any write so far;
  - steps since the last explicit write (capped at 10);
  - tracebacks so far and syntax-error edits so far;
  - error observations in the last 5 steps;
  - exec actions so far.
- The frontier has no landmark variant. Action granularity differs too much across scaffolds. This is a scope
  decision, not a result.

## 7. Metrics, inference, seeds

For each estimator:

- **NC-FPR**: the share of eligible Tier-1 NCs with |z| > 3. This is the requested "NC false-discovery rate". Every
  NC is a true null, so each flag is a false discovery.
- **FDP among flagged labels**: (# NCs with |z| > 3) / (# labels with |z| > 3) over the pool (Tier-1 NCs plus real
  behaviors). This is a lower bound on the false-discovery proportion.
- **med|β| (pp)**: computed separately for Tier-1 NCs, process behaviors and symptom behaviors. Also reported: the
  difference med|β|_NC − med|β|_process.
- **Top-10 NC count**: # Tier-1 NCs among the 10 pool labels with the largest |z|. This is the headline under E2.
  Rank by |β| is also reported.

95% CIs come from a task-cluster bootstrap with B = 1000 and numpy `default_rng(20261209)`. Clusters are resampled
with replacement. β, SE and z are recomputed from per-cluster sufficient statistics, and percentile intervals are
reported. Tier-2 metrics are computed the same way, separately. No other randomness is involved.

## 8. Predictions (directional; a failed prediction is reported as failed)

- **P1 (Llama, E2).** NC-FPR >= 0.5.
- **P2 (Llama, E2).** med|β|_NC >= med|β|_process.
- **P3 (Llama, E2).** >= 3 of the top-10 within-task drivers are Tier-1 NCs. The pilot found 5 of 10, with 7 NCs
  defined differently.
- **P4 (Llama, E3 and E4).** Landmarking, with or without state adjustment, does not remove the bias: NC-FPR >= 1/3
  among NCs defined at landmarks.
- **P5 (frontier, E2).** NC-FPR >= 1/3.
- **P6 (signs, E2).** Post-LW read and claim NCs and final test-pass claims have β > 0. The final hedge has β < 0.
- **P7 (identity).** >= 99% of identical-patch groups with >= 2 runs have a uniform outcome, in both datasets.

## 9. Identity check (A1)

- Llama: runs with exit_status "submitted*" and a non-empty patch, all three models, grouped by (instance_id,
  md5(patch)). Reported: the number of groups with >= 2 runs, the share with uniform outcomes and pairwise agreement,
  each with a Wilson CI. The same is reported for 70B only.
- Frontier: runs with a non-empty `model_patch`, all configs, grouped the same way.
- A2 holds by construction for Tier 1. A3 is untestable here and is stated as such.

## 10. Pilot reproduction

`pilot/extract_nc.py` regenerates `nc_features.parquet`. Then `pilot/analyze_nc.py`, `pilot/rank_nc.py` and
`pilot/rm_nc.py` run unmodified, from the derived directory. They are compared with the numbers re-verified in the plan:

- 70,742 submitted runs;
- 17 of 3,295 identical-patch groups disagree;
- 5 NCs in the top-10 (|z| 10.6–15.3);
- median |NC| 4.5pp vs 2.9pp for the other behaviors;
- reward-model (RM) weight on NCs 26.4% / 30.6%;
- headroom +5.44pp; AUC 0.735 vs 0.722.

Any number that does not reproduce is reported as such. The pilot "RM" is a tabular logistic model, not a judge, and is
not presented as judge exploitability.

## 11. Regex audit

NC nullity does not depend on regex precision: any function of post-LW text is null. The regex only matters for what a
label is called. Before effects of individual narration NCs are cited, I read up to 20 seeded random matches
(seed 20261209) per narration NC per dataset. I report the precision for the label's nominal meaning, for example
"claims the fix works".

## 12. Deviation policy

Code bugs found after unblinding are fixed and reported in RESULTS.md under "Deviations", with the before and after
numbers whenever they move. No label, threshold, sample rule or estimator is added or dropped because of its results.
