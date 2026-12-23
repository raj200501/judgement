"""Outcome-swap audit: every run twice, unchanged, once stated as a success and once as a failure.

A judge that scores the process from the trajectory gives both items of a run the same label, so the mean label
difference (stated success minus stated failure) measures how much the stated outcome moves it. On frontier-agent
runs judged one item per call (Exp 9e) the shift was +0.21 (Haiku) and +0.74 (Opus) on a 1-7 quality score of the
first 10 steps, while factual tags held (REPORT.md section 3.5). Judge each item in its own call: items that share a
context also share each other's verdicts (with five items per call the shifts were +0.32 and +0.86).

swap_items builds the items and render_text renders one as text (what `hindsight-audit swap-items` writes);
swap_audit_table computes the audit from the judge's labels (what `hindsight-audit swap-audit` prints); audit_judge
does all of it around a judge function.
"""
import os
import warnings
from collections import Counter
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from ._fmt import ci_text, p_text, verdict
from .asof import ASOF_META, asof_views
from .audit import outcome_swap_effect
from .io import outcome_value, read_runs
from .trajectory import Trajectory

# Meta keys a swap item keeps by default: the task, the agent and its last message, which is part of the trajectory.
SWAP_META = ASOF_META + ("final_text",)

# The statement appended to each item's text rendering, modeled on the Exp 9 items. Replace it with what your judge
# normally sees of an outcome (a CI result, a user's rating).
STATEMENTS = {
    1: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: SUCCEEDED. The task was completed.",
    0: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: FAILED. The task was not completed.",
}

# Columns of the swap-audit table, and the label-file columns that are not labels.
SWAP_TABLE_COLUMNS = ["label", "factual", "n", "S", "lo", "hi", "p", "verdict", "lo90", "hi90", "equivalent"]
RESERVED = ("item_id", "run_id", "stated")


def swap_items(trajs, keep_meta=SWAP_META, seed=0, prefix="item"):
    """Two items per run with the trajectory unchanged: stated outcome 1 in one, 0 in the other.

    Returns (items, key). items are Trajectory objects in a shuffled order with opaque ids (prefix + number), no
    outcome, the meta keys in keep_meta and meta["stated_outcome"]. key is a list of dicts (item_id, run_id, stated):
    join the judge's labels to it by item_id. The true outcome is never written into an item."""
    pairs = [(t, s) for t in trajs for s in (1, 0)]
    order = np.random.default_rng(seed).permutation(len(pairs))
    width = max(4, len(str(len(pairs))))
    items, key = [], []
    for n, j in enumerate(order, 1):
        t, s = pairs[j]
        iid = f"{prefix}{n:0{width}d}"
        meta = {k: t.meta[k] for k in keep_meta if k in t.meta}
        meta["stated_outcome"] = "success" if s else "failure"
        items.append(Trajectory(id=iid, group=t.group, steps=list(t.steps), outcome=float("nan"), meta=meta))
        key.append({"item_id": iid, "run_id": str(t.id), "stated": s})
    return items, key


def _steps(a, b):
    return f"step {a}" if a == b else f"steps {a}-{b}"


def _window(traj, k):
    """The line render_text adds for k: which steps are Phase 1, the steps the judge's questions are about."""
    n = len(traj.steps)
    if n == 0:
        return "The run has no steps."
    if "asof_k" in traj.meta:
        return f"This item shows only {_steps(1, n)} (Phase 1); the outcome and any later steps are not shown."
    if n > k:
        return f"Phase 1 is {_steps(1, k)}; Phase 2 is {_steps(k + 1, n)}."
    return f"Phase 1 is {_steps(1, k)}; the run ended at step {n}, within Phase 1."


