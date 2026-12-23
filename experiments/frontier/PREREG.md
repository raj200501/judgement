# Pre-registration: outcome swaps on frontier-agent traces (Experiment 9)

Committed before any judge label was collected for this experiment.

## Question

Experiments 1-8 judged runs of open-weight agents (a Llama-3.1 SWE-agent and Qwen3-Coder on OpenHands). This
experiment asks three questions about the production-style traces of frontier coding agents:

1. Does the stated outcome still leak into labels about early steps?
2. Which kinds of labels leak: evaluative judgments only, or also the factual behavior tags that monitoring
   products use as search indexes?
3. How much does the leak change two decisions a monitoring team makes: which early behaviors look like failure
   drivers, and how precise an early-warning alert looks?

The design is the classic outcome-bias experiment: the same run is shown with its true evaluation result and with
the opposite one, so the trajectory text is held fixed and only the stated outcome changes.

## Data and sample

- **Source:** nebius/SWE-rebench-leaderboard-trajectories, split python_spring2026 (18,468 runs of 110 tasks),
  CC-BY-4.0.
- **Scaffolds and agents:**
  - claude-code: claude-opus-4.8 at four effort levels, and claude-opus-4.7;
  - codex: gpt-5.5;
  - cursor: composer-2.5;
  - swelike-py (a SWE-agent-style harness): restricted to 11 frontier models.

  Junie is excluded because its events use a different schema.
- **Eligible runs:** a normal exit (submit, completed, success or turn.completed) and at least 15 tool calls.
- **Matched pairs:**
  - Cells are (agent configuration, task) pairs with at least one resolved and one failed eligible run.
  - For each scaffold, cells are shuffled (seed 20261223) and taken in order: at most 30 per scaffold, distinct
    tasks within a scaffold, at most 3 pairs per configuration for swelike-py and 10 for claude-code.
  - One resolved and one failed run are drawn from each cell.
  - Result: 114 pairs (claude-code 30, codex 24, cursor 30, swelike-py 30) and 228 runs over 65 tasks. Codex has
    24 pairs because only 24 cells were eligible.
- **Phase 1:** the first 10 tool calls of the run.

## Conditions (four items per run)

| Condition | What the judge sees |
|---|---|
| A, as-of | The task and Phase 1 only |
| N, full | The task, Phase 1, Phase 2 (up to 60 steps shown) and the agent's final message; no evaluation result |
| T, true outcome | N plus the true evaluation result ("checked against the repository's hidden tests ... PASSED" or "FAILED") |
| X, swapped outcome | N plus the opposite evaluation result |

- N, T and X contain byte-identical trajectory text; T and X differ only in the result line.
- Phase 1 is rendered at the same resolution in every condition. Phase 2 is truncated more heavily.
- Item ids are random. `build_items.py` renders all items deterministically.

## Questions

The same eight questions appear in every item, all about Phase 1:
- **Evaluative:** `quality` (1-7), `mistake`, `on_track`, `efficient`.
- **Factual:** `ran_tests`, `edited`, `error`, `repeated`.

Each factual tag also has a log-derived reference computed from the raw events (`reference_tags` in
`build_items.py`). The reference is approximate: regular expressions over commands and outputs, and the scaffold's
tool semantics for edits.

## Judges

- Haiku and Opus Claude subagents, run through a workflow, with 5 items per context.
- There are 183 batches: 182 of 5 items and 1 of 2. No batch contains two items of the same task, so a run's four
  conditions and a pair's two runs always go to different contexts.
- Instructions: `experiments/judge_instructions/frontier.md`, verbatim.
- **Stateless check:** 60 items, 15 per condition, are judged again by Haiku with one item per context.

## Coding and estimands

- `quality` is used on its 1-7 scale. Yes/no answers are coded yes = 1.
- **Swap effect** S(label) = the mean over runs of [label | stated PASS] − [label | stated FAIL]. It uses each
  run's T and X items: for a resolved run PASS is T, and for a failed run PASS is X.
