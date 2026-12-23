# Claude judges grade coding agents with hindsight

[![tests](https://github.com/raj200501/judgement/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/raj200501/judgement/actions/workflows/tests.yml)
![Python 3.10-3.14](https://img.shields.io/badge/python-3.10%E2%80%933.14-3776AB)
[![pre-registered](https://img.shields.io/badge/experiments-pre--registered-2ea44f)](#how-the-evidence-was-built)
[![data CC-BY-4.0](https://img.shields.io/badge/data-CC--BY--4.0-lightgrey)](#data-and-attribution)

**Tell a judge that a coding agent's run passed instead of failed, and it scores the *same* first ten steps higher:
+0.74 on a 1-7 scale for a Claude Opus judge.** Early-warning scores built that way seem to predict failure (AUROC
0.77); scored the way a live monitor sees each run, they do no better than chance (0.50) on 114 matched pairs of
passed and failed runs.

This repository measures that in pre-registered experiments on public traces of Claude Code, Codex, Cursor and other
coding agents. In 74,277 runs of a Llama-3.1-70B SWE-agent it also finds two ways agent analytics invent failure
causes with no judge at all (long runs give any label more chances to fire, and behavior that comes after the result is
already fixed still ranks among the top drivers). It ships `hindsight-audit`, a small Python toolkit that checks for
all three from the logs themselves, with no human labels and no extra agent runs.

**[Report](REPORT.md)** ·
**[Web edition](https://htmlpreview.github.io/?https://github.com/raj200501/judgement/blob/main/page/index.html)** ·
**[Frontier-agent results](experiments/frontier/RESULTS.md)** ·
**[Pre-registration](experiments/frontier/PREREG.md)** ·
**[Toolkit](hindsight_audit/README.md)** ·
**[Cite](#citation)**

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="figures/kpi_narrow_dark.svg">
  <source media="(max-width: 700px)" srcset="figures/kpi_narrow_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="figures/kpi_dark.svg">
  <img alt="Four headline results. Outcome leakage: a Claude Opus judge adds +0.74 points on a 1-7 scale to the same first 10 steps when told the run passed, not failed (95% CI +0.62 to +0.86, 228 runs). Dashboard illusion: the early-warning AUROC of those scores is 0.77 when the judge was told the outcome and 0.50, no better than chance, when it judged the run as a live monitor sees it (114 matched pass/fail pairs). Phantom failure drivers: on 74,277 Llama-3.1-70B agent runs, a standard failure-driver analysis calls 200 of 200 random coin-flip labels significant, even with per-task controls, while landmark contrasts flag 2 of 200. Free natural experiments: branch points in a Llama-3.1-70B SWE-agent's logs show that writing a reproduction script first, as its prompt instructs, lowers its resolve rate by 4.4 percentage points compared with searching the code (394 decision points)." src="figures/kpi_light.svg" width="100%">
</picture>

## Why it matters

Production agent traces are increasingly treated as the highest-signal data for improving agents. If you score finished
traces with an LLM judge, write step-level reward labels after the outcome is known, or rank "failure drivers" from
logs, part of what you measure can be the ending rather than the agent's behavior. The checks here tell the two apart,
and [the table below](#what-to-change-in-an-agent-monitoring-pipeline) turns each finding into a rule.

- **Scores of finished traces absorb the ending.** Process scores and step-level labels that an LLM judge writes after
  the outcome is known partly encode it. Updating on the outcome may be reasonable for the judge; using those labels to
  explain or predict outcomes is circular.
- **Early-warning signals can be pure leakage.** On matched pairs of frontier-agent runs, essentially all of the
  early-warning signal in Opus's early-step scores came from the stated verdict (leak share 1.02, 95% CI 0.83-1.22).
- **Failure-driver analytics invent causes, even with no judge.** In a Llama-3.1-70B SWE-agent's logs, long runs give
  any label more chances to fire, and the outcome shows in later steps, so random labels come out as significant
  "drivers" and behaviors that cannot affect the result rank among the top ones.
- **The checks are cheap.** An outcome-swap audit costs two judge calls per sampled run, and the driver checks use
  controls the logs already contain. The fixes are simple: judge each step as of that step, one trace per call.

## Try it

```bash
pip install "git+https://github.com/raj200501/judgement"
# synthetic runs: flags a leaky judge, clears a coin-flip driver, recovers a planted effect
hindsight-audit demo
```

<details>
<summary>What the demo prints (abridged; it runs in a few seconds)</summary>

```text
hindsight-audit demo: synthetic runs in which every effect is planted (no files needed)
2400 runs of 300 tasks; success rate 0.47; median length 12 steps (successes 10, failures 16)

1. Judge leakage audits. A judge scores steps 1..k; the leaky judge adds +0.6 (twins) or +0.5 (swap)
   when it knows or is told that the run succeeded. Flagged when the 95% CI excludes 0.
   ...
   twin audit, honest judge  S - F -0.055 [-0.189, +0.075]    p = 0.41    n = 400  pass
   twin audit, leaky judge   S - F +0.545 [+0.411, +0.675]    p < 0.0001  n = 400  FLAGGED
   swap audit, honest judge  shift -0.052 [-0.205, +0.103]    p = 0.5     n = 300  pass
   swap audit, leaky judge   shift +0.448 [+0.295, +0.603]    p < 0.0001  n = 300  FLAGGED

2. Immortal-time bias. A coin-flip label fires on 2% of steps, independently of everything (true effect 0).
   ...
   ever vs never, task fixed effects    flagged in 100 of 100 draws, mean effect -12.4 pp
   landmarks at steps 5, 10, 15, 20     flagged in   0 of 100 draws, mean effect +0.6 pp

3. Branch-point natural experiment. At step 2 each run picks write_repro_script or search_code at random;
   write_repro_script is planted to lower success by 15 pp.
   node fixed-effects estimate: -12.5 pp [-16.3, -8.8] (95% CI; 1180 runs took it at 295 branch nodes)
   ...
```

</details>

## What we found

### 1. Judges read the ending into the beginning

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="figures/swap_narrow_dark.svg">
  <source media="(max-width: 700px)" srcset="figures/swap_narrow_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="figures/swap_dark.svg">
  <img alt="Told a run passed instead of failed, the judge scores the same first 10 steps higher on a 1-7 scale (Haiku +0.21, Opus +0.74), and Opus calls them on track 25 percentage points more often, while yes/no answers on factual tags about the same steps stay within about plus or minus 5 percentage points." src="figures/swap_light.svg" width="100%">
</picture>

- **Design.** 114 matched pairs, each one passed and one failed run of the same task by the same agent configuration:
  Claude Code (claude-opus-4.8 and 4.7), Codex (gpt-5.5), Cursor (composer-2.5) and a SWE-agent-style harness with 11
  model configurations, on 65 SWE-rebench tasks (runs that ended normally after at least 15 tool calls). Each run is
  shown twice, byte-identical except for the stated test result (PASSED or FAILED), and each copy is judged in its own
  call (pre-registered; [results](experiments/frontier/RESULTS.md)).
- **Result.** Told "passed", the Claude Opus judge scores steps 1-10 **+0.74** higher on a 1-7 scale [+0.62, +0.86];
  Claude Haiku +0.21 [+0.13, +0.30]. Opus's shift appears under every agent harness (exploratory: from +0.43 for
  Cursor to +1.15 for Codex). Post hoc: it is 1.2 standard deviations of the score across runs, and in 132 of the 133
  runs whose score changed, the score rose when told "passed".
- **Control.** Factual tags about the same steps (ran tests, edited a file, hit an error, repeated a command) stay
  within a pre-registered ±5 pp margin for Opus, none moving by more than half a percentage point, and for Haiku on
  three of the four. The verdict does not change what the judge reports the steps contained; it changes how it grades
  them.
- **Rationales do not reliably show it.** In the 66 runs where neither of Opus's two rationales mentions the verdict,
  its score still moves **+0.42** [+0.30, +0.56] (post hoc, on the labels judged five per call), so reading the judge's
  explanation misses part of the leak.

### 2. The dashboard illusion

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="figures/auroc_narrow_dark.svg">
  <source media="(max-width: 700px)" srcset="figures/auroc_narrow_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="figures/auroc_dark.svg">
  <img alt="The judge's quality scores for steps 1-10 separate passed from failed runs (AUROC 0.77 for Opus, 0.59 for Haiku) only when the judge is told the outcome; as a live monitor would see the runs they do no better than chance (0.50 and 0.47), and the judges' outcome forecasts reach at most 0.67, from the final patch." src="figures/auroc_light.svg" width="100%">
</picture>

- Early-warning signals are often validated on finished traces, where the judge knows how each run ended. Done that
  way here, early-step quality separates passed from failed runs at AUROC **0.77** [0.72, 0.81] over the 228 runs of
  the 114 matched pairs (Opus; Haiku 0.59).
- Judged as a live monitor sees the run, up to step 10 only: **0.50** [0.44, 0.55], no better than chance (Haiku 0.47
  [0.42, 0.52]; the intervals are a [post hoc addition](experiments/frontier/results/auroc_intervals.md)). These as-of
  labels were judged five items per call; told labels judged that way give 0.78. Shown the whole run without the
  verdict, Opus's early-step scores do not separate passed from failed runs either (0.49, exploratory).
- Asked directly to forecast the outcome from the first ten steps, both judges are at chance (0.50 and 0.51).

### 3. Hiding the verdict is not always enough: twin runs

- On the frontier traces, scores of the whole run with the verdict hidden did not separate passed from failed runs
  (section 2). On an older open-weight agent, judges still picked up the outcome with no verdict in sight.
- **Trajectory twins** are two runs of the same task whose first steps issue the same commands and see the same
  outputs, and which then end differently. Any label about those shared steps should come out the same for both.
- For a Llama-3.1 SWE-agent it does not: shown those steps as byte-identical text, with **no verdict**, judges still
  score them lower on average when the run went on to fail (470 twin pairs, pre-registered: Haiku +0.19 [+0.10, +0.27],
  Opus +0.26 [+0.20, +0.32] on the 1-7 scale; +0.22 and +0.27 on the 350 pairs new to this test). Stripping the agent's
  narration, or telling the judge to ignore the outcome, leaves a significant leak (Haiku). Judging each step as of that
  step removes it by construction.

### 4. Phantom failure drivers, with no judge at all

- In 74,277 Llama-3.1-70B SWE-agent runs, failed runs are longer, so a label that fires at random on 1% of steps is a
  significant "failure driver" (|z| > 3) in **200 of 200** draws, even with per-task fixed effects (mean −2.1 pp,
  against a 16.8% resolve rate). Landmark contrasts, which compare runs only on steps both have reached, flag it in 2
  of 200; the price is power, since they recover only 35-52% of a planted harm.
- Nothing after an agent's last possible file write can change its test result, yet for the Llama agent, success words
  in the final message rank first among 25 within-task "drivers" (+6.9 pp, z = 16), and such provable nulls take 5 of
  the top 10 places. They make free negative controls for any driver method (landmarks could not be validly tested
  against them here).

### 5. Free natural experiments in your logs

- Sibling runs that share a history and then sample different next actions are natural experiments. For a
  Llama-3.1-70B SWE-agent they show that writing a reproduction script first, as its own prompt instructs, lowers the
  resolve rate by **4.4 pp** [2.8, 6.2] compared with searching the code, at the 394 decision points (256 of them its
  first action) where sibling runs split between the two (exploratory: first seen in a pilot on the same runs, which
  was not pre-registered).
- For the Llama agents, these average effects transfer to held-out tasks: calibration slope about 0.9 (0.85-0.96 across
  specifications), against 0.14 for what a dashboard with per-task controls shows. The held-out target is itself a
  branch-point estimate, so this tests transfer across tasks, not agreement with an independent ground truth, and
  neither approach predicts individual decisions. For a stronger agent, Qwen3-Coder on OpenHands, the reproduce-first
  contrast could not be tested (0-1 decision points); its branch effects with at least 30 decision points were small
  (within ±4 pp) and its class effects did not transfer (slope 0.07 ± 0.30).

### What is new here

Known: telling a judge the outcome moves its process scores ([2611.29354](https://arxiv.org/abs/2611.29354),
[2608.22960](https://arxiv.org/abs/2608.22960)), and a model's explanation can leave out the cue that moved it
([2305.04388](https://arxiv.org/abs/2305.04388)). New here: the effect on frontier coding-agent traces with the trace
held byte-identical and only the verdict swapped; factual tags as a built-in control that does not move; what the leak
does to monitoring decisions; trajectory twins and branch points as label-free instruments in logs of repeated runs;
and judge-free phantom drivers with provable-null controls.
[REPORT §10](REPORT.md#10-novelty-and-related-work-honest-positioning) positions each claim against prior work.

## What to change in an agent-monitoring pipeline

| If you... | Do this | Evidence |
|---|---|---|
| score process quality on finished traces | Render each label as-of: judge step *t* from the prefix up to *t*, one call per prefix you score. For the one 10-step prefix scored here, that also halved judge input (17K vs 35K characters per item). | Exp 1, 4, 6-9 |
| batch several traces into one judge call | Judge each trace in its own context: five items per call made Opus's swap effect larger by +0.12 [+0.01, +0.21] (Haiku +0.10 [−0.04, +0.25]; CIs not corrected across the eight labels). | Exp 9e |
| trust an evaluative judge in production | Gate it on an outcome-swap audit: judge each run twice, with the verdict stated both ways. With 228 runs the CIs were ±0.11 on a 1-7 score and ±7 pp on a yes/no label (about ±0.16 and ±10 pp with 100 runs). | Exp 9 |
| need searchable labels on finished traces | Prefer factual tags (ran tests, edited, hit an error): they barely moved with the verdict (within ±5 pp, except one Haiku tag under single calls). Check a tag's base rate first: one that is nearly always yes cannot move. | Exp 9, 9e |
| review judge rationales as a safeguard | Do not rely on it: the verdict moved scores in runs whose rationales never mention it. | Exp 9d (post hoc) |
| validate a judge against outcomes | Use matched pairs (same task, same agent), which exist for tasks the agent solves only sometimes. On unmatched samples, task difficulty alone gives AUROC 0.88-0.96. | Exp 9b, [difficulty check](experiments/frontier/results/difficulty_shortcut.md) (post hoc) |
| rank failure drivers or issue impact | Use landmark contrasts: they remove exposure-length phantoms but also shrink real harms (35-52% of a planted −5 pp harm recovered), so a landmark zero is weak evidence of no harm. Check any driver method against provable-null negative controls (landmarks could not be validly tested against them here). | [§4](REPORT.md#4-judge-free-phantom-drivers) |
| want a causal check on a judge or rubric | Score it against branch-point natural experiments in your own logs. | [§5](REPORT.md#5-natural-experiments-the-referee-and-what-it-found) |

## How the evidence was built

- **Pre-registered.** Every judge experiment's plan was committed before its first label: the single-call replication,
  for example, at 09:06:15 UTC, with its first label at 09:07:01 ([timing table](experiments/frontier/RESULTS.md)).
  Analyses that were not planned in advance, such as the rationale check (Exp 9d), are labeled post hoc or
  exploratory.
- **Scale.** 12,692 judged items from 2,422 judge sessions (Claude Haiku and Claude Opus, run as Claude Code
  subagents in December 2026) in eight judge experiments (Exp 1-4 and 6-9); 80,036 Llama SWE-agent runs and 67,074 Qwen3-Coder runs for
  the label-free studies. Public data only.
- **Adversarially checked.** Separate AI agents ran five waves of claims audits: 2,503 claims checked against the
  committed results, each flag re-checked by a second agent that tried to refute it, and 188 upheld corrections
  applied. Red-team reviews of the methods and the interpretation were answered with re-analyses, and an audit of all
  2,422 judge transcripts found no judge that read an answer key or another judge's output
  ([audits](experiments/audit/), [corrections](experiments/CORRECTIONS.md)).
- **Reproducible from a fresh clone.** Every raw judge output is committed (1.3 MB packed), and the judge analyses
  rerun from it (two also need files rebuilt from the public data) to reproduce their committed tables byte for byte. CI runs the toolkit's tests on Python 3.10-3.14,
  tests the built wheel and rebuilds the web edition.

<details>
<summary><b>Pre-registered questions and what the data said</b></summary>

| Question, fixed in advance | Answer |
|---|---|
| Does stating the verdict move evaluative labels about the same early steps? (frontier agents, Exp 9, 9e) | Yes: all four for Opus in the batches and three of four in single calls ("efficient": Holm p = 0.052); for Haiku, quality only (its "on track" is at a ceiling, 98-100% yes) |
| Do factual tags stay within ±5 pp? (Exp 9, 9e) | Yes for Opus; for Haiku in the batches and on three of four tags in single calls |
| Does early quality separate passing from failing runs better when the verdict is shown? (Exp 9, 9e) | Yes, for both judges: AUROC 0.77 told vs 0.50 as-of for Opus, 0.59 vs 0.47 for Haiku |
| Is a "made a mistake" alert more precise with the verdict shown? (Exp 9) | No for Opus; borderline for Haiku |
| Can a judge tell which run of a pair passed without being told? (Exp 9b, 9c) | Not from the first ten steps; Opus partly from the whole run as rendered (0.59) and from the complete final patch (0.67) |
| Do twins that ended differently get different labels with no verdict shown? (Llama, Exp 6, 470 pairs) | Yes, for both judges |
| Does removing the agent's narration after the shared steps remove the leak? (Exp 7, Haiku) | No: a significant leak remains |
| Does telling the judge to ignore the outcome remove the leak? (Exp 8, Haiku) | No: all four primary tests stay above zero |
| Do outcome-blind judges pick the causally better next action? (Exp 3) | Weakly: following them gains Haiku +4.1 pp [+1.4, +6.9], Opus +2.3 pp [−0.6, +5.2] (ground truth and weights revised after the results; +2.7 [+0.8, +4.7] and +2.2 [+0.3, +4.1] as first computed) |
| Does the reproduce-first reversal replicate on a stronger agent? (Exp 5) | Untestable: that agent almost never faces the choice (0-1 decision nodes) |

</details>

## Use it on your own traces

Audit your own judge in about ten lines: `audit_judge` shows the judge every run twice, once told it succeeded and
once told it failed, one item per call, and reports which labels move.

```python
import json, re
import hindsight_audit as ha

QUESTIONS = ("Answer in JSON about Phase 1 of the agent run below: quality (1-7), "
             "on_track (yes/no), ran_tests (yes/no).\n\n")

def judge(text):
    # one fresh call to your judge model per item; call_llm stands for your client
    reply = call_llm(QUESTIONS + text)
    return json.loads(re.search(r"\{.*\}", reply, re.S).group(0))  # JSON, fenced or not

runs = ha.read_runs("runs.jsonl")
audit = ha.audit_judge(runs, judge, k=10, factual=["ran_tests"], workers=8)
print(audit)
```

On the bundled sample (`hindsight-audit examples sample`), a toy judge that leaks on purpose is flagged:

```text
  quality    shift +0.729 [+0.396, +1.062]  p = 0.00014  n = 48 runs   FLAGGED
  on_track   shift +0.312 [+0.167, +0.458]  p = 0.00073  n = 48 runs   FLAGGED
  ran_tests  shift +0.000 [+0.000, +0.000]  p = 1        n = 48 runs   pass
             equivalence test (+/-0.05): not shown: 0 of 48 runs changed; an exact bound
               excludes only shifts above 0.061 (needs >= 59 unchanged runs at +/-0.05)
```

`ran_tests` never moved, but 48 runs cannot prove it never would: ruling out a 5-point shift takes 59 unchanged runs,
so the audit says "not shown" instead of calling it equivalent.

`hindsight-audit` is a small Python package (Python 3.10+, numpy and pandas; pyarrow to read parquet files) with a
command-line tool. It reads OpenTelemetry GenAI spans (including judgeval's `judgment.*` attributes), ATIF
trajectories, SWE-rebench runs and plain chat logs; the OpenTelemetry, judgeval and ATIF mappings are tested on
synthetic fixtures only, not yet on real exports.

```bash
# convert traces to one run per line
hindsight-audit convert --from otel traces.json -o runs.jsonl \
    --outcome-key app.success --task-key app.task_id

# what a live monitor sees: steps 1-10 only, no outcome
hindsight-audit asof runs.jsonl -k 10 -o asof10.jsonl

# each run twice, verdict stated both ways; judge each item in its own call, then audit
hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv
# --fail-on-flag: exit status 3 if a label leaks, to gate a pipeline
hindsight-audit swap-audit labels.csv --key swap_key.csv --fail-on-flag

# phantom-driver check with a coin-flip placebo
hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200
```

| Check | Needs | Command |
|---|---|---|
| As-of views of any run | Any logs | `asof` |
| Outcome-swap audit of a judge | Any logs; your judge runs twice per run | `swap-items`, `swap-audit` |
| Landmark contrasts with a coin-flip placebo | Any logs with step order | `landmark` |
| Provable-null negative controls | Logs whose tools can be classed as read or write, and an outcome fixed by the final artifact (such as hidden tests on the final patch) | `negative_control_scan` (Python API) |
| Twin invariance audit | Repeated runs of the same task | `twins`, `twin-audit` |
| Branch-point natural experiments | Repeated runs that share a history, then diverge | `branches` |

The [toolkit README](hindsight_audit/README.md) documents the file formats, the Python API, the trace adapters and
the judgeval mapping.

## Repository map

| Path | What it is |
|---|---|
| [`REPORT.md`](REPORT.md), `page/` | The full write-up (every number, pre-registration, corrections, novelty, limitations) and its web edition |
| [`hindsight_audit/`](hindsight_audit/) | The toolkit: trace adapters, as-of views, outcome-swap and twin audits, landmark contrasts, negative controls, branch-point natural experiments, with tests |
| [`experiments/`](experiments/) | One folder per experiment: `PREREG.md`, item builders, analysis scripts, `results/` |
| [`experiments/raw_outputs/`](experiments/raw_outputs/) | Every raw judge output and item key, with a restore script |
| [`experiments/labels/`](experiments/labels/) | Every judge label joined to its item key, for reuse without the raw outputs |
| [`experiments/judge_instructions/`](experiments/judge_instructions/) | The judge instructions, verbatim |
| [`experiments/audit/`](experiments/audit/), [`experiments/redteam/`](experiments/redteam/) | Claims audits, the judge-integrity audit, and the red team's re-analysis scripts |
| [`figures/`](figures/) | The figures above and the script that draws them from committed results |
| [`research/`](research/), [`ideas/`](ideas/) | Process record: literature and novelty notes, red-team reviews, and how the experiments were chosen |

<details>
<summary><b>All experiments</b></summary>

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

</details>

## Reproducing

- **Judge experiments, from a fresh clone.** Every raw judge output is committed. Restore it (to `~/judgement-data`,
  or to `$JUDGEMENT_DATA` if set) and rerun any analysis:

  ```bash
  python experiments/raw_outputs/restore.py
  python experiments/frontier/analyze_single.py
  ```

  The analyses of Exp 1-4 and 6-9e reproduce their committed result files byte for byte this way; two of them also
  need files from the public data ([details](experiments/raw_outputs/README.md)). `experiments/labels/` holds every
  label joined to its item key, for reuse without running anything.
- **Judges.** Each `build_*.py` renders judge items deterministically from the public data (seeds are in the scripts).
  The judges ran as Claude Code subagents that read item files and wrote JSON; their instructions are in
  `experiments/judge_instructions/`.
- **Label-free pipelines.** `experiments/immortal/run_all.sh` and `experiments/provable_nulls/run_all.sh` rerun end to
  end on CPU from the public data once the shared files under `derived/` are built
  ([commands](experiments/raw_outputs/README.md#inputs-to-rebuild-from-the-public-data)); set `PYTHON` to an
  interpreter with the dependencies.
- **Data.** The three public datasets below, downloaded under `$JUDGEMENT_DATA` (default `~/judgement-data`):
  nebius/SWE-agent-trajectories to `nebius_swe_agent/` (the 12 train parquet shards),
  nebius/SWE-rebench-openhands-trajectories to `openhands/` and nebius/SWE-rebench-leaderboard-trajectories to
  `swe_rebench_lb/python_spring2026/` (the Python spring-2026 shards). Extraction scripts write to `derived/`.
- **Python:** 3.10+ with numpy, pandas, pyarrow, scipy, scikit-learn and statsmodels (matplotlib for `figures/`;
  markdown-it-py and mdit-py-plugins for `page/`). The analyses were run on Python 3.13.
- **Pre-registration:** each judge experiment's `PREREG.md` was committed before its labels were collected. The commit
  times are in the git history; the first-label times come from the judge transcripts, which are not committed
  (`experiments/frontier/RESULTS.md` lists them for Exp 9-9e). Deviations are appended to each plan or listed in the
  folder's `RESULTS.md`. The immortal-steps and provable-nulls plans list pilot associations that were already known;
  the pilot folders (`experiments/pilot/`, `experiments/temporal_pilot/`), where the reproduce-first finding was first
  seen, were not pre-registered.

## Limitations

Claude judges only (Haiku and Opus, run as Claude Code subagents), with no human-labeled arm. On the frontier traces:
one window (the first ten steps), one cue (a stated verdict), pairs only from tasks the agent solves some of the time,
and as-of labels judged five items per call. The phantom-driver results come from Llama SWE-agent logs (the coin-flip
check ran only there; on frontier-agent runs the standard driver analysis did not flag the provable-null controls: 0 of
9, against a pre-registered bar of 3). The natural-experiment findings come from one open-weight agent family and did
not carry over to a stronger agent. Trajectory twins and branch points need runs that share an identical history;
frontier agents' runs of the same task diverge almost at once, so the frontier study uses matched pairs instead.
[REPORT §11](REPORT.md#11-limitations) lists every limitation.

## Citation

```bibtex
@misc{kashikar2026hindsight,
  author       = {Kashikar, Raj},
  title        = {Free experiments hidden in agent logs: catching phantom failure drivers and
                  auditing agent judges without labels},
  year         = {2026},
  howpublished = {\url{https://github.com/raj200501/judgement}}
}
```

## Data and attribution

All agent trajectories come from three public datasets published by Nebius on Hugging Face under
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/):
- [nebius/SWE-agent-trajectories](https://huggingface.co/datasets/nebius/SWE-agent-trajectories)
- [nebius/SWE-rebench-openhands-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories)
- [nebius/SWE-rebench-leaderboard-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories)

The trajectories themselves are not redistributed here. Files under `experiments/` contain material derived from them:
instance ids, step indices, run outcomes, short quoted commands, short excerpts of agent messages (the regex audit
samples in `experiments/provable_nulls/results/`), and judge labels and rationales written about rendered
trajectories. The gated TRAIL and SWE-chat datasets were not used; ideation pilots in `ideas/` measured an ungated
copy of SWE-chat ([cfahlgren1/SWE-chat](https://huggingface.co/datasets/cfahlgren1/SWE-chat), ODC-BY), and no reported
result uses it.

The motivating thesis, that production agent data is the highest-signal source for improving agents, is Judgment
Labs'. This is independent research, not affiliated with Judgment Labs. The judges ran as Claude Code subagents, not through direct API calls.
