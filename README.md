# Free experiments hidden in agent logs

**Show an LLM judge the same agent run as passed instead of failed, and it rates the run's first steps higher, while
factual tags about those steps do not move.** This repository measures that on public traces of frontier coding agents
(Claude Code, Codex, Cursor and a SWE-agent-style harness) and of an open-weight SWE-agent, where the scores shift even
when no verdict is stated. It
shows what the leak does to monitoring decisions, and it provides label-free checks built from the logs themselves.

It is research on Judgment Labs' thesis that production agent data is the highest-signal source for improving agents:
what goes wrong when you mine that data with LLM judges and behavior analytics, and what the logs themselves offer to
catch it. The data are public (CC-BY), the judges are Claude models run as Claude Code subagents, and no paid API was
called. Every judge experiment was pre-registered before its labels were collected, except one post hoc check of the
judges' rationales (Exp 9d), labeled as such.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/swap_dark.svg">
  <img alt="Swap effects on frontier-agent traces. Left: showing the same run as PASS instead of FAIL raises the judge's 1-7 quality score for steps 1-10, by +0.32 (Haiku) and +0.86 (Opus) with five items per judge call and by +0.21 and +0.74 with one item per call. Right, one item per call: Opus also calls the steps on track 25 points more often and mistaken 9 points less often, while factual yes/no tags about the same steps stay within about ±5 percentage points." src="figures/swap_light.svg" width="100%">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/auroc_dark.svg">
  <img alt="AUROC for passing in 114 matched pairs. Left: the early quality score beats chance only when the judge saw the true verdict (Opus 0.78, Haiku 0.58). Right, forecasts with no verdict: both judges at chance from steps 1-10; Opus above chance from the whole run (0.59) and the final patch (0.67), Haiku not; success words in the agent's last message and task difficulty at chance within pairs, while task difficulty alone reaches 0.88 on unmatched runs." src="figures/auroc_light.svg" width="100%">
</picture>

## Findings

**Frontier coding agents** (Exp 9-9e: 114 matched pairs, each one passed and one failed run of the same task by the
same agent; Haiku and Opus judges; [results](experiments/frontier/RESULTS.md)):
1. **Same trace, flipped verdict.** Showing a run as PASS instead of FAIL raises the judge's 1-7 quality score for its
   first 10 steps by **+0.21** (Haiku) and **+0.74** (Opus), each item judged in its own call; with five items per
   call, as first run, it was +0.32 and +0.86, so batching adds to the leak. On these traces the stronger judge leaks
   more (an exploratory comparison; on the Llama twins below, Opus moved less than Haiku when told the verdict, +0.23
   vs +0.57): Opus also calls the same steps on track 25 pp more often and mistaken 9 pp less often. Factual yes/no
   tags about the same steps (ran tests, edited a file, hit an error, repeated a command) barely move: all pass a
   pre-registered ±5 pp equivalence test, except Haiku's "repeated a command" under single calls, which misses by a
   hair (−2.2 pp, 90% CI [−5.05, +0.84]).
2. **A dashboard illusion.** On matched pairs, early quality "predicts" passing only when the judge saw the verdict: AUROC
   **0.78** with it and **0.50** as-of, which is what a live monitor sees (Opus; Haiku 0.58 and 0.47). With verdicts
   shown, failed runs score 0.82 points lower on early quality than the passing run of their pair (Opus; Haiku 0.24),
   which makes early quality the top "failure driver"; as-of the gap is +0.01 (Haiku +0.10; an exploratory ranking).
3. **The outcome is not legible from the first steps.** With no verdict, neither judge can tell from steps 1-10 which
   run of a pair passed (forecast AUROC 0.50 Haiku, 0.51 Opus). Opus partly can from the end of the run: 0.59 from the
   whole run as rendered (later steps shortened, so the final patch is not fully visible) and 0.67 from the complete
   final patch (Haiku 0.44, below chance, and 0.53). Its early-step labels still do not reflect that until it is told
   (quality AUROC 0.49 without the verdict, 0.78 with it), and showing the whole run without the verdict does not
   detectably shift early quality with the outcome. For these agents the only leak detected on quality is the stated
   verdict.