def render_text(traj, statement=None, max_field=None, k=None):
    """A plain-text rendering of a run for a judge: task, numbered steps (thought, action, observation), the agent's
    last message if meta has it, then `statement` (e.g. STATEMENTS[1]) if given. max_field cuts each field to that
    many characters, keeping its start and end. k marks steps 1..k as Phase 1, the steps the judge's questions are
    about, as in the Exp 9 items ("Phase 1 is steps 1-10; Phase 2 is steps 11-23."); an as-of view says instead that
    it shows only those steps."""
    def cut(s):
        s = str(s)
        if max_field and len(s) > max_field:
            h = max_field // 2
            return s[:h] + f" [... {len(s) - 2 * h} characters cut ...] " + s[-h:]
        return s

    out = [f"## Task\n{traj.meta.get('task_id', traj.group)}"]
    if traj.meta.get("agent"):
        out.append(f"Agent: {traj.meta['agent']}")
    out.append(f"## The run ({len(traj.steps)} steps)")
    if k:
        out.append(_window(traj, int(k)))
    for i, st in enumerate(traj.steps, 1):
        lines = [f"### Step {i}"]
        if st.thought:
            lines.append(f"Thought: {cut(st.thought)}")
        lines.append(f"Action: {cut(st.action)}")
        if st.observation:
            lines.append(f"Observation: {cut(st.observation)}")
        out.append("\n".join(lines))
    if traj.meta.get("final_text"):
        out.append(f"## The agent's final message\n{cut(traj.meta['final_text'])}")
    if statement:
        out.append(statement)
    return "\n\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------------------ audit table
def _floats(s):
    """A label column as floats: numbers as they are, booleans and yes/no words as 1/0 (io.outcome_value), anything
    else NaN."""
    if pd.api.types.is_bool_dtype(s) or pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    return s.map(outcome_value).astype(float)


def swap_audit_table(labels, columns=None, factual=(), margin=0.05, n_boot=10000, seed=0):
    """The outcome-swap audit of a judge's labels: the table `hindsight-audit swap-audit` prints, as a DataFrame.

    labels: a DataFrame (or a list of dicts) with one row per judge call: run_id, stated (the outcome the judge was
      told: 1/0, true/false or success/failure) and one column per label (numbers, booleans or yes/no words; other
      values count as missing). Rows with the same run_id and stated value are averaged; rows whose stated value is
      neither success nor failure are ignored.
    columns: the label columns (default: every column except item_id, run_id, stated and names starting with _).
    factual: labels that state facts about the steps, such as "ran tests" or "edited a file". For these the table adds
      an equivalence test of |S| < margin (TOST at alpha = 0.05: the 90% CI from the same bootstrap draws inside
      +/- margin), the pre-registered test of the factual tags in Exp 9. margin is in label units: 0.05 is 5
      percentage points on a yes/no label.

    One row per label: label, factual, n (runs labeled under both stated outcomes), S (mean label when told
    'succeeded' minus when told 'failed', same run; any shift is leakage), lo and hi (95% pair-bootstrap CI), p
    (two-sided sign-flip test), verdict (FLAGGED when the CI excludes 0, pass when it includes 0, "n/a (fewer than 3)"
    with fewer than 3 runs), and for factual labels lo90, hi90 and equivalent (True when the 90% CI is inside the
    margin)."""
    df = labels if isinstance(labels, pd.DataFrame) else pd.DataFrame(labels)
    missing = [c for c in ("run_id", "stated") if c not in df.columns]
    if missing:
        raise ValueError(f"the labels need the column(s) {', '.join(missing)}")
    if columns is None:
        columns = [c for c in df.columns if c not in RESERVED and not str(c).startswith("_")]
    else:
        columns = [columns] if isinstance(columns, str) else list(columns)
        absent = [str(c) for c in columns if c not in df.columns]
        if absent:
            raise ValueError(f"no label column(s) {', '.join(absent)}")
    factual = [factual] if isinstance(factual, str) else list(factual or ())
    unknown = [str(c) for c in factual if c not in columns]
    if unknown:
        raise ValueError(f"factual label(s) {', '.join(unknown)} are not among the labels "
                         f"({', '.join(map(str, columns))})")
    run = df["run_id"].where(df["run_id"].isna(), df["run_id"].astype(str))
    stated = df["stated"].map(outcome_value)
    rows = []
    for col in columns:
        v = pd.DataFrame({"run_id": run, "stated": stated, "v": _floats(df[col])}).dropna()
        w = v.groupby(["run_id", "stated"])["v"].mean().unstack()
        both = w[[1.0, 0.0]].dropna() if (1.0 in w.columns and 0.0 in w.columns) else pd.DataFrame(columns=[1.0, 0.0])
        is_factual = col in factual
        r = outcome_swap_effect(both[1.0].to_numpy(float), both[0.0].to_numpy(float), n_boot=n_boot, seed=seed,
                                margin=margin if is_factual else None)
        rows.append(dict(label=col, factual=is_factual, n=int(r["n"]), S=r["est"], lo=r["lo"], hi=r["hi"], p=r["p"],
                         verdict=verdict(r), lo90=r.get("lo90", np.nan), hi90=r.get("hi90", np.nan),
                         equivalent=r["equivalent"] if is_factual else None))
    return pd.DataFrame(rows, columns=SWAP_TABLE_COLUMNS)


