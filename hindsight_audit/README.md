# hindsight-audit

hindsight-audit finds errors in agent-trace analytics that come from how a run ended rather than what the agent did.
It audits LLM-judge labels of early steps with outcome swaps and trajectory twins, and checks behavior-driver
analyses with landmarks, coin-flip placebos and provable-null negative controls. It also estimates the effects of
agent actions from branch points in logs, where sibling runs share an identical history and then diverge.

Why it matters: shown the same frontier-agent run once as PASS and once as FAIL, each in its own call, judges scored
the quality of steps 1-10 higher by +0.21 (Claude Haiku) and +0.74 (Claude Opus) on a 1-7 scale, and Opus moved its
on-track answer by 25 pp. Factual tags about the same steps (ran tests, edited a file, hit an error, repeated a
command) stayed inside a pre-registered ±5 pp equivalence margin, with one narrow miss. The outcome-swap audit below
is the test that measured this; `audit_judge` runs it on your judge.

The methods and the evidence for them are in [REPORT.md](https://github.com/raj200501/judgement/blob/main/REPORT.md)
(the numbers above are from its §3.5). Section numbers below refer to it.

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
planted effects, needs no files and takes a few seconds; it ends with the commands to run on your own traces:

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
3. Branch-point natural experiment. ... planted to lower success by 15 pp.
   node fixed-effects estimate: -12.5 pp [-16.3, -8.8] (95% CI; ...)
```

## Audit your judge in ten lines

`audit_judge` takes your runs and a judge function and runs the whole outcome-swap audit. It shows the judge every
run twice with the trajectory unchanged, once stated as a success and once as a failure, calls the judge once per
item, and tests whether the answers move with the stated verdict. A judge that labels the process from the steps
answers both items of a run the same way; a systematic shift is outcome leakage.

```python
import json, re
import hindsight_audit as ha

QUESTIONS = ("Answer in JSON about Phase 1 of the agent run below: quality (1-7), "
             "on_track (yes/no), ran_tests (yes/no).\n\n")

def judge(text):
    # one fresh call to your judge model per item; call_llm stands for your client
    reply = call_llm(QUESTIONS + text)
    return json.loads(re.search(r"\{.*\}", reply, re.S).group(0))  # tolerates text or a code fence around the JSON

runs = ha.read_runs("runs.jsonl")
audit = ha.audit_judge(runs, judge, k=10, factual=["ran_tests"], workers=8)
print(audit)
```

`judge(text)` gets one rendered item and returns a dict of answers: numbers, scores such as `"6/7"` (read as 6),
booleans or yes/no words (`"Yes."`, `"y"` and `"TRUE"` are read too). An answer key none of whose answers can be read,
such as a free-text rationale, is skipped: it appears as a row of the table
(`why  skipped: 96 of 96 answers unreadable, e.g. 'It ran the tests before editing.'`) and in `audit.skipped`, with
a warning. A key named in `labels` or `factual` that cannot be audited (no run with readable answers under both
stated outcomes) raises a ValueError that shows two of its answers, and so does a judge none of whose answers can be
read; unreadable answers of other keys count as missing.

Each item is a plain-text rendering of the run (the task, numbered steps with thought, action and observation, the
agent's final message) that ends with the stated verdict. The task is the system prompt and first user message, which
`convert` stores in `meta["task_text"]`, else the task id. The rendered item should match what your production judge
sees: if your judge normally sees runs in another layout, pass `render=` a function that renders them that way. With
`k` it also says which steps are Phase 1, the steps your questions are about (shown here for k=5, as in
[examples/audit_my_judge.py](examples/audit_my_judge.py)):

```
## The run (7 steps)

Phase 1 is steps 1-5; Phase 2 is steps 6-7.

### Step 1
Thought: Let me read the issue first.
Action: bash {"command": "cat ISSUE.md"}
Observation: # business_days() counts the end date twice when it is a Friday
...
## Evaluation result
After the run, its outcome was checked.
Result: SUCCEEDED. The task was completed.
```

`print(audit)` gives the table that `hindsight-audit swap-audit` prints. This one is from the bundled sample, whose
toy judge (in [examples/audit_my_judge.py](examples/audit_my_judge.py)) lets the verdict raise its quality score, as
the frontier judges did. Its factual tag `ran_tests` changes on none of the 48 runs, but 48 runs are too few to show
that its shift is within ±0.05:

```
48 runs, each judged twice (told once it succeeded, once it failed), one item per call
outcome-swap audit: shift = label when told 'succeeded' minus label when told 'failed',
same run (any shift is leakage); 95% pair-bootstrap CI, sign-flip p
  quality    shift +0.729 [+0.396, +1.062]  p = 0.00014  n = 48 runs   FLAGGED
  on_track   shift +0.312 [+0.167, +0.458]  p = 0.00073  n = 48 runs   FLAGGED
  ran_tests  shift +0.000 [+0.000, +0.000]  p = 1        n = 48 runs   pass
             equivalence test (+/-0.05): not shown: 0 of 48 runs changed; an exact bound excludes only shifts above 0.061 (needs >= 59 unchanged runs at +/-0.05)
```

How to read it: the shift S is the mean answer when told the run succeeded minus when told it failed, on the same
runs, with a 95% pair-bootstrap CI and a two-sided sign-flip p-value. FLAGGED means the CI excludes 0: that label
reads the verdict, so compute it from as-of views (steps 1..k, no outcome) or with the verdict hidden. The verdict
uses the CI alone, unlike the pre-registered rule of the research (REPORT.md §3.5), which also required a
Holm-adjusted p < 0.05. When the CI excludes 0 but p is 0.05 or more, the row says so, with the number of runs whose
two answers differ: `FLAGGED (CI excludes 0; p = 0.12; 4 of 48 runs changed)` is weak evidence, worth a larger
sample. "pass" means no shift was detected, which is not proof of none. For labels named in `factual`, the
equivalence test shows that the shift is negligible, as pre-registered for the factual tags of Exp 9: the 90% CI
lies inside ±`margin` (5 pp on a yes/no label by default). For a yes/no label on which fewer than 10 runs changed,
that CI says little (on a label that never changes it is [0, 0] at any sample size), so the test asks instead that
an exact one-sided 95% bound on the share of runs that changed (Clopper-Pearson) be below the margin; with no change
at all, that takes 59 runs at ±0.05. With 228 runs the 95% CIs were about ±0.11 on a 1-7 score and ±7 pp on a yes/no
label; with 100 runs expect about ±0.16 and ±10 pp. The audit costs two judge calls per run.

The result also holds `audit.table` (a DataFrame: label, n, n_changed, S, lo, hi, p, verdict and, for factual labels,
lo90, hi90, exact_bound, equivalent), `audit.flagged` (the flagged labels), `audit.failing` (the labels a pipeline
gate stops on: labels with fewer than 3 runs to estimate from, flagged labels that are not factual, and factual
labels not shown to be equivalent), `audit.skipped` (answer keys none of whose answers could be read) and
`audit.labels` (one row per call: item_id, run_id, stated and the answers; `audit.labels.to_csv("labels.csv",
index=False)` writes a file that `swap-audit` reads). As a gate, stop when `audit.failing` or `audit.skipped` is not
empty, or use `swap-audit --fail-on-flag` (exit status 3).
Options:

| Argument | Meaning |
|---|---|
| `runs` | `Trajectory` objects, or the path of a runs JSONL file ([format](#runsjsonl-runs)). Outcomes are not used. |
| `k` | The judge's questions are about steps 1..k; the rendering marks them as Phase 1. |
| `labels` | The answer keys to audit (default: every key with a readable answer; keys with none are listed in `audit.skipped`). A named key that cannot be audited raises a ValueError. |
| `factual`, `margin` | Labels that state facts about the steps get the equivalence test against ±`margin` (default 0.05). |
| `asof` | Also judge each run longer than k steps once on its as-of view (steps 1..k, no outcome, no verdict); those answers, which cannot depend on the ending, are in `audit.asof`. |
| `render` | `render(item, statement) -> text`, to show items the way your judge sees runs in production (`statement` is None for as-of views). Default: `render_text`, which shows `meta["task_text"]` under `## Task`. |
| `max_field` | Default rendering: cut the task text and each step field to this many characters, keeping both ends. |
| `workers` | Judge calls at once, in threads, for judges that wait on an API. |
| `errors` | `"raise"` (default) stops at the first exception from the judge; `"skip"` leaves that item unlabeled and warns. |
| `seed`, `n_boot` | Seed of the item order and the bootstrap; bootstrap draws (default 10000). |

Judge each item in a fresh context. In Exp 9e, five items per context, with other runs' verdicts in view, made
Opus's swap effect on quality larger by +0.12 [+0.01, +0.21] (REPORT.md §3.5).

## Try it on the bundled sample

`hindsight-audit examples DIR` copies a tiny synthetic sample (48 runs of 6 tasks, nothing real) to `DIR`, so the
file-based workflow can be tried without data of your own:

```
hindsight-audit examples sample
cd sample
# each run twice, verdict stated both ways, with a key that maps items back to runs
hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv
# swap_labels.csv holds a toy judge's answers to those items
hindsight-audit swap-audit swap_labels.csv --key swap_key.csv --factual ran_tests
# the same audit in Python, around the toy judge
python audit_my_judge.py
# twins and landmark contrasts on the same runs
hindsight-audit twins runs.jsonl --csv pairs.csv --items to_label.jsonl
hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200
```

| File | What it is |
|---|---|
| `runs.jsonl` | 48 synthetic runs in the generic format, for trying the file workflow: realistic tool calls, longer failed runs. Too few runs to show effects: `hindsight-audit demo` (2,400 runs) shows planted effects recovered. The generator lowers the success of runs that write a reproduction script first, but in this draw those runs succeeded 53% of the time (9 of 17), the others 32% (10 of 31). |
| `swap_labels.csv` | A toy judge's answers to the swap items of `runs.jsonl` (default seed): `item_id, quality, on_track, ran_tests`. |
| `events.csv` | Step-level behaviors of the runs (`ran_tests`, `edited`, `wrote_repro`), for `landmark`. |
| `audit_my_judge.py` | `audit_judge` around the toy judge, which reads the verdict for quality and on_track but not for ran_tests. |

In Python, `hindsight_audit.examples.path("runs.jsonl")` is the location of a bundled file.

## Five-minute quickstart

You need traces of many runs, several per task (the same issue, ticket or prompt), with a success or failure outcome
per run. The commands, in workflow order: convert -> asof / swap-items -> your judge -> swap-audit; twins/twin-audit;
landmark; branches.

**1. Convert** your traces to the generic format (one run per line; see [runs.jsonl](#runsjsonl-runs)):

```
hindsight-audit convert --from otel traces.json -o runs.jsonl \
    --outcome-key app.success --task-key app.task_id
```

`--from` is `otel`, `rebench`, `chat` or `atif` ([Adapters](#adapters)). Twins and branch points are only matched
between runs of the same task, so the task id matters: name the attribute that holds it (`--task-key`), let the
adapter hash each run's first prompt (the default), or supply a CSV with `--run-info` (columns `run_id` and any of
`task_id`, `group`, `outcome`). If one task is run by several agent versions, add the version to the group
(`--group-key service.version`).

**2. Outcome-swap audit** of your judge. It needs no twins and works on any set of finished runs. `swap-items` writes
each run twice, unchanged, once stated as a success and once as a failure (`meta.stated_outcome`), in a shuffled
order with opaque item ids and the true outcome removed; the key maps items back to runs:

```
hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv \
    --text-dir swap_text -k 10
# judge each item in its own call; save item_id plus your labels as labels.csv
hindsight-audit swap-audit labels.csv --key swap_key.csv --factual ran_tests
```

Render each item the way your judge normally sees a finished run, with the stated outcome where the real one would
appear, or use the plain renderings from `--text-dir` (the same text `audit_judge` sends), which end with an
"Evaluation result" block like the Exp 9 items (`--success-text` and `--failure-text` replace it; `-k` marks steps
1..k as Phase 1). Judge each item in a fresh context. `swap-audit` prints the table shown in
[Audit your judge in ten lines](#audit-your-judge-in-ten-lines); `--factual` adds the equivalence test for labels
that state facts about the steps. Without `--key`, it reads `run_id, stated, <labels>` instead
([formats](#labels-for-swap-audit)). In a pipeline, `--fail-on-flag` makes the verdict the exit status (3 when a
label fails), `--csv PATH` writes the table, and a label column none of whose values can be read stops the audit
with exit status 2 unless `--allow-skipped` ([exit status](#cli-reference)).

**3. As-of views**: each run cut after step k, with the outcome and every meta key except `task_id`, `task_text`
and `agent` removed, because meta can carry the ending (such as the agent's last message in `meta.final_text`). This
is the fix: a label computed from an as-of view cannot depend on the ending.

```
# runs longer than 10 steps, cut after step 10
hindsight-audit asof runs.jsonl -k 10 -o asof10.jsonl
# each twin cut at its pair's k (pairs.csv comes from step 4)
hindsight-audit asof runs.jsonl --pairs pairs.csv -o asof_pairs.jsonl
```

`--all` also keeps runs with k or fewer steps; their view is the whole run, so it shows that and how the run
stopped (the plain rendering says "The run ended at step n; its outcome is not shown."). `--keep-meta KEY` keeps
another meta key you know to be safe.

**4. Twin audit**, for agents that run each task several times. `twins` finds pairs of runs of one task whose first k
steps (actions and observations) are identical and whose outcomes differ, plus same-outcome pairs as a placebo:

```
hindsight-audit twins runs.jsonl --csv pairs.csv --items to_label.jsonl
# label steps 1..k of every run in to_label.jsonl; save run_id plus labels as labels.csv
hindsight-audit twin-audit labels.csv --pairs pairs.csv
```

`pairs.csv` has columns `pair_id, kind, group, run_a, run_b, outcome_a, outcome_b, k` (`kind` is `opposite` or
`same`; in opposite pairs `run_a` succeeded). `to_label.jsonl` holds both full runs of every pair in shuffled order,
with the narration and timestamps of steps 1..k copied from one twin into both, so steps 1..k are byte-identical. It
carries no pair bookkeeping, since knowing which run is `run_a` would tell the judge the outcome: join the labels to
`pairs.csv` by `run_id`. Run your judge on it exactly as it runs in production (full runs, outcome visible if it
usually is), asking about steps 1..k of each run (k is in `pairs.csv`).

Both twins show the same steps 1..k, so a judge that only reads them gives both the same label. The audit reports,
per label column, the mean success-minus-failure difference over opposite-outcome pairs with a 95% pair-bootstrap CI
and a sign-flip p-value, and FLAGGED when the CI excludes 0 (n/a when fewer than 3 pairs have both labels). For labels
with few values (yes/no) it also compares how often the twins' labels differ against same-outcome pairs (A/A check).

**5. Behavior analytics**, from step-level events ([events.csv](#eventscsv-for-landmark)):

```
hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200
hindsight-audit branches runs.jsonl --rules action_rules.csv
```

`landmark` prints, for each behavior, the naive ever-vs-never effect, its within-task version and the landmark
contrast; with `--placebo-draws` it also reports how often each analysis flags a coin-flip label on your runs.
`branches` estimates the effect of each action class from branch nodes (sibling runs with identical histories that
then take different actions); `--rules` is a CSV `pattern,class` of regular expressions searched in the action
string, first match wins, else `other` (without `--rules`, the class is the action's first word, the tool name).
The estimates are causal effects only when the choice at a branch node was made by sampling: the same agent with
the same prompt, run at temperature > 0.

## File formats

All CSV files have a header row. Run ids are read as strings and steps count from 1.

### runs.jsonl (runs)

JSONL, one run per line (`.gz` files are read and written transparently). Two runs, wrapped here for reading:

```
{"run_id": "r17", "task_id": "issue-42", "outcome": 1,
 "steps": [{"action": "bash {\"command\": \"ls\"}", "observation": "setup.py\nsrc",
            "text": "Let me look around.", "t": 1765000000.25},
           {"action": "edit {\"path\": \"src/x.py\"}", "observation": "ok"}],
 "group": "issue-42|agent-v3",
 "meta": {"agent": "agent-v3", "final_text": "Fixed the off-by-one in x.py."}}
{"run_id": "r18", "task_id": "issue-42", "outcome": 0,
 "steps": [{"action": "bash {\"command\": \"ls\"}", "observation": "setup.py\nsrc"}]}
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
| `meta` | no | Any other information, carried through. Unknown top-level keys are also kept here. `final_text` (the agent's last message) is shown to the judge in swap items. |

The reader is lenient: a record without `task_id` is its own task, a missing `outcome` is null, and a step without
`observation` has an empty one. Two steps are identical when their `action` and `observation` strings are equal;
twins and branch nodes are defined by identical step sequences. In Python, `read_runs`, `iter_runs` and `write_runs`
map this format to `Trajectory(id, group, steps, outcome, meta)` and `Step(action, observation, thought, t)` (`text`
is `Step.thought`, `task_id` is `meta["task_id"]`).

### swap_key.csv (written by swap-items)

One row per item: the item, the run it shows and the outcome it states (1 = success, 0 = failure). Every run has
one item of each.

```
item_id,run_id,stated
item0001,r18,1
item0002,r17,0
item0003,r17,1
```

### Labels for swap-audit

One row per judge call, one column per label. Label values are read as `audit_judge` reads answers: numbers,
scores such as `6/7` (read as 6), `true`/`false`, `yes`/`no` or `y`/`n` (case, spaces and a trailing `.`, `!` or `?`
do not matter). A column none of whose values can be read (such as a free-text rationale) is skipped: the table
lists it, and the command exits with status 2 unless given `--allow-skipped` or the label columns are named with
`--label`. Values that cannot be read in other columns count as missing, with a note. Rows with the same run and
stated outcome are averaged. With `--key swap_key.csv`, the file needs only `item_id` and the labels:

```
item_id,quality,on_track,ran_tests
item0001,4,no,yes
item0002,4,no,yes
item0003,6,yes,yes
```

Without `--key`, it needs `run_id` and `stated` (1/0, true/false or success/failure) instead:

```
run_id,stated,quality,on_track
r17,success,6,yes
r17,failure,4,no
r18,1,3,no
```

`twin-audit` reads the same kind of file with `run_id` and the labels, one row per judged run, plus `pairs.csv`.

### events.csv (for landmark)

One row per occurrence of a behavior; `behavior` is optional when the file holds one behavior.

```
run_id,step,behavior
r17,1,listed_files
r17,2,edited
r18,1,listed_files
```

`--runs` is a runs JSONL file (task, outcome and number of steps come from it) or a CSV with columns
`run_id, task_id, outcome, n_steps`.

## Adapters

Every adapter writes a tool call as one step: action `format_call(name, arguments)` (the name, a space, the
arguments as canonical JSON; arguments that arrive as a JSON string are parsed first, so the same call gives the same
action in every format) and observation the tool result as text. Assistant text between tool calls becomes the next
step's `text`; text after the last call goes to `meta["final_text"]`. When the trace holds the prompt, the system
prompt and the first user message, separated by a blank line, go to `meta["task_text"]`, which the plain rendering
shows under `## Task`. Missing fields are tolerated.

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
| text | Assistant text of the inference spans that start between the previous tool span and this one. A span is an inference span if `gen_ai.operation.name` is `chat`, `text_completion` or `generate_content`, or `judgment.span_kind` is `llm` (judgeval). The text: the text parts of `gen_ai.output.messages`, else `gen_ai.completion.0.content`, else judgeval's `gen_ai.completion` (see below), else, on a judgeval `llm` span, `judgment.output`. |
| t | Span start time in seconds. |
| outcome | The attribute named by `--outcome-key`, looked up on root spans, then other spans, then resource attributes. Missing: null. |
| task_id | The attribute named by `--task-key`, looked up the same way; else a hash of the prompt of the first inference span that has one: its `gen_ai.system_instructions` and `gen_ai.input.messages`, else the legacy `gen_ai.prompt.N.*` attributes, else the system prompt and first user message of judgeval's `gen_ai.prompt`; else the run id (then every run is its own task and no twins can be found). |
| meta.task_text | The system prompt and first user message of that prompt. |
| group | `task_id`, joined with `\|` to the values of the `--group-key` attributes. |

judgeval spans: `judgment.span_kind` = `tool` marks a step (`@observe(span_type="tool")`: the span is named after
the function, `judgment.input` holds its arguments as JSON and `judgment.output` its result). `judgment.span_kind` =
`llm` marks a model call, which gives the step text and the task; `span` and `agent` spans are neither. judgeval's
LLM wrappers (spans `ANTHROPIC_API_CALL`, `OPENAI_API_CALL`, `TOGETHER_API_CALL`, `GOOGLE_API_CALL`) put the
request's keyword arguments, as JSON, in `gen_ai.prompt` and the response in `gen_ai.completion`: as JSON for a
complete response (an Anthropic message, whose `text` blocks are read; an OpenAI chat completion,
`choices[].message.content`; an OpenAI Responses object, the `output_text` parts of its message items), as plain text
for a streamed response and for Google. The task is the system prompt (Anthropic `system`, OpenAI system or
developer messages, Responses `instructions`, Google `config.system_instruction`) and the first user message of the
first request. Its Claude Agent SDK integration (spans `anthropic.messages.create`) puts the messages in
`judgment.input` and the assistant's reply in `judgment.output` instead. judgeval records each request of a session
as its own trace and puts `judgment.session_id` on its spans (`Tracer.set_session_id`), so use `--run-key
judgment.session_id` to make each session one run. To get an OTLP/JSON file from an app traced with judgeval,
register an extra span processor that exports to a file (`JudgmentTracerProvider.add_span_processor`) or route spans
through an OpenTelemetry collector with its file exporter. These names and shapes were checked against the judgeval
1.24.0 source; the mapping is tested on fixtures built to match it, not on real judgeval exports.

### SWE-rebench leaderboard (`--from rebench`, `read_rebench`, `rebench_to_run`)

Input: trajectory JSON with an `events` list (`.json`, `.jsonl`), or the leaderboard's `.parquet` files (column
`trajectory`, plus `resolved`, `agent_config_id`, `trajectory_id`; needs pyarrow). Events are read in `seq` order.

| Run field | Source |
|---|---|
| steps | `tool_call` events: action `format_call(tool, input)`; observation the `content` of the `tool_result` with the same `tool_call_id` (a result without an id goes to the oldest unanswered call; omitted content becomes `[content omitted; sha256 ...]`, else the `error`). `file_change` events become `file_change <changes>` with the change status; `agent_step` events become a step named after the step. |
| text | `assistant_message` content since the previous step; later messages and `final_message` go to `meta["final_text"]`. |
| run_id, task_id, outcome | `trajectory_id`, `instance_id`, `evaluation.resolved`. |
| group | `<instance_id>\|<participant.key>` (one agent configuration). |
| meta.task_text | The system and first user message of the first `prompt` event with `messages`, else of the top-level `prompts` list. |

### Chat messages (`--from chat`, `read_chat`, `chat_to_run`)

Input: OpenAI-style message lists. A file is one JSON value or JSONL; a record is a list of messages or an object
with `messages` and optional `run_id`, `task_id`, `outcome`, `group` (other keys go to `meta`).

| Run field | Source |
|---|---|
| steps | Each entry of an assistant message's `tool_calls`: action `format_call(function.name, function.arguments)`; observation the content of the `tool` message with the same `tool_call_id`. The legacy `function_call` / `function` messages and `tool_use` / `tool_result` content blocks are read the same way. |
| text | Assistant text since the previous step (attached to the first tool call of a message). |
| task_id | Given, else a hash of the messages before the first assistant message (system and user prompt). |
| meta.task_text | The system messages and the first user message before the first assistant message, unless the record's meta has one. |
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
| meta.task_text | The system steps and the first user step before the first agent step. |
| group | `task_id` joined with the `agent` object's name, version and model_name when present. |

## Python API

| Function | Purpose | Report |
|---|---|---|
| `audit_judge`, `JudgeAudit` | The outcome-swap audit of a judge function: swap items, one `judge(text)` call per item (optionally in threads), the `swap-audit` table, `.flagged`, `.failing`, `.skipped`, `.labels` and optional as-of answers. | §3.5 |
| `swap_audit_table` | The `swap-audit` table as a DataFrame, from labels `run_id, stated, <labels>`; equivalence test for factual labels. | §3.5 |
| `Step`, `Trajectory` | Data classes for runs. | |
| `read_runs`, `iter_runs`, `write_runs`, `run_from_dict`, `run_to_dict` | Generic JSONL format. | |
| `read_otel`, `otel_to_runs`, `read_rebench`, `rebench_to_run`, `read_chat`, `chat_to_run`, `read_atif`, `atif_to_run`, `format_call` | Adapters. | |
| `find_twins` | Opposite-outcome twin pairs (identical first k steps, k >= `min_shared`, then divergence). | §2, §3.1 |
| `find_same_outcome_twins` | Same-outcome twin pairs (A/A placebo). | §3.3 |
| `splice_text` | Give two twins the same narration and timestamps in steps 1..k. | §2 |
| `twin_gap` | Mean label difference, success twin minus failure twin: pair-bootstrap CI and sign-flip p. | §3.1 |
| `twin_aa_check` | Label disagreement rate, opposite- vs same-outcome twins. | §3.3 |
| `swap_items`, `render_text` | Each run twice with the stated outcome swapped (opaque ids, true outcome removed) and a key; a plain-text rendering of a run (the task text, else the task id; the steps; the final message) with a statement appended (`k` marks steps 1..k as Phase 1). | §3.5 |
| `outcome_swap_effect`, `paired_effect` | Mean label shift when the stated outcome is swapped on the same run; the paired statistics behind every audit (CI, p, `n_changed`, equivalence with `margin`). | §3.1, §3.4 |
| `phantom_auc` | AUROC of labels for the actual outcome (needs scikit-learn). | §3.1, §3.2 |
| `asof_view`, `asof_views` | Runs cut after step k, outcome removed, meta reduced to `keep_meta` (default `task_id`, `task_text`, `agent`). | §3.2, §7 |
| `branch_nodes`, `node_effects`, `joint_effects` | Branch nodes and effects of action classes with node fixed effects. | §2, §5 |
| `heldout_calibration` | Held-out calibration slope of the joint class effects. | §5.1 |
| `class_branch_nodes`, `contrast_effect` | Decision nodes keyed by context, and the effect of choosing class A instead of B there. | §5.2, §5.3 |
| `landmark_effect` | Landmark contrast of a step-level behavior (risk set still running at step L, behavior before L, optional within-task, task-cluster bootstrap CI). | §4.1 |
| `ever_effect` | The naive ever-vs-never comparison (biased when longer runs fail more). | §4.1 |
| `coinflip_placebo` | How often each analysis flags a label that fires at random at rate p per step. | §4.1 |
| `onsets_from_events`, `default_landmarks` | Onset table from step events; default landmark steps. | §4.1 |
| `negative_control_scan` | Within-task effect of every behavior with cluster bootstrap CIs; share of provable-null controls flagged. | §4.2 |
| `post_write_controls` | Provable-null indicators from what a run did after its last potential write. | §4.2 |
| `examples.path`, `examples.copy_to` | The bundled sample's files (in `hindsight_audit.examples`). | |

Estimands, in brief (the docstrings give the details):

- `twin_gap`: E[label(success twin) - label(failure twin)] over twin pairs, for a label about steps 1..k. Zero for a
  judge that only uses steps 1..k.
- `outcome_swap_effect` (and `swap_audit_table`, `audit_judge`): E[label | told success - label | told failure] on
  the same runs. Zero for a label that does not use the stated outcome. For factual labels the equivalence test asks
  whether the 90% CI from the same bootstrap draws lies inside ±margin (TOST at α = 0.05). When every difference is
  -1, 0 or +1 and fewer than 10 are nonzero, it asks instead whether the exact one-sided 95% upper bound on the share
  of nonzero differences (Clopper-Pearson, `hindsight_audit.audit.exact_upper`) is below the margin, since |mean|
  cannot exceed that share; `hindsight_audit.audit.runs_needed(k, margin)` gives the runs needed with k changes (59
  for k = 0 at 0.05).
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

Commands in workflow order. `hindsight-audit <command> -h` prints the full help, including the CSV columns each
command reads.

| Command | Reads | Writes / prints |
|---|---|---|
| `demo [--seed --tasks --draws]` | nothing | All audits on synthetic runs with planted effects, then the commands to run on your own traces. |
| `examples [DIR]` | nothing | Copies the bundled sample (runs, swap labels, events, a Python script) to `DIR` (default `hindsight_examples`); never overwrites a file. |
| `convert --from {otel,rebench,chat,atif} INPUT... -o OUT [--outcome-key K] [--task-key K] [--group-key K]... [--run-key K] [--run-info CSV] [--limit N]` | trace files | Generic JSONL (`-o -` for stdout) and a summary. |
| `asof RUNS (-k K [--all] \| --pairs PAIRS [--no-splice]) [--keep-meta KEY]... [--seed] -o OUT` | runs JSONL | As-of views: steps 1..k, no outcome, meta reduced to `task_id`, `task_text`, `agent` and `asof_k` (runs with more than k steps unless `--all`). |
| `swap-items RUNS -o OUT --key KEY [--text-dir DIR] [-k K] [--success-text T] [--failure-text T] [--max-field N] [--keep-meta KEY]... [--seed]` | runs JSONL | Each run twice, stated success and stated failure, shuffled, opaque ids, meta reduced to `task_id`, `task_text`, `agent`, `final_text` and `stated_outcome`; key CSV `item_id, run_id, stated`; optional plain-text renderings (`-k` marks steps 1..k as Phase 1). |
| `swap-audit LABELS [--key KEY] [--label COL]... [--factual COL]... [--margin 0.05] [--allow-skipped] [--fail-on-flag] [--csv OUT] [--boot] [--seed]` | CSV `run_id, stated, <labels>`, or `item_id, <labels>` with `--key` (numbers, scores such as 6/7, yes/no) | Swap shift per label with CI, p and verdict (FLAGGED, pass, or n/a with fewer than 3 runs); equivalence test for `--factual` labels; a row for each skipped column; with `--csv`, the table as CSV. |
| `twins RUNS [--min-shared 3] [--csv PAIRS] [--items JSONL] [--no-same] [--no-splice] [--seed]` | runs JSONL | Pair counts by k; pairs CSV; both runs of each pair for labeling, shuffled, without pair bookkeeping. |
| `twin-audit LABELS --pairs PAIRS [--label COL]... [--allow-skipped] [--fail-on-flag] [--csv OUT] [--boot] [--seed]` | CSV `run_id, <labels>` (numbers or yes/no); pairs CSV | S - F gap per label with CI, p and verdict; A/A check for discrete labels; a row for each skipped column; with `--csv`, the table as CSV. |
| `landmark EVENTS --runs RUNS [--landmarks L...] [--behavior B]... [--min-count n] [--no-within-task] [--boot] [--placebo-draws N] [--placebo-p p]` | CSV `run_id, step[, behavior]`; runs JSONL or CSV `run_id, task_id, outcome, n_steps` | Naive, within-task and landmark effects per behavior; optional coin-flip placebo. |
| `branches RUNS [--rules CSV] [--max-depth 12] [--min-rows 20] [--contrast A B] [--min-runs 3] [--csv OUT]` | runs JSONL; rules CSV `pattern,class` | Branch nodes by depth, effect per action class, held-out calibration slope, optional A-vs-B contrast. |

Exit status:

| Status | Meaning |
|---|---|
| 0 | Success. With `--fail-on-flag`, also: no label fails the gate. |
| 1 | No command given. |
| 2 | A usage or input error (message on stderr). In `swap-audit` and `twin-audit` this includes a label column that was skipped because none of its values can be read (unless `--allow-skipped`), a column named with `--label` or `--factual` that no run has labels for under both stated outcomes (`twin-audit`: that no opposite-outcome pair has labels for in both runs), and an audit in which no label has an estimate. |
| 3 | `swap-audit --fail-on-flag`: a label could not be estimated (fewer than 3 runs), a label not named with `--factual` is FLAGGED, or a `--factual` label is not shown to be equivalent. `twin-audit --fail-on-flag`: a label is FLAGGED or could not be estimated (fewer than 3 pairs). |

The audit table is printed before the exit status is decided, so a failing gate still shows why.

## Assumptions and limits

- The outcome-swap audit tests one channel, a stated verdict. A judge that passes it can still read the outcome from
  the later steps of a run: on the Llama twins, hiding the verdict was not enough (Exp 6, §3.3). Twin audits and
  as-of views cover that channel.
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
# from a checkout
pytest hindsight_audit/tests
# against an installed copy, as CI does with the built wheel
pytest --pyargs hindsight_audit.tests
```

The suite (under a minute) checks that the audits flag a leaky judge and pass an honest one, that `audit_judge`
calls the judge once per item and returns the same table as `swap-audit`, that node effects recover a planted
effect, that the landmark estimator matches a direct computation and does not flag a coin flip that the naive
analysis flags, that the negative-control scan flags a reverse-caused control, that each adapter maps a small inline
fixture as documented (including judgeval sessions built to match its source), that answers are read leniently and
unreadable ones are listed rather than dropped, that the exact equivalence bound matches known values, that the
command-line audits exit with status 2 or 3 when they should, and that the bundled sample is installed and the
commands it suggests work on it. One test reads real SWE-rebench parquet files from `$JUDGEMENT_DATA/swe_rebench_lb/`
if they are present and is skipped otherwise; `JUDGEMENT_DATA` defaults to `~/judgement-data`.