4. **Reading the judge's rationale does not reliably catch it** (post hoc). Haiku's rationales almost never mention the
   verdict. Opus's often do, but in the 66 runs where neither of its two notes mentions it, quality still moves
   **+0.42 [+0.30, +0.56]**; those runs carry 14% of Opus's total shift, and 36% if a reviewer reads only the note
   written with the true verdict. One classifier made the call, and silent runs are selected by the judge's own
   behavior.

**Open-weight agents, where twins allow exact tests** (Exp 1-8 and the judge-free studies: a Llama-3.1 SWE-agent, and
in Exp 5 Qwen3-Coder on OpenHands):
5. **Identical steps, different scores.** Two runs whose first steps issue the same commands and see the same outputs,
   shown to the judge as byte-identical text, get different scores for those steps on average depending on how each
   run ended, even when no verdict is shown (470 twin pairs: Haiku +0.19, Opus +0.26 on the 1-7 scale). A stronger
   judge leaks too, and stripping the agent's narration or telling the judge to ignore the outcome leaves a
   significant leak (Haiku). Rendering the run only up to the labeled step (as-of) removes it by construction.
6. **Phantom drivers without any judge.** Failed runs are longer, so a coin-flip label is a significant "failure driver"
   in 200 of 200 draws even with within-task fixed effects. Landmark contrasts flag it in 2 of 200. Behaviors that
   provably cannot change the outcome, such as success words in the final message, top the Llama agent's driver list
   (for frontier agents these effects are small within config × task, 0 of 9 flagged, but a per-agent view with config
   controls only still flags 3 of 9, at −5.9 to −10.5 pp).
7. **A free causal referee.** Sibling runs that share a history and then sample different actions are natural
   experiments. For the Llama agent their effect estimates are calibrated on held-out tasks (slope 0.90-0.96, against
   0.14 for dashboard estimates; the held-out target is itself a branch-point estimate, so this shows the estimates
   transfer across tasks), and they show that writing a reproduction script first, as the agent's prompt instructs,
   lowers its resolve rate by 4.4 pp compared with searching the code, at the decision points where it chooses between
   the two (Llama-3.1-70B, 394 nodes). For a stronger agent (Qwen3-Coder on OpenHands) the reproduce-first contrast
   could not be tested (at most 2 decision nodes); its branch effects were small (every contrast with at least 30 nodes
   within ±4 pp) and its class effects did not transfer to held-out tasks (slope 0.07 ± 0.30).

## What to change in an agent-monitoring pipeline