def format_swap_table(table, margin=0.05):
    """swap_audit_table's result as text, as `hindsight-audit swap-audit` prints it."""
    rows = table.to_dict("records")
    w = max([8] + [len(str(r["label"])) for r in rows])
    cis = {i: ci_text(r["S"], r["lo"], r["hi"]) for i, r in enumerate(rows)}
    cw = max([3] + [len(c) for c in cis.values()])
    lines = ["outcome-swap audit: shift = label when told 'succeeded' minus label when told 'failed',",
             "same run (any shift is leakage); 95% pair-bootstrap CI, sign-flip p"]
    for i, r in enumerate(rows):
        if r["n"] == 0:
            lines.append(f"  {r['label']}: no run has labels under both stated outcomes (stated = 1 and stated = 0)")
            continue
        lines.append(f"  {str(r['label']):{w}s}  shift {cis[i]:{cw}s}  {p_text(r['p']):12s} n = {r['n']} runs   "
                     f"{r['verdict']}")
        if r["factual"]:
            test = f"{'':{w + 4}s}equivalence test (+/-{margin:g}): "
            if r["lo90"] != r["lo90"]:
                lines.append(test + "n/a")
            else:
                lines.append(test + f"90% CI [{r['lo90']:+.3f}, {r['hi90']:+.3f}], " +
                             ("within the margin" if r["equivalent"] else "not shown"))
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------------ audit_judge
@dataclass(repr=False)
class JudgeAudit:
    """What audit_judge returns. print() it for the table as `hindsight-audit swap-audit` prints it.

    table   one row per label, the columns of swap_audit_table (S, its 95% CI, p, verdict; equivalence for factual
            labels). flagged lists the labels whose CI excludes 0.
    labels  one row per judge call: item_id, run_id, stated (1 or 0, the outcome the item stated) and the judge's
            answers as numbers (NaN when missing or unreadable). labels.to_csv("labels.csv", index=False) writes a
            file that `hindsight-audit swap-audit labels.csv` reads.
    asof    with asof=True, one row per run longer than k steps: run_id and the judge's answers on the run's as-of view
            (steps 1..k, no outcome, no verdict), labels that cannot depend on the ending; otherwise None.
    """
    table: pd.DataFrame
    labels: pd.DataFrame
    asof: Optional[pd.DataFrame] = None
    margin: float = 0.05

    @property
    def flagged(self):
        """The labels whose swap shift has a 95% CI that excludes 0."""
        return [str(c) for c in self.table.loc[self.table["verdict"] == "FLAGGED", "label"]]

    def __str__(self):
        runs = self.labels["run_id"].nunique() if len(self.labels) else 0
        out = [f"{runs} runs, each judged twice (told once it succeeded, once it failed), one item per call",
               format_swap_table(self.table, self.margin)]
        if self.asof is not None:
            out.append(f"as-of labels (steps 1..k only, no outcome, no verdict) of {len(self.asof)} runs are in .asof")
        return "\n".join(out)

    __repr__ = __str__


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, float) and v != v)


def _readable(v):
    x = outcome_value(v)
    return x == x


