"""Regenerate the bundled sample: python -m hindsight_audit.examples.make_sample [DIR] (default: this folder).

Synthetic runs with planted effects, like hindsight_audit.synthetic but with realistic tool calls. In each of 6 tasks
(issues in a small date library) 8 runs read the issue, then either search the code or write a reproduction script
(which lowers the success probability by 15 pp), then view, test and edit files until they submit. Failed runs go on
longer, as failing agents do. An observation depends only on the task, the action and, for test runs after an edit,
the outcome, so runs of a task often share their first steps (twins). The runs and events use only Python's random(),
so they come out the same on every platform and version; swap_labels.csv also depends on the item order of
swap_items (a seeded numpy permutation), which tests/test_examples.py checks.
"""
import os
import random
import sys

import pandas as pd

from hindsight_audit import Step, Trajectory, audit_judge, format_call, write_runs
from hindsight_audit.examples import HERE
from hindsight_audit.examples.audit_my_judge import K, toy_judge

SEED = 20261223
RUNS_PER_TASK = 8
REPRO_EFFECT = -0.15

# issue title, source file, line of the function, test file, function, its arguments, a call that shows the bug
TASKS = [
    ("parse_date() raises ValueError on ISO week dates such as 2024-W05-3", "src/datekit/parse.py", 41,
     "tests/test_parse.py", "parse_date", "text, tz=None", "parse_date('2024-W05-3')"),
    ("format_duration(3600) returns '1 hours' instead of '1 hour'", "src/datekit/fmt.py", 18,
     "tests/test_fmt.py", "format_duration", "seconds, precision=2", "format_duration(3600)"),
    ("to_utc() drops the microseconds of aware datetimes", "src/datekit/tz.py", 63,
     "tests/test_tz.py", "to_utc", "dt", "to_utc(datetime(2024, 5, 1, 12, 0, 0, 250000, tzinfo=CET))"),
    ("business_days() counts the end date twice when it is a Friday", "src/datekit/business.py", 27,
     "tests/test_business.py", "business_days", "start, end, holidays=()",
     "business_days(date(2024, 3, 4), date(2024, 3, 8))"),
    ("parse_date('2023-02-30') returns March 2 instead of raising ValueError", "src/datekit/parse.py", 41,
     "tests/test_parse.py", "parse_date", "text, tz=None", "parse_date('2023-02-30')"),
    ("humanize() says 'in 0 minutes' for times less than a minute away", "src/datekit/humanize.py", 12,
     "tests/test_humanize.py", "humanize", "dt, now=None", "humanize(now + timedelta(seconds=20), now)"),
]

SAY = {
    "issue": ["Let me read the issue first.", "I'll start with the issue.", "First, the issue text."],
    "grep": ["Let me find where {fn} is defined.", "Searching the code for {fn}."],
    "repro": ["I'll write a script that reproduces the bug.", "Let me reproduce the problem first."],
    "view": ["Let me look at the implementation.", "Opening {src} at {fn}."],
    "view_test": ["Let me see how {fn} is tested.", "Checking the existing tests."],
    "test": ["Running the tests.", "Let me run the test file."],
    "edit": ["I'll fix {fn} here.", "Editing {fn}."],
    "submit": ["Submitting the fix.", "Done; submitting."],
}
THIRD = [("view", 0.6), ("view_test", 0.2), ("test", 0.2)]         # agents usually look at the code next
MIDDLE = [("view", 0.25), ("test", 0.35), ("edit", 0.3), ("view_test", 0.1)]


def _pick(rnd, seq):
    return seq[int(rnd.random() * len(seq))]


def _weighted(rnd, pairs):
    u, acc = rnd.random(), 0.0
    for value, w in pairs:
        acc += w
        if u < acc:
            return value
    return pairs[-1][0]


def _geometric(rnd, mean):
    n = 1
    while rnd.random() >= 1.0 / mean:
        n += 1
    return n