| If you... | Do this | Evidence |
|---|---|---|
| score process quality on finished traces | Render each label as-of: judge step *t* from the prefix up to *t*. Here it also halved judge input (17K vs 35K characters per item). | Exp 1, 4, 6-9 |
| trust an evaluative judge in production | Run an outcome-swap audit: judge each run twice, with the verdict stated both ways. With 228 runs the CIs were ±0.11 on a 1-7 score and ±7 pp on a yes/no label (about ±0.16 and ±10 pp with 100 runs). | Exp 9 |
| batch several traces into one judge call | Judge each trace in its own context: five items per call made Opus's swap effect larger by +0.12 [+0.01, +0.21]. | Exp 9e |
| review judge rationales as a safeguard | Do not rely on it: the verdict moved scores in runs whose rationales never mention it. | Exp 9d (post hoc) |
| need searchable labels on finished traces | Prefer factual tags (ran tests, edited, hit an error): they barely moved with the verdict (within ±5 pp, except one Haiku tag under single calls). | Exp 9, 9e |
| validate a judge against outcomes | Use matched pairs (same task, same agent). On unmatched samples, task difficulty alone gives AUROC 0.88-0.96. | Exp 9b, [difficulty check](experiments/frontier/results/difficulty_shortcut.md) |
| rank failure drivers or issue impact | Use landmark contrasts: they remove exposure-length phantoms but also shrink real harms (35-52% of a planted −5 pp harm recovered), so a landmark zero is weak evidence of no harm. Check any driver method against provable-null negative controls (landmarks could not be validly tested against them here). | [§4](REPORT.md#4-judge-free-phantom-drivers) |
| want a causal check on a judge or rubric | Score it against branch-point natural experiments in your own logs. | [§5](REPORT.md#5-natural-experiments-the-referee-and-what-it-found) |

## Run the checks on your own traces

`hindsight_audit/` is a small Python package (Python 3.10+, numpy and pandas; pyarrow to read parquet files) with a
command-line tool. It reads OpenTelemetry GenAI spans (including judgeval's `judgment.*` attributes), ATIF
trajectories, SWE-rebench runs and plain chat logs; the OpenTelemetry, judgeval and ATIF mappings are tested on
synthetic fixtures only, not on real exports.

```bash
pip install "git+https://github.com/raj200501/judgement"
hindsight-audit demo    # synthetic runs: twin and swap audits flag a leaky judge, landmarks clear a coin-flip label,
                        # branch nodes recover a planted effect (about 1 s)
```

On your own traces:

```bash
hindsight-audit convert --from otel traces.json -o runs.jsonl --outcome-key app.success --task-key app.task_id
hindsight-audit asof runs.jsonl -k 10 -o asof10.jsonl   # what a live monitor sees: steps 1-10, no outcome
hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv   # each run twice, verdict stated both ways
hindsight-audit swap-audit labels.csv --key swap_key.csv  # after your judge labels each item in its own call
hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200   # phantom-driver check
```

What each check needs:

| Check | Needs | Command |
|---|---|---|
| As-of views of any run | Any logs | `asof` |
| Outcome-swap audit of a judge | Any logs; your judge runs twice per run | `swap-items`, `swap-audit` |
| Landmark contrasts with a coin-flip placebo | Any logs with step order | `landmark` |
| Provable-null negative controls | Logs whose tools can be classed as read or write | `negative_control_scan` (Python API) |
| Twin invariance audit | Repeated runs of the same task | `twins`, `twin-audit` |
| Branch-point natural experiments | Repeated runs that share a history, then diverge | `branches` |

Traces from judgeval: `judgment.*` span attributes are read directly, and `--run-key judgment.session_id` makes each
session one run. The [package README](hindsight_audit/README.md) covers trajectory twins, branch-point natural
experiments, the trace format and the judgeval mapping.

## Read more

- **[REPORT.md](REPORT.md)**: the full write-up, with every number, its pre-registration, the corrections, the novelty
  check and the limitations. `page/index.html` is the same report as one self-contained web page.
- **[experiments/frontier/RESULTS.md](experiments/frontier/RESULTS.md)**: the frontier-agent experiments.

| Experiment | Question | Folder |
|---|---|---|
| Exp 1-2 | Twin outcome-swap audit; does rubric mining confabulate prefix differences? | `experiments/hindsight/` |
| Exp 3 | Do outcome-blind judges pick the causally better action? | `experiments/decisions/` |
| Exp 4 | How much of a realistic dashboard's early-warning signal is leakage? | `experiments/dashboard/` |
| Exp 5 | Natural experiments on a second, stronger agent (Qwen3-Coder, OpenHands) | `experiments/replication_openhands/` |
| Exp 6-7 | The implicit channel (no verdict shown), same-outcome placebo twins, narration vs observations; Opus replication | `experiments/implicit/` |
| Exp 8 | Does telling the judge to ignore the outcome work? | `experiments/debias/` |
| Exp 9-9e | Outcome swaps on frontier coding agents; can judges read the outcome from the trace (9b) or the final patch (9c); do their rationales show the leak (9d, post hoc); does the swap survive one item per judge call (9e)? | `experiments/frontier/` |
| Immortal steps | Exposure-length phantom drivers and the landmark fix | `experiments/immortal/` |
| Provable nulls | Negative controls from execution semantics | `experiments/provable_nulls/` |

## Repository layout

| Path | What it is |
|---|---|
| `REPORT.md`, `page/` | The write-up, and its single-page HTML edition with the script that builds it |
| `hindsight_audit/` | The toolkit: trace adapters, as-of views, outcome-swap and twin audits, landmark contrasts, negative controls, branch-point natural experiments, with tests |
| `experiments/` | One folder per experiment: `PREREG.md`, item builders, analysis scripts, `results/` |
| `experiments/labels/` | Every raw judge label joined to its item key (`export_labels.py`) |
| `experiments/judge_instructions/` | The judge instructions, verbatim |
| `experiments/audit/`, `experiments/CORRECTIONS.md` | Claims audits, the judge-integrity audit, and statistical corrections from the red team |
| `figures/` | The figures above and the script that draws them from committed results |
| `research/`, `ideas/` | Process record: literature notes, novelty checks, red-team reviews, and how the experiments were chosen. Paths under `/tmp/claude-0/...` in these notes point to the original session's scratch space and were not preserved; every number in the report is recomputed by committed code |

## Reproducing

- **Data:** the public Hugging Face datasets below, all CC-BY-4.0, downloaded to `/home/user/data`:
  nebius/SWE-agent-trajectories to `nebius_swe_agent/` (the 12 train parquet shards),
  nebius/SWE-rebench-openhands-trajectories to `openhands/` and nebius/SWE-rebench-leaderboard-trajectories to
  `swe_rebench_lb/python_spring2026/` (the Python spring-2026 shards). Extraction scripts write to `derived/`, and
  each judge experiment keeps its items and raw judge outputs under `/home/user/data/<experiment>/`.
- **Python:** 3.11+ with numpy, pandas, pyarrow, scipy, scikit-learn and statsmodels (matplotlib for `figures/`;
  markdown-it-py and mdit-py-plugins for `page/`).
- **Judge experiments:** each `build_*.py` renders judge items deterministically from the data (seeds are in the
  scripts). Judges ran as Claude subagents that read item files and wrote JSON; their instructions are in
  `experiments/judge_instructions/`. Each `analyze*.py` reproduces its tables from the raw outputs under
  `/home/user/data/<exp>/`, not from the committed exports: `experiments/labels/` holds the same labels joined to
  their item keys, for reuse without the data.
- **No-LLM pipelines:** `experiments/immortal/run_all.sh` and `experiments/provable_nulls/run_all.sh` rerun end to end
  on CPU (set `PYTHON` to an interpreter with the dependencies), as does `experiments/frontier/difficulty_shortcut.py`.
- **Pre-registration:** each judge experiment's `PREREG.md` was committed before its labels were collected. The commit
  times are in the git history; the first-label times come from the judge output files and transcripts
  (`experiments/frontier/RESULTS.md` lists them for Exp 9-9e). Deviations are appended to each plan or listed in the
  folder's `RESULTS.md`. The immortal-steps and provable-nulls plans list pilot associations that were already known;
  the pilot folders (`experiments/pilot/`, `experiments/temporal_pilot/`) were not pre-registered.

## Data and attribution

All agent trajectories come from three public datasets published by Nebius on Hugging Face under
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/):
- [nebius/SWE-agent-trajectories](https://huggingface.co/datasets/nebius/SWE-agent-trajectories)
- [nebius/SWE-rebench-openhands-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories)
- [nebius/SWE-rebench-leaderboard-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories)

The trajectories themselves are not redistributed here. Files under `experiments/` contain material derived from them:
instance ids, step indices, run outcomes, short quoted commands, short excerpts of agent messages (the regex audit
samples in `experiments/provable_nulls/results/`), and judge labels and rationales written about rendered
trajectories. Two gated datasets (TRAIL, SWE-chat) were not used.