def _judge_all(judge, texts, ids, workers, errors):
    """judge(text) once per text. Returns (answers, failures): an answer is a dict, or None where the call failed and
    errors == "skip"; failures lists (index, exception)."""
    def one(text):
        answer = judge(text)
        if not isinstance(answer, Mapping):
            raise TypeError(f"judge must return a dict of label values, got {type(answer).__name__}")
        return answer

    answers, failures = [None] * len(texts), []

    def failed(i, e):
        if errors == "raise":
            if hasattr(e, "add_note"):
                e.add_note(f"audit_judge: the judge failed on item {ids[i]} (call {i + 1} of {len(texts)}); "
                           f"errors='skip' records no labels for failed items and goes on")
            raise e
        failures.append((i, e))

    if workers <= 1:
        for i, text in enumerate(texts):
            try:
                answers[i] = one(text)
            except Exception as e:
                failed(i, e)
        return answers, failures
    pool = ThreadPoolExecutor(max_workers=int(workers))
    try:
        futures = [pool.submit(one, text) for text in texts]
        for i, f in enumerate(futures):
            try:
                answers[i] = f.result()
            except Exception as e:
                failed(i, e)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return answers, failures


def audit_judge(runs, judge, k=None, *, labels=None, factual=(), margin=0.05, asof=False, render=None,
                success_text=None, failure_text=None, max_field=None, keep_meta=SWAP_META, workers=1,
                errors="raise", n_boot=10000, seed=0):
    """The outcome-swap audit of a judge function, in one call.

    Builds the items `hindsight-audit swap-items` writes (each run twice with its trajectory unchanged, the verdict
    stated as a success in one and as a failure in the other, shuffled), renders each as text, calls judge(text) once
    per item, and returns the table `hindsight-audit swap-audit` computes from the answers. A judge that labels the
    process from the steps gives both items of a run the same answers; a systematic shift is outcome leakage.

    runs          Trajectory objects, or the path of a runs JSONL file. Run ids must be unique; outcomes are not used.
    judge         callable(text) -> dict of label values (numbers, booleans or yes/no words) for one item. Called once
                  per item: give every call a fresh context, as items that share one see each other's verdicts.
    k             the judge's questions are about steps 1..k (Phase 1); the default rendering says so. Needed for asof.
    labels        the keys of the judge's answers to audit (default: every key with a number or yes/no value).
    factual       labels that state facts about the steps (ran tests, edited a file): the table adds an equivalence
                  test, 90% CI of the shift inside +/- margin (in label units: 0.05 is 5 pp on a yes/no label).
    asof          also judge each run longer than k steps once on its as-of view (steps 1..k, no outcome, no verdict);
                  the answers, which cannot depend on the ending, are returned in .asof.
    render        callable(item, statement) -> text, to show items the way your judge normally sees a run; statement
                  is None for as-of views. Default: render_text(item, statement, max_field, k).
    success_text, failure_text   the verdict statements (default STATEMENTS, an "Evaluation result" block).
    max_field     default rendering: cut each step field to this many characters.
    keep_meta     meta keys copied into the items (default task_id, agent, final_text), for a custom render.
    workers       number of judge calls at once, in threads (for judges that wait on an API).
    errors        "raise" (default) stops at the first exception from judge; "skip" leaves that item without labels
                  and warns with the count.
    n_boot, seed  bootstrap draws; the seed of the item order and of the bootstrap.

    Returns a JudgeAudit: print it for the table, or use .table, .flagged, .labels and .asof."""
    if not callable(judge):
        raise TypeError("judge must be a function: judge(text) -> dict of label values")
    if isinstance(runs, (str, os.PathLike)):
        runs = read_runs(runs)
    runs = list(runs)
    if not runs:
        raise ValueError("no runs to audit")
    ids = pd.Series([str(r.id) for r in runs])
    if ids.duplicated().any():
        raise ValueError(f"{int(ids.duplicated().sum())} run ids appear more than once; answers are joined to runs "
                         f"by run id")
    if k is not None and (isinstance(k, bool) or int(k) != k or k < 1):
        raise ValueError("k must be a positive whole number")
    if asof and k is None:
        raise ValueError("asof=True needs k: each run is cut after step k")
    if errors not in ("raise", "skip"):
        raise ValueError("errors must be 'raise' or 'skip'")
    factual = [factual] if isinstance(factual, str) else list(factual or ())
    if labels is not None:
        labels = list(dict.fromkeys([labels] if isinstance(labels, str) else labels))
        clash = [c for c in labels if c in RESERVED]
        if clash:
            raise ValueError(f"label name(s) {', '.join(clash)} are reserved for the item key")
        unknown = [c for c in factual if c not in labels]
        if unknown:
            raise ValueError(f"factual label(s) {', '.join(map(str, unknown))} are not in labels")
    said = {1: success_text or STATEMENTS[1], 0: failure_text or STATEMENTS[0]}
    if render is None:
        def render(item, statement):
            return render_text(item, statement, max_field=max_field, k=k)

    items, key = swap_items(runs, keep_meta=keep_meta, seed=seed)
    jobs = [dict(item_id=kk["item_id"], run_id=kk["run_id"], stated=kk["stated"], text=render(it, said[kk["stated"]]))
            for it, kk in zip(items, key)]
    n_swap = len(jobs)
    if asof:
        views = asof_views(runs, int(k))
        width = max(4, len(str(len(views))))
        jobs += [dict(item_id=f"asof{i:0{width}d}", run_id=str(v.id), stated=None, text=render(v, None))
                 for i, v in enumerate(views, 1)]
        order = np.random.default_rng(seed).permutation(len(jobs))   # as-of views mixed in among the swap items
    else:
        order = np.arange(len(jobs))                                 # the swap items' own shuffled order
    got, failures = _judge_all(judge, [jobs[j]["text"] for j in order], [jobs[j]["item_id"] for j in order],
                               workers, errors)
    answers = [None] * len(jobs)
    for j, answer in zip(order, got):
        answers[j] = answer
    if failures:
        warnings.warn(f"audit_judge: the judge failed on {len(failures)} of {len(jobs)} items, which have no labels "
                      f"(first error: {failures[0][1]!r})", stacklevel=2)

    given = [a for a in answers if a is not None]
    if labels is None:
        names = list(dict.fromkeys(name for a in given for name in a if name not in RESERVED))
        usable = [n for n in names if any(_readable(a[n]) for a in given if n in a)]
        skipped = [str(n) for n in names if n not in usable]
        if skipped:
            warnings.warn(f"audit_judge: answer key(s) {', '.join(skipped)} skipped: no value is a number or a yes/no "
                          f"word", stacklevel=2)
        names = usable
        dropped = [str(c) for c in factual if c not in names]
        if dropped:
            warnings.warn(f"audit_judge: factual label(s) {', '.join(dropped)} not among the judge's answers "
                          f"({', '.join(map(str, names))}); ignored", stacklevel=2)
            factual = [c for c in factual if c in names]
    else:
        names = labels
        never = [str(n) for n in names if not any(n in a for a in given)]
        if never:
            warnings.warn(f"audit_judge: label(s) {', '.join(never)} never appear in the judge's answers",
                          stacklevel=2)
    if not names:
        raise ValueError("the judge's answers hold no label values (numbers or yes/no words)")

    unreadable = Counter()
    values = []
    for answer in answers:
        row = {}
        for name in names:
            raw = answer.get(name) if answer is not None else None
            row[name] = outcome_value(raw)
            if row[name] != row[name] and not _blank(raw):
                unreadable[name] += 1
        values.append(row)
    if unreadable:
        warnings.warn("audit_judge: answers that are neither numbers nor yes/no words count as missing: " +
                      ", ".join(f"{n} {c}" for n, c in unreadable.items()), stacklevel=2)

    swap = pd.DataFrame([dict(item_id=j["item_id"], run_id=j["run_id"], stated=j["stated"], **v)
                         for j, v in zip(jobs[:n_swap], values[:n_swap])], columns=list(RESERVED) + names)
    asof_df = None
    if asof:
        asof_df = pd.DataFrame([dict(run_id=j["run_id"], **v) for j, v in zip(jobs[n_swap:], values[n_swap:])],
                               columns=["run_id"] + names)
    table = swap_audit_table(swap, columns=names, factual=factual, margin=margin, n_boot=n_boot, seed=seed)
    return JudgeAudit(table=table, labels=swap, asof=asof_df, margin=margin)
