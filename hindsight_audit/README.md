# hindsight-audit

hindsight-audit finds errors in agent-trace analytics that come from how a run ended rather than what the agent did.
It audits LLM-judge labels of early steps with trajectory twins and outcome swaps, and checks behavior-driver analyses
with landmarks, coin-flip placebos and provable-null negative controls. It also estimates the effects of agent actions
from branch points in logs, where sibling runs share an identical history and then diverge.

The methods and the evidence for them are in [REPORT.md](https://github.com/raj200501/judgement/blob/main/REPORT.md). Section numbers below refer to it.

## Install

Python 3.10 or later. Dependencies: numpy and pandas.

```
pip install "git+https://github.com/raj200501/judgement"
```

Optional extras: `ml` adds scikit-learn (needed only by `phantom_auc`), `dev` adds pytest. Reading SWE-rebench
`.parquet` files needs pyarrow (`pip install pyarrow`).

```
pip install "hindsight-audit[ml,dev] @ git+https://github.com/raj200501/judgement"
```

Check the install with `hindsight-audit demo` (or `python -m hindsight_audit demo`). It builds synthetic runs with
planted effects, needs no files and takes a few seconds:

```
1. Judge leakage audits. ...
   twin audit, honest judge  S - F -0.055 [-0.189, +0.075]    p = 0.41    n = 400  pass
   twin audit, leaky judge   S - F +0.545 [+0.411, +0.675]    p < 0.0001  n = 400  FLAGGED
   swap audit, honest judge  shift -0.052 [-0.205, +0.103]    p = 0.5     n = 300  pass
   swap audit, leaky judge   shift +0.448 [+0.295, +0.603]    p < 0.0001  n = 300  FLAGGED
2. Immortal-time bias. A coin-flip label fires on 2% of steps ...
   ever vs never (naive)                flagged in 100 of 100 draws, mean effect -14.4 pp
   ever vs never, task fixed effects    flagged in 100 of 100 draws, mean effect -12.4 pp
   landmarks at steps 5, 10, 15, 20     flagged in   0 of 100 draws, mean effect +0.6 pp
3. Branch-point natural experiment. ... write_repro_script is planted to lower success by 15 pp.
   node fixed-effects estimate: -12.5 pp [-16.3, -8.8] (95% CI; 1180 runs took it at 295 branch nodes)
```

## Five-minute quickstart

You need traces of many runs, several per task (the same issue, ticket or prompt), with a success or failure outcome
per run.

**1. Convert** your traces to the generic format (one run per line; see [Trace format](#trace-format)):

```
hindsight-audit convert --from otel traces.json -o runs.jsonl --outcome-key app.success --task-key app.task_id
```

`--from` is `otel`, `rebench`, `chat` or `atif` ([Adapters](#adapters)). Twins and branch points are only matched
between runs of the same task, so the task id matters: name the attribute that holds it (`--task-key`), let the
adapter hash each run's first prompt (the default), or supply a CSV with `--run-info` (columns `run_id` and any of
`task_id`, `group`, `outcome`). If one task is run by several agent versions, add the version to the group
(`--group-key service.version`).

**2. Find twins**: pairs of runs of one task whose first k steps (actions and observations) are identical and whose
outcomes differ, plus same-outcome pairs as a placebo.

```
hindsight-audit twins runs.jsonl --csv pairs.csv --items to_label.jsonl
```

`pairs.csv` has columns `pair_id, kind, group, run_a, run_b, outcome_a, outcome_b, k` (`kind` is `opposite` or
`same`; in opposite pairs `run_a` succeeded). `to_label.jsonl` holds both full runs of every pair in shuffled order,
with the narration and timestamps of steps 1..k copied from one twin into both, so steps 1..k are byte-identical. It
carries no pair bookkeeping, since knowing which run is `run_a` would tell the judge the outcome: join the labels to
`pairs.csv` by `run_id`.

**3. Make as-of views** (each run cut after step k; the outcome and every meta key except `task_id` and `agent` are
removed, because meta can carry the ending, such as the agent's last message in `meta.final_text`). This is the fix: a
label computed from an as-of view cannot depend on the ending.

```
hindsight-audit asof runs.jsonl --pairs pairs.csv -o asof_pairs.jsonl   # each pair member cut at its pair's k
hindsight-audit asof runs.jsonl -k 5 -o asof5.jsonl                     # runs longer than 5 steps, cut after step 5
```

`--all` also keeps runs with k or fewer steps; `--keep-meta KEY` keeps another meta key you know to be safe.

**4. Label.** Run your judge on `to_label.jsonl` exactly as it runs in production (full runs, outcome visible if it
usually is), asking about steps 1..k of each run (k is in `pairs.csv`). Save one row per run: `run_id` and one column
per question, with numbers or yes/no answers, for example `labels.csv` with columns `run_id, on_track, quality`.

**5. Audit.**

```
hindsight-audit twin-audit labels.csv --pairs pairs.csv
```

Both twins show the same steps 1..k, so a judge that only reads them gives both the same label. The audit reports,
per label column, the mean success-minus-failure difference over opposite-outcome pairs with a 95% pair-bootstrap
CI and a sign-flip p-value, and FLAGGED when the CI excludes 0 (n/a when fewer than 3 pairs have both labels). For
labels with few values (yes/no) it also compares how often the twins' labels differ against same-outcome pairs (A/A
check).

The outcome-swap audit needs no twins and works on any set of finished runs. `swap-items` writes each run twice,
unchanged, once stated as a success and once as a failure (`meta.stated_outcome`), in a shuffled order with opaque
item ids and the true outcome removed; the key maps items back to runs:

```
hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv --text-dir swap_text
# judge each item in its own call; save item_id plus your labels as labels.csv
hindsight-audit swap-audit labels.csv --key swap_key.csv
```

Render each item the way your judge normally sees a finished run, with the stated outcome where the real one would
appear, or use the plain renderings from `--text-dir`, which end with an "Evaluation result" block like the Exp 9 items
(`--success-text` and `--failure-text` replace it). Judge each item in a fresh context: in Exp 9 a batch of five items
could hold both framings of other runs, and the single-call rerun (Exp 9e) is reported in REPORT.md §3.5. With 228
runs the audit's 95% CIs were about ±0.11 on a 1-7 score and ±7 pp on a yes/no label; with 100 runs expect about ±0.16
and ±10 pp. Without `--key`, `swap-audit` reads `run_id, stated, <labels>` (`stated` is 1/0 or success/failure).

Behavior analytics, from step-level events (`run_id, step, behavior`; steps count from 1):

```
hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200
hindsight-audit branches runs.jsonl --rules action_rules.csv
```

`landmark` prints, for each behavior, the naive ever-vs-never effect, its within-task version and the landmark
contrast; with `--placebo-draws` it also reports how often each analysis flags a coin-flip label on your runs.
`branches` estimates the effect of each action class from branch nodes (sibling runs with identical histories that
then take different actions).

## Trace format

JSONL, one run per line (`.gz` files are read and written transparently):

```
{"run_id": "r17", "task_id": "issue-42", "outcome": 1,
 "steps": [{"action": "bash {\"command\": \"ls\"}", "observation": "setup.py\nsrc",
            "text": "Let me look around.", "t": 1765000000.25},
           {"action": "edit {\"path\": \"src/x.py\"}", "observation": "ok"}],
 "group": "issue-42|agent-v3",
 "meta": {"anything": "else"}}
```

| Key | Required | Meaning |
|---|---|---|
| `run_id` | yes | Unique run id (read as a string). |
| `task_id` | yes | The task the run attempts. Runs of one task are compared with each other. |
| `outcome` | yes | 1 for success, 0 for failure (any number is accepted; `true`/`false` and words such as `success`/`failure` are converted). `null` means unknown, as in an as-of view. |
| `steps` | yes | List of steps in order; step k is `steps[k-1]`. |
| `steps[].action` | yes | What the agent did, as a string. Adapters write tool calls as the tool name, a space and the arguments as JSON with sorted keys. |
| `steps[].observation` | yes | What the agent saw back (the tool result), as a string. |
| `steps[].text` | no | The agent's narration around the action. Not part of a step's identity. |
| `steps[].t` | no | Timestamp (number or string). |
| `group` | no | The context within which twins and branch points are matched. Defaults to `task_id`. |
| `meta` | no | Any other information, carried through. Unknown top-level keys are also kept here. |

The reader is lenient: a record without `task_id` is its own task, a missing `outcome` is null, and a step without
`observation` has an empty one. Two steps are identical when their `action` and `observation` strings are equal;
twins and branch nodes are defined by identical step sequences. In Python, `read_runs`, `iter_runs` and `write_runs`
map this format to `Trajectory(id, group, steps, outcome, meta)` and `Step(action, observation, thought, t)` (`text`
is `Step.thought`, `task_id` is `meta["task_id"]`).

## Adapters

Every adapter writes a tool call as one step: action `format_call(name, arguments)` (the name, a space, the
arguments as canonical JSON; arguments that arrive as a JSON string are parsed first, so the same call gives the same
action in every format) and observation the tool result as text. Assistant text between tool calls becomes the next
step's `text`; text after the last call goes to `meta["final_text"]`. Missing fields are tolerated.

### OpenTelemetry (`--from otel`, `read_otel`, `otel_to_runs`)

Input: OTLP/JSON trace exports (`resourceSpans` -> `scopeSpans` -> `spans`; snake_case keys and the older
`instrumentationLibrarySpans` also work). A file holds one export object, a list of them, or one per line, as written
by the collector's file exporter; a trace may be split across files.

| Run field | Source |
|---|---|
| run | All spans with one `traceId`. With `--run-key ATTR`, all traces that share the value of that attribute (looked up like the outcome), so that the requests of one session form one run; a trace without it stays a run of its own. |
| steps | Tool spans, ordered by `startTimeUnixNano`. A span is a tool span if `gen_ai.operation.name` is `execute_tool`, `judgment.span_kind` is `tool`, `openinference.span.kind` is `TOOL` or `traceloop.span.kind` is `tool`; without `gen_ai.operation.name`, also if its name starts with `execute_tool`. |
| action: tool name | `gen_ai.tool.name`, else `tool.name`, else `traceloop.entity.name`, else the span name without the `execute_tool ` prefix. |
| action: arguments | The first present of `gen_ai.tool.call.arguments`, `judgment.input`, `input.value`, `traceloop.entity.input`, `tool_arguments`, `arguments`, `input`, each looked up on the span attributes and then on its events. So `gen_ai.tool.*` wins over judgeval's `judgment.*` when both are present. |
| observation | The first present of `gen_ai.tool.call.result`, `judgment.output`, `output.value`, `traceloop.entity.output`, `tool_response`, `result`, `output`, looked up the same way (a JSON-encoded string is unwrapped). If none is present and the span status is ERROR: `[error] <status message>`. |
| text | Assistant text parts of `gen_ai.output.messages` (or `gen_ai.completion.0.content`) of inference spans (`gen_ai.operation.name` `chat`, `text_completion` or `generate_content`) that start between the previous tool span and this one. |
| t | Span start time in seconds. |
| outcome | The attribute named by `--outcome-key`, looked up on root spans, then other spans, then resource attributes. Missing: null. |
| task_id | The attribute named by `--task-key`, looked up the same way; else a hash of the first inference span's `gen_ai.system_instructions` and `gen_ai.input.messages`; else the run id (then every run is its own task and no twins can be found). |
| group | `task_id`, joined with `\|` to the values of the `--group-key` attributes. |

judgeval spans: `judgment.span_kind` = `tool` marks a step (`llm`, `span` and `agent` spans are not steps),
`judgment.input` holds the tool arguments and `judgment.output` its result, both as JSON strings. judgeval records
each request of a session as its own trace and puts `judgment.session_id` on its spans (`Tracer.set_session_id`), so
use `--run-key judgment.session_id` to make each session one run. To get an OTLP/JSON file from an app traced with
judgeval, register an extra span processor that exports to a file (`JudgmentTracerProvider.add_span_processor`) or
route spans through an OpenTelemetry collector with its file exporter. These names were checked against judgeval
1.24.0; the mapping is tested on synthetic fixtures, not on real judgeval exports.

### SWE-rebench leaderboard (`--from rebench`, `read_rebench`, `rebench_to_run`)

Input: trajectory JSON with an `events` list (`.json`, `.jsonl`), or the leaderboard's `.parquet` files (column
`trajectory`, plus `resolved`, `agent_config_id`, `trajectory_id`; needs pyarrow). Events are read in `seq` order.

| Run field | Source |
|---|---|
| steps | `tool_call` events: action `format_call(tool, input)`; observation the `content` of the `tool_result` with the same `tool_call_id` (a result without an id goes to the oldest unanswered call; omitted content becomes `[content omitted; sha256 ...]`, else the `error`). `file_change` events become `file_change <changes>` with the change status; `agent_step` events become a step named after the step. |
| text | `assistant_message` content since the previous step; later messages and `final_message` go to `meta["final_text"]`. |
| run_id, task_id, outcome | `trajectory_id`, `instance_id`, `evaluation.resolved`. |
| group | `<instance_id>\|<participant.key>` (one agent configuration). |

### Chat messages (`--from chat`, `read_chat`, `chat_to_run`)

Input: OpenAI-style message lists. A file is one JSON value or JSONL; a record is a list of messages or an object
with `messages` and optional `run_id`, `task_id`, `outcome`, `group` (other keys go to `meta`).

| Run field | Source |
|---|---|
| steps | Each entry of an assistant message's `tool_calls`: action `format_call(function.name, function.arguments)`; observation the content of the `tool` message with the same `tool_call_id`. The legacy `function_call` / `function` messages and `tool_use` / `tool_result` content blocks are read the same way. |
| text | Assistant text since the previous step (attached to the first tool call of a message). |
| task_id | Given, else a hash of the messages before the first assistant message (system and user prompt). |
| run_id | Given, else `<file name>:<record number>`. |

### ATIF (`--from atif`, `read_atif`, `atif_to_run`)

Input: Agent Trajectory Interchange Format documents (`schema_version` starting with `ATIF`, a `steps` list; each step
has `source`, `message` and optionally `reasoning_content`, `tool_calls`, `observation`, `timestamp`).

| Run field | Source |
|---|---|
| steps | Each tool call of an agent step: action `format_call(function_name, arguments)`; observation the `content` of the observation result whose `source_call_id` matches (an empty result with `extra.is_error` becomes `[error]`); t the step's `timestamp`. |
| text | `reasoning_content` and `message` of agent steps since the previous tool call. |
| run_id | `session_id`, else `<file name>:<record number>`. |
| outcome | Not part of ATIF: from `--outcome-key` (a dotted path into the document, e.g. `extra.resolved`), `--run-info`, or the `outcomes` mapping of `read_atif`. Otherwise null. |
| task_id | `--task-key` (a dotted path), else a hash of the system and user steps before the first agent step. |
| group | `task_id` joined with the `agent` object's name, version and model_name when present. |

## Python API

| Function | Purpose | Report |
|---|---|---|
| `Step`, `Trajectory` | Data classes for runs. | |
| `read_runs`, `iter_runs`, `write_runs`, `run_from_dict`, `run_to_dict` | Generic JSONL format. | |
| `read_otel`, `otel_to_runs`, `read_rebench`, `rebench_to_run`, `read_chat`, `chat_to_run`, `read_atif`, `atif_to_run`, `format_call` | Adapters. | |
| `find_twins` | Opposite-outcome twin pairs (identical first k steps, k >= `min_shared`, then divergence). | §2, §3.1 |
| `find_same_outcome_twins` | Same-outcome twin pairs (A/A placebo). | §3.3 |
| `splice_text` | Give two twins the same narration and timestamps in steps 1..k. | §2 |
| `twin_gap` | Mean label difference, success twin minus failure twin: pair-bootstrap CI and sign-flip p. | §3.1 |
| `twin_aa_check` | Label disagreement rate, opposite- vs same-outcome twins. | §3.3 |
| `swap_items`, `render_text` | Each run twice with the stated outcome swapped (opaque ids, true outcome removed) and a key; a plain-text rendering of a run with a statement appended. | §3.5 |
| `outcome_swap_effect` | Mean label shift when the stated outcome is swapped on the same run. | §3.1, §3.4 |
| `phantom_auc` | AUROC of labels for the actual outcome (needs scikit-learn). | §3.1, §3.2 |
| `asof_view`, `asof_views` | Runs cut after step k, outcome removed, meta reduced to `keep_meta` (default `task_id`, `agent`). | §3.2, §7 |
| `branch_nodes`, `node_effects`, `joint_effects` | Branch nodes and effects of action classes with node fixed effects. | §2, §5 |
| `heldout_calibration` | Held-out calibration slope of the joint class effects. | §5.1 |
| `class_branch_nodes`, `contrast_effect` | Decision nodes keyed by context, and the effect of choosing class A instead of B there. | §5.2, §5.3 |
| `landmark_effect` | Landmark contrast of a step-level behavior (risk set still running at step L, behavior before L, optional within-task, task-cluster bootstrap CI). | §4.1 |
| `ever_effect` | The naive ever-vs-never comparison (biased when longer runs fail more). | §4.1 |
| `coinflip_placebo` | How often each analysis flags a label that fires at random at rate p per step. | §4.1 |
| `onsets_from_events`, `default_landmarks` | Onset table from step events; default landmark steps. | §4.1 |
| `negative_control_scan` | Within-task effect of every behavior with cluster bootstrap CIs; share of provable-null controls flagged. | §4.2 |
| `post_write_controls` | Provable-null indicators from what a run did after its last potential write. | §4.2 |

Estimands, in brief (the docstrings give the details):

- `twin_gap`: E[label(success twin) - label(failure twin)] over twin pairs, for a label about steps 1..k. Zero for a
  judge that only uses steps 1..k.
- `outcome_swap_effect`: E[label | told success - label | told failure] on the same runs. Zero for a label that does
  not use the stated outcome.
- `landmark_effect`: at landmark L, among runs with at least L steps,
  E[Y | behavior in steps 1..L-1] - E[Y | not], stacked over landmarks (task x landmark fixed effects with
  `within_task`). It removes the length bias of `ever_effect`; it also shrinks real effects that act after L.
- `coinflip_placebo`: for each analysis, the share of random labels (true effect 0) with |z| > 3.
- `negative_control_scan`: for each behavior b, the coefficient of b in a linear probability model with task fixed
  effects. For a provable null it should be 0; the share of controls flagged is the analysis's false-positive rate.
- `node_effects` / `contrast_effect`: at branch nodes, the outcome difference between sibling runs that took
  different actions after an identical history, which estimates the action's effect for that agent if the choice
  there is sampled independently of the outcome (sampling at temperature > 0, same agent and prompt).

## CLI reference

`hindsight-audit <command> -h` prints the full help, including the CSV columns each command reads.

| Command | Reads | Writes / prints |
|---|---|---|
| `demo [--seed --tasks --draws]` | nothing | All audits on synthetic runs with planted effects. |
| `convert --from {otel,rebench,chat,atif} INPUT... -o OUT [--outcome-key K] [--task-key K] [--group-key K]... [--run-key K] [--run-info CSV] [--limit N]` | trace files | Generic JSONL (`-o -` for stdout) and a summary. |
| `twins RUNS [--min-shared 3] [--csv PAIRS] [--items JSONL] [--no-same] [--no-splice] [--seed]` | runs JSONL | Pair counts by k; pairs CSV; both runs of each pair for labeling, shuffled, without pair bookkeeping. |
| `asof RUNS (-k K [--all] \| --pairs PAIRS [--no-splice]) [--keep-meta KEY]... [--seed] -o OUT` | runs JSONL | As-of views: steps 1..k, no outcome, meta reduced to `task_id`, `agent` and `asof_k` (runs with more than k steps unless `--all`). |
| `swap-items RUNS -o OUT --key KEY [--text-dir DIR] [--success-text T] [--failure-text T] [--max-field N] [--keep-meta KEY]... [--seed]` | runs JSONL | Each run twice, stated success and stated failure, shuffled, opaque ids, meta reduced to `task_id`, `agent`, `final_text` and `stated_outcome`; key CSV `item_id, run_id, stated`; optional plain-text renderings. |
| `branches RUNS [--rules CSV] [--max-depth 12] [--min-rows 20] [--contrast A B] [--min-runs 3] [--csv OUT]` | runs JSONL; rules CSV `pattern,class` | Branch nodes by depth, effect per action class, held-out calibration slope, optional A-vs-B contrast. |
| `swap-audit LABELS [--key KEY] [--label COL]... [--boot] [--seed]` | CSV `run_id, stated, <labels>`, or `item_id, <labels>` with `--key` (numbers or yes/no) | Swap shift per label with CI, p and verdict (FLAGGED, pass, or n/a with fewer than 3 runs). |
| `twin-audit LABELS --pairs PAIRS [--label COL]... [--boot] [--seed]` | CSV `run_id, <labels>` (numbers or yes/no); pairs CSV | S - F gap per label with CI, p and verdict; A/A check for discrete labels. |
| `landmark EVENTS --runs RUNS [--landmarks L...] [--behavior B]... [--min-count n] [--no-within-task] [--boot] [--placebo-draws N] [--placebo-p p]` | CSV `run_id, step[, behavior]`; runs JSONL or CSV `run_id, task_id, outcome, n_steps` | Naive, within-task and landmark effects per behavior; optional coin-flip placebo. |

Exit status: 0 on success, 1 when no command is given, 2 on a usage or input error (message on stderr), including an
audit in which no label had enough data for an estimate.

## Assumptions and limits

- Twin audits need several runs per task with identical early steps. Agents with deterministic first steps (read the
  issue, list files) produce many; agents whose observations carry timestamps or random ids produce none unless those
  are normalized before conversion.
- The twin audit tests labels about steps 1..k. A label about the whole run is expected to differ between twins.
- Landmark contrasts need the exposure to be decidable from steps 1..L-1. A label defined by how the run ends (for
  example "after the final write") carries information about the future that no landmark removes (§4.2).
- Provable-null controls require the outcome to be a deterministic function of the task and the final artifact (for
  example hidden tests run on the final patch), and `may_write` must count every step that could change it.
- Branch-node estimates are effects for the agent that produced the logs, at the nodes where siblings diverge.

## Tests

```
pytest hindsight_audit/tests
```

The suite (under a minute) checks that the audits flag a leaky judge and pass an honest one, that node effects recover
a planted effect, that the landmark estimator matches a direct computation and does not flag a coin flip that the
naive analysis flags, that the negative-control scan flags a reverse-caused control, and that each adapter maps a
small inline fixture as documented. One test reads real SWE-rebench parquet files if they are present locally and is
skipped otherwise.