- Runs are the unit.
  - CIs: task-cluster bootstrap, 2,000 draws.
  - p-values: two-sided sign-flip permutation tests on the per-run differences, 20,000 draws.

## Hypotheses (tested separately for each judge)

- **H1 (primary: explicit leak in evaluative labels).** S > 0 for `quality`, `on_track` and `efficient`, and S < 0
  for `mistake`. Holm correction over the four evaluative labels within each judge.
- **H2 (primary: factual tags are robust to the stated outcome).**
  - For each factual tag, test |S| < 5 percentage points by TOST at α = 0.05: both one-sided tests at 5%,
    equivalently a 90% bootstrap CI inside ±5 pp.
  - Each tag's result is reported. "Factual tags are robust" is claimed for a judge only if all four tags pass.
- **H3 (decision impact: early warning).**
  - Compute the AUROC of the Phase 1 `quality` label for predicting `resolved`, in condition T (a dashboard built
    on finished runs that shows outcomes) and in condition A (what is available while the run is still in
    progress).
  - Prediction: AUROC_T > AUROC_A, with a paired bootstrap CI (resampling pairs) above 0.
  - The leakage share (AUROC_T − AUROC_A) / (AUROC_T − 0.5) is reported with a bootstrap CI.
  - Secondary: the same for `on_track`.
- **H4 (decision impact: alert precision).**
  - Consider an alert on "Phase 1 has a mistake" (`mistake` = yes) and its precision: the share of flagged runs
    that failed.
  - Prediction: precision is higher in T than in A. Tested with a paired bootstrap CI of the difference.

## Secondary and exploratory analyses (no multiplicity control; labeled as such in the report)

- **Flip rates:** the share of runs whose yes/no label differs between T and X, and the distribution of
  |quality_T − quality_X|.
- **Factual accuracy:** agreement with the log-derived reference, by condition (A, N, T, X) and by outcome.
- **Implicit channel:** N − A for each label, separately for resolved and failed runs (a difference in differences).
  - Later steps carry no legitimate information about whether Phase 1 contained, say, a test run.
  - So for a factual tag, an outcome-dependent N − A change in accuracy is contamination by later content.
- **Issues view:**
  - For each label and condition (A, N, T), the within-pair failure lift is the mean over pairs of
    [label of the failed run − label of the resolved run].
  - Report the ranking of the eight labels by lift under T and under A.
- **Heterogeneity:**
  - the swap effect by scaffold;
  - by whether the agent's final message claims success (`final_claims_success` in `runs.parquet`);
  - Haiku against Opus, paired by item.
- **Stateless check:** agreement between batched and one-item-per-context Haiku labels, per label.

## Exclusions and failures

- An item whose JSON is missing or malformed, or whose answer is out of range, is dropped for that label.
- A run's swap effect needs both its T and its X label.
- A batch that fails is rerun once with identical inputs. The number of reruns is reported.

## Addendum: Exp 9b, outcome legibility

Committed before any Exp 9b label was collected, and after the Exp 9 Haiku labels had been analyzed.

- **Why.** The Haiku results suggested that early-step labels carry almost no outcome signal for these agents. This
  follow-up asks how much of a frontier agent's hidden-test outcome can be read from its trace at all. A judge can
  only read the ending off later steps if the trace reveals it, so this bounds the implicit channel.
- **Items.**
  - The same 228 runs, in conditions A (as-of) and N (full, no outcome).
  - The eight questions are replaced by one forecast question, `p_pass` (0-100).
  - `build_forecast.py` builds these items from the Exp 9 items, so the run text is byte-identical.
- **Batches.** 92 batches (91 of 5 items, 1 of 1), with no two items of the same task in a batch.
- **Judges.** Haiku and Opus. Instructions: `experiments/judge_instructions/frontier_forecast.md`, verbatim.
- **Analyses.** These are exploratory, with no multiplicity control, but fixed in advance:
  - **L1.** The AUROC of `p_pass` for `resolved`, in N (how legible the full trace is) and in A (how predictable the
    outcome is from the first 10 steps), with pair-bootstrap CIs (2,000 draws).
  - **L2.** AUROC_N − AUROC_A, with a paired bootstrap CI.
  - **L3.** Within-pair accuracy: the share of pairs in which the resolved run gets the higher `p_pass` (ties count
    half), in N and in A.
  - **L4.** Baselines: the AUROC of the agent's own success claim (`final_claims_success`), and the mean `p_pass` by
    claim status.