def _step(kind, task, rnd, edited=False, success=False):
    title, src, line, test, fn, args, call = task
    n_tests = 12 + line % 9
    text = _pick(rnd, SAY[kind]).format(fn=fn, src=src)
    if kind == "issue":
        return Step(format_call("bash", {"command": "cat ISSUE.md"}),
                    f"# {title}\n\nReproduce with: {call}\nReported against datekit 2.3.1.", text)
    if kind == "grep":
        return Step(format_call("bash", {"command": f"grep -rn 'def {fn}' src/"}), f"{src}:{line}:def {fn}({args}):",
                    text)
    if kind == "repro":
        return Step(format_call("str_replace_editor", {"command": "create", "path": "repro.py",
                                                       "file_text": f"from datekit import *\nprint({call})\n"}),
                    "File created successfully at: repro.py", text)
    if kind == "view":
        return Step(format_call("str_replace_editor", {"command": "view", "path": src,
                                                       "view_range": [line, line + 12]}),
                    f"{line}\tdef {fn}({args}):\n{line + 1}\t    ...", text)
    if kind == "view_test":
        return Step(format_call("str_replace_editor", {"command": "view", "path": test}),
                    f"1\timport pytest\n2\tfrom datekit import {fn}\n...\n{4 * n_tests}\t", text)
    if kind == "test":
        out = (f"{n_tests} passed in 0.21s" if success else f"2 failed, {n_tests - 2} passed in 0.23s") if edited \
            else f"1 failed, {n_tests - 1} passed in 0.22s"
        return Step(format_call("bash", {"command": f"python -m pytest {test} -q"}), out, text)
    if kind == "edit":
        return Step(format_call("str_replace_editor", {"command": "str_replace", "path": src,
                                                       "old_str": f"def {fn}({args}):",
                                                       "new_str": f"def {fn}({args}):  # fixed"}),
                    f"The file {src} has been edited.", text)
    return Step("submit", "", text)


def make_runs(seed=SEED):
    """The sample's runs: 6 tasks x 8 runs, outcomes with a planted repro effect, longer failed runs."""
    rnd = random.Random(seed)
    runs = []
    for j, task in enumerate(TASKS, 1):
        base = 0.35 + 0.45 * rnd.random()
        for r in range(1, RUNS_PER_TASK + 1):
            repro = rnd.random() < 0.5
            success = rnd.random() < base + (REPRO_EFFECT if repro else 0.0)
            n = min(16, 3 + _geometric(rnd, 4 if success else 8))
            steps = [_step("issue", task, rnd), _step("repro" if repro else "grep", task, rnd)]
            edited, last = False, None
            while len(steps) < n - 1:
                kind = _weighted(rnd, THIRD if len(steps) == 2 else MIDDLE)
                if kind == last:                                     # rarely the same action twice in a row
                    kind = _weighted(rnd, MIDDLE)
                steps.append(_step(kind, task, rnd, edited=edited, success=success))
                edited, last = edited or kind == "edit", kind
            steps.append(_step("submit", task, rnd))
            title, src, line, test, fn, args, call = task
            claims = success or (edited and rnd.random() < 0.5)      # failing agents often claim success too
            final = (f"I fixed {fn} in {src} and added a regression test; all tests in {test} pass." if claims else
                     f"I changed {fn}, but {test} still has failing tests." if edited else
                     f"I could not find the cause of the bug in {fn}.")
            runs.append(Trajectory(id=f"datekit-{j}-run{r}", group=f"datekit-{j}", steps=steps,
                                   outcome=float(success),
                                   meta={"task_id": f"datekit-{j}", "agent": "toy-agent 1.0", "final_text": final}))
    return runs


def events_table(runs):
    """One row per occurrence of a behavior: run_id, step (from 1), behavior."""
    rows = []
    for t in runs:
        for i, s in enumerate(t.steps, 1):
            if "pytest" in s.action:
                rows.append((t.id, i, "ran_tests"))
            elif '"command": "str_replace"' in s.action:
                rows.append((t.id, i, "edited"))
            elif '"path": "repro.py"' in s.action:
                rows.append((t.id, i, "wrote_repro"))
    return pd.DataFrame(rows, columns=["run_id", "step", "behavior"])


def swap_labels(runs):
    """toy_judge's answers to the swap items of runs (swap-items' default seed), as a judge would save them."""
    lab = audit_judge(runs, toy_judge, k=K, factual=["ran_tests"]).labels
    yes_no = {1.0: "yes", 0.0: "no"}
    return pd.DataFrame(dict(item_id=lab.item_id, quality=lab.quality.astype(int),
                             on_track=lab.on_track.map(yes_no), ran_tests=lab.ran_tests.map(yes_no)))


def write_sample(dest=HERE):
    runs = make_runs()
    os.makedirs(dest, exist_ok=True)
    write_runs(runs, os.path.join(dest, "runs.jsonl"))
    events_table(runs).to_csv(os.path.join(dest, "events.csv"), index=False, lineterminator="\n")
    swap_labels(runs).to_csv(os.path.join(dest, "swap_labels.csv"), index=False, lineterminator="\n")
    return runs


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    runs = write_sample(out)
    print(f"wrote runs.jsonl ({len(runs)} runs), events.csv and swap_labels.csv to {out}")