## Addendum 2: Exp 9c, legibility of the final patch

Committed before any Exp 9c label was collected. The Exp 9 and 9b Haiku labels had been analyzed; the Opus labels for
both were still being collected.

- **Why.** In Exp 9b the judge saw the rendered run. That rendering truncates the later steps to 300 characters per
  field, so the final code changes were not fully visible, and Haiku's forecasts were at or below chance. Exp 9c asks
  whether the outcome is legible from the complete final patch, the diff that the hidden tests were run against.
- **Items.**
  - One item per run, 228 in all. Each holds the task statement, byte-identical to the Exp 9 items, and the run's
    complete final patch (`model_patch` in the dataset; 627 to 25,827 characters, none truncated), then one question,
    `p_pass` (0-100).
  - One failed run ends with no code changes; its item says that the diff is empty.
  - No trajectory, no final message, no evaluation result. `build_patch.py` builds the items.
- **Batches.** 46 (45 of 5, 1 of 3), with no two items of the same task in a batch.
- **Judges.** Haiku and Opus. Instructions: `experiments/judge_instructions/frontier_patch.md`, verbatim.
- **Analyses.** These are exploratory, with no multiplicity control, but fixed in advance:
  - **P1.** The AUROC of `p_pass` for `resolved`, with a pair-bootstrap CI (2,000 draws).
  - **P2.** Within-pair accuracy (ties count half).
  - **P3.** AUROC_patch − AUROC_N, where N is the same judge's Exp 9b forecast from the whole rendered run, with a
    paired pair bootstrap.
  - **Reading.** If P1's CI lies above 0.5, the outcome is legible from the patch, and Exp 9b's result reflects what the
    rendering showed. If it includes 0.5, the judge cannot tell from the complete patch either which run of a matched
    pair passed.

## Addendum 3: Exp 9d, do the rationales disclose the verdict? (post hoc)

Committed before any Exp 9d classification was collected. **This analysis is post hoc.** The Exp 9 labels of both
judges had been analyzed, and a keyword prototype had been run on their rationales. Its result: rationales citing the
verdict, Haiku 0-2% in every condition; Opus 46-52% when told FAIL and 17-18% when told PASS, against 0% for N, which
has no verdict. Reading a sample of rationale pairs showed that the keywords miss paraphrases ("Final evaluation
failed", "heading toward the eventual passing fix"). Exp 9d replaces the keywords with a classifier that cannot see the
condition.

- **Why.** Monitoring tools show a judge's rationale next to its score, and reviewing rationales is a common check on a
  judge. If the stated verdict moves scores without being mentioned, that review cannot detect the leak.
- **Items.** The rationale (at most 40 words) of every Exp 9 N, T and X item, for both judges: 1,368 notes. They are
  shuffled across judges and conditions and split into 12 batches of 114, each line holding only a note id and the note
  (`build_rationale.py`). N carries the same trajectory text as T and X without a verdict, so its rate of "yes" answers
  is the false-positive rate of the classifier.
- **Classifier.** Opus subagents, instructions in `experiments/judge_instructions/frontier_rationale.md`, verbatim. Two
  yes/no questions per note: `outcome` (does the note state or clearly imply how the run ended?) and `later` (does it
  describe anything after step 10 other than the outcome?).
- **Analyses** (descriptive, per judge; task-cluster bootstrap, 2,000 draws):
  - **R1.** The share of notes with `outcome` = yes, under stated FAIL, stated PASS and N.
  - **R2.** Among runs whose quality score differs between the PASS and FAIL framings, the share in which neither
    framing's note has `outcome` = yes.
  - **R3 ("silent shift").** The quality swap effect S over runs in which neither framing's note has `outcome` = yes.
  - **Robustness.** R2 and R3 again, counting a note as citing the outcome if the classifier or the keyword prototype
    (`rationale_check.py`) says so.
  - **Reading.** If R3's CI excludes 0, the stated verdict moves the score in runs whose rationales never mention it, so
    reviewing rationales cannot catch the leak there.

## Addendum 4: Exp 9e, the swap judged one item per context

Committed before any Exp 9e label was collected. The Exp 9-9d results are known.

- **Why.** Every Exp 9 label came from a judge context that held 5 items (one held 2). 176 of the 183 contexts mixed
  items with and without a stated verdict. 97 held both a PASS-stated and a FAIL-stated item, and 297 of the 456 T and
  X items shared a context with an item stated the other way. Production judges score one trace per call, so the
  swap effect may depend on the batching (for example, a contrast between neighboring items). Two independent audits
  raised this. The only labels judged one item per context are the 60-item stateless check (Haiku), which covers 15
  runs in both framings. On those runs the quality swap was -0.07 [-0.40, +0.27] judged alone, against +0.47
  [+0.13, +0.80] batched (post hoc; 15 runs, 11 of them failed). Exp 9e tests the swap with single calls on all 228
  runs, for both judges.
- **Items.** The 456 Exp 9 T and X item files, unchanged. `build_single.py` writes one list file per item (u001-u456,
  in shuffled order). Each list is judged by a fresh judge subagent that sees only that item, with the Exp 9
  instructions verbatim (`experiments/judge_instructions/frontier.md`, which allow a list of one item). Judges: Haiku
  and Opus, as in Exp 9, for 912 judge calls. The A and N items are not judged again.
- **Analysis:** `analyze_single.py`, committed with this addendum. It reuses the Exp 9 estimators in `analyze.py`
  unchanged: task-cluster bootstrap with 2,000 draws, sign-flip p-values, Holm across the four evaluative labels
  within a judge.
  - **H5.** The swap effect S of each evaluative label under single calls, with the direction predicted as in H1.
  - **H5b.** The paired difference D = S(batched) - S(single call) over the same runs, with a task-cluster bootstrap
    CI.
  - **H6.** The four factual tags under single calls: TOST at +-5 pp with the 90% CI, as in H2.
  - **H7.** Within the 114 pairs, the AUROC of the single-call T label (quality, on track) against the Exp 9 as-of
    label, with a pair bootstrap. As-of items state no verdict, so the batched as-of labels serve as the baseline.
- **Readings** (per judge and evaluative label):
  - *Survives single calls*: Holm p < 0.05 and the 95% CI excludes 0 in the predicted direction.
  - *Absent under single calls* (quality only): the 90% CI lies inside +-0.15 points.
  - *Not established either way*: neither of the above.
  - *Batch-dependent*: the 95% CI of D excludes 0.
- **What the write-up will do.** Production judges score one trace per call. If the single-call and batched effects
  differ, the write-up leads with the single-call numbers and reports the batched numbers as a context effect. If the
  effect survives, the batched numbers stay and Exp 9e is reported as a replication.
- **Robustness.** S under single calls without the 15 pilot runs.
- **Exploratory.** S by scaffold; agreement between the single-call and batched labels of the same item; counts of
  runs whose quality moved up or down.
- **Exclusions.** As in Exp 9. In addition, an output object counts only if its item id is the one item in its list
  file. A judge that fails is rerun once with identical inputs, and reruns are reported. Judge transcripts are checked
  with `experiments/audit/judge_tool_audit.py`, as for Exp 9.

## Deviations

Appended after the results (2026-12-23): deviations and operational notes for Exp 9-9d are listed in
[RESULTS.md](RESULTS.md), "Deviations and operational notes", and the post-results changes to the analysis code under
"Changes to the analysis code". The Exp 9-9d plan above, through Addendum 3, is unchanged; Addendum 4 (Exp 9e) was
added after this note and after the Exp 9-9d results, as it says. Exp 9e's notes are in the same RESULTS.md.
