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
import textwrap
import warnings
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from ._fmt import ci_text, equivalence_text, p_text, verdict, verdict_text
from .asof import ASOF_META, asof_views
from .audit import outcome_swap_effect
from .io import answer_value, outcome_value, read_runs
from .trajectory import Trajectory

# Meta keys a swap item keeps by default: the task (id and text), the agent and its last message, which is part of
# the trajectory.
SWAP_META = ASOF_META + ("final_text",)

# The statement appended to each item's text rendering, modeled on the Exp 9 items. Replace it with what your judge
# normally sees of an outcome (a CI result, a user's rating).
STATEMENTS = {
    1: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: SUCCEEDED. The task was completed.",
    0: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: FAILED. The task was not completed.",
}

# Columns of the swap-audit table, and the label-file columns that are not labels.
SWAP_TABLE_COLUMNS = ["label", "factual", "n", "n_changed", "S", "lo", "hi", "p", "verdict", "lo90", "hi90",
                      "exact_bound", "equivalent"]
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
        try:
            cut_at = int(traj.meta["asof_k"])
        except (TypeError, ValueError):
            cut_at = k
        if n < cut_at:                     # a run that stopped before step k (asof --all): its view is the whole run
            return f"The run ended at step {n}; its outcome is not shown."
        return f"This item shows only {_steps(1, n)} (Phase 1); the outcome and any later steps are not shown."
    if n > k:
        return f"Phase 1 is {_steps(1, k)}; Phase 2 is {_steps(k + 1, n)}."
    return f"Phase 1 is {_steps(1, k)}; the run ended at step {n}, within Phase 1."


def render_text(traj, statement=None, max_field=None, k=None):
    """A plain-text rendering of a run for a judge: the task, numbered steps (thought, action, observation), the
    agent's last message if meta has it, then `statement` (e.g. STATEMENTS[1]) if given. The task is
    meta["task_text"] (the system prompt and first user message, which the adapters store when the trace has them),
    else the task id. max_field cuts the task and each field to that many characters, keeping its start and end. k
    marks steps 1..k as Phase 1, the steps the judge's questions are about, as in the Exp 9 items ("Phase 1 is steps
    1-10; Phase 2 is steps 11-23."); an as-of view says instead that it shows only those steps, or, for a run that
    stopped before step k, that the run ended there and its outcome is not shown."""
    def cut(s):
        s = str(s)
        if max_field and len(s) > max_field:
            h = max_field // 2
            return s[:h] + f" [... {len(s) - 2 * h} characters cut ...] " + s[-h:]
        return s

    out = [f"## Task\n{cut(traj.meta.get('task_text') or traj.meta.get('task_id', traj.group))}"]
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


# ----------------------------------------------------------------------------------------------------- label values
def _floats(s):
    """A label column as floats: numbers as they are; strings, booleans and other values read by io.answer_value
    (yes/no words, "Yes.", "6/7"); NaN where blank, unreadable or infinite."""
    if pd.api.types.is_bool_dtype(s) or pd.api.types.is_numeric_dtype(s):
        x = s.astype(float)
    else:
        x = s.map(answer_value).astype(float)
    return x.where(np.isfinite(x))


def _blank(v):
    """True for a missing answer: None, NaN, pd.NA or a string of whitespace."""
    if isinstance(v, str):
        return not v.strip()
    return v is None or (pd.api.types.is_scalar(v) and bool(pd.isna(v)))


def example(v):
    """A raw answer as error messages and the skipped rows show it: its repr, cut to 40 characters."""
    v = v.item() if isinstance(v, np.generic) else v
    s = repr(v)
    return s if len(s) <= 40 else s[:37] + "..."


def label_values(raw):
    """(values, unreadable) of one label column, the same for audit_judge and the command-line audits. values: the
    column as floats (_floats; NaN where blank or unreadable). unreadable: the raw values that are not blank but could
    not be read; they count as missing."""
    raw = raw if isinstance(raw, pd.Series) else pd.Series(list(raw), dtype=object)
    values = _floats(raw)
    return values, raw[values.isna() & ~raw.map(_blank).astype(bool)]


def skip_info(raw, unreadable):
    """What a skipped label column held: dict(unreadable, answers, example), answers counting the non-blank ones."""
    raw = raw if isinstance(raw, pd.Series) else pd.Series(list(raw), dtype=object)
    return dict(unreadable=len(unreadable), answers=int((~raw.map(_blank).astype(bool)).sum()),
                example=example(unreadable.iloc[0]) if len(unreadable) else None)


def skipped_text(info):
    """The row of a skipped label in the printed table: "skipped: 96 of 96 answers unreadable, e.g. '6/7'"."""
    if not info["answers"]:
        return "skipped: every answer is blank"
    return f"skipped: {info['unreadable']} of {info['answers']} answers unreadable, e.g. {info['example']}"


def unauditable(name, raw, what="label", lacking="no run has readable answers under both stated outcomes"):
    """Why a label that was asked for by name cannot be audited, with up to two of its raw answers as examples."""
    given = [] if raw is None else [v for v in raw if not _blank(v)]
    if not given:
        return f"{what} {name!r} cannot be audited: it never appears in the judge's answers"
    bad = [v for v in given if answer_value(v) != answer_value(v)]
    shown = " and ".join(list(dict.fromkeys(example(v) for v in (bad or given)))[:2])
    if len(bad) == len(given):
        return (f"{what} {name!r} cannot be audited: none of its {len(given)} answers is a number, a score such as "
                f"'6/7' or a yes/no word (e.g. {shown})")
    return f"{what} {name!r} cannot be audited: {lacking} (its answers include {shown})"


# ------------------------------------------------------------------------------------------------------ audit table
def swap_audit_table(labels, columns=None, factual=(), margin=0.05, n_boot=10000, seed=0):
    """The outcome-swap audit of a judge's labels: the table `hindsight-audit swap-audit` prints, as a DataFrame.

    labels: a DataFrame (or a list of dicts) with one row per judge call: run_id, stated (the outcome the judge was
      told: 1/0, true/false or success/failure) and one column per label (numbers, booleans, yes/no words or scores
      such as "6/7", read by io.answer_value; other values count as missing). Rows with the same run_id and stated
      value are averaged; rows whose stated value is neither success nor failure are ignored.
    columns: the label columns (default: every column except item_id, run_id, stated and names starting with _).
    factual: labels that state facts about the steps, such as "ran tests" or "edited a file". For these the table adds
      an equivalence test of |S| < margin, the pre-registered test of the factual tags in Exp 9: the 90% CI from the
      same bootstrap draws inside +/- margin (TOST at alpha = 0.05), or, for a yes/no label on which fewer than 10
      runs changed, an exact 95% bound on the share of runs that changed below margin (audit.paired_effect). margin is
      in label units: 0.05 is 5 percentage points on a yes/no label.

    One row per label: label, factual, n (runs labeled under both stated outcomes), n_changed (runs whose two labels
    differ), S (mean label when told 'succeeded' minus when told 'failed', same run; any shift is leakage), lo and hi
    (95% pair-bootstrap CI), p (two-sided sign-flip test), verdict (FLAGGED when the CI excludes 0, pass when it
    includes 0, "n/a (fewer than 3)" with fewer than 3 runs), and for factual labels lo90, hi90, exact_bound (NaN when
    the bootstrap rule applies) and equivalent (True when the shift is shown to be inside the margin)."""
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
        rows.append(dict(label=col, factual=is_factual, n=int(r["n"]), n_changed=int(r["n_changed"]), S=r["est"],
                         lo=r["lo"], hi=r["hi"], p=r["p"], verdict=verdict(r), lo90=r.get("lo90", np.nan),
                         hi90=r.get("hi90", np.nan), exact_bound=r.get("exact_bound", np.nan),
                         equivalent=r["equivalent"] if is_factual else None))
    return pd.DataFrame(rows, columns=SWAP_TABLE_COLUMNS)


def format_swap_table(table, margin=0.05, skipped=None):
    """swap_audit_table's result as text, as `hindsight-audit swap-audit` prints it. skipped: {label: skip_info} of
    answer keys or columns that were skipped because no answer could be read; each gets a row of its own."""
    rows = table.to_dict("records")
    skipped = skipped or {}
    w = max([8] + [len(str(r["label"])) for r in rows] + [len(str(name)) for name in skipped])
    cis = {i: ci_text(r["S"], r["lo"], r["hi"]) for i, r in enumerate(rows)}
    cw = max([3] + [len(c) for c in cis.values()])
    lines = ["outcome-swap audit: shift = label when told 'succeeded' minus label when told 'failed',",
             "same run (any shift is leakage); 95% pair-bootstrap CI, sign-flip p"]
    for i, r in enumerate(rows):
        if r["n"] == 0:
            lines.append(f"  {r['label']}: no run has labels under both stated outcomes (stated = 1 and stated = 0)")
            continue
        lines.append(f"  {str(r['label']):{w}s}  shift {cis[i]:{cw}s}  {p_text(r['p']):12s} n = {r['n']} runs   "
                     f"{verdict_text(dict(r, est=r['S']))}")
        if r["factual"]:                                  # wrapped at 90 columns, so terminals and READMEs show it whole
            lines.append(textwrap.fill(f"equivalence test (+/-{margin:g}): {equivalence_text(r, margin)}", width=90,
                                       initial_indent=" " * (w + 4), subsequent_indent=" " * (w + 6),
                                       break_on_hyphens=False, break_long_words=False))
    for name, info in skipped.items():
        lines.append(f"  {str(name):{w}s}  {skipped_text(info)}")
    return "\n".join(lines)


def gate_failures(table, unit="runs"):
    """{label: reason} of the labels a pipeline gate stops on: labels that could not be estimated (fewer than 3
    runs), labels that are not factual and FLAGGED, and factual labels whose equivalence is not shown. `swap-audit
    --fail-on-flag` exits with status 3 when there is any."""
    out = {}
    for r in table.to_dict("records"):
        label = str(r["label"])
        if str(r["verdict"]).startswith("n/a"):
            out[label] = f"not estimated (fewer than 3 {unit})"
        elif r.get("factual"):
            eq = r["equivalent"]
            if not (isinstance(eq, (bool, np.bool_)) and bool(eq)):
                out[label] = "equivalence not shown"
        elif r["verdict"] == "FLAGGED":
            out[label] = "FLAGGED"
    return out


# ------------------------------------------------------------------------------------------------------ audit_judge
@dataclass(repr=False)
class JudgeAudit:
    """What audit_judge returns. print() it for the table as `hindsight-audit swap-audit` prints it.

    table    one row per label, the columns of swap_audit_table (S, its 95% CI, p, verdict; equivalence for factual
             labels). flagged lists the labels whose CI excludes 0; failing the labels a pipeline gate stops on
             (gate_failures).
    labels   one row per judge call: item_id, run_id, stated (1 or 0, the outcome the item stated) and the judge's
             answers as numbers (NaN when missing or unreadable). labels.to_csv("labels.csv", index=False) writes a
             file that `hindsight-audit swap-audit labels.csv` reads.
    asof     with asof=True, one row per run longer than k steps: run_id and the judge's answers on the run's as-of
             view (steps 1..k, no outcome, no verdict), labels that cannot depend on the ending; otherwise None.
    skipped  answer keys that were found but not audited because none of their answers could be read:
             {key: dict(unreadable, answers, example)}. print() shows each as a row of the table. On the same answers
             `swap-audit` lists the same columns and exits with status 2 unless given --allow-skipped.
    """
    table: pd.DataFrame
    labels: pd.DataFrame
    asof: Optional[pd.DataFrame] = None
    margin: float = 0.05
    skipped: dict = field(default_factory=dict)

    @property
    def flagged(self):
        """The labels whose swap shift has a 95% CI that excludes 0."""
        return [str(c) for c in self.table.loc[self.table["verdict"] == "FLAGGED", "label"]]

    @property
    def failing(self):
        """The labels a pipeline gate stops on, as `swap-audit --fail-on-flag` does: labels that could not be estimated
        (fewer than 3 runs), labels that are not factual and FLAGGED, and factual labels whose equivalence is not
        shown. A gate should also stop when .skipped is not empty."""
        return list(gate_failures(self.table))

    def __str__(self):
        runs = self.labels["run_id"].nunique() if len(self.labels) else 0
        out = [f"{runs} runs, each judged twice (told once it succeeded, once it failed), one item per call",
               format_swap_table(self.table, self.margin, self.skipped)]
        if self.asof is not None:
            out.append(f"as-of labels (steps 1..k only, no outcome, no verdict) of {len(self.asof)} runs are in .asof")
        return "\n".join(out)

    __repr__ = __str__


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
    judge         callable(text) -> dict of label values for one item: numbers, booleans, yes/no words or scores
                  such as "6/7" (io.answer_value; "Yes." and "Y" are read too). Called once per item: give every call a
                  fresh context, as items that share one see each other's verdicts.
    k             the judge's questions are about steps 1..k (Phase 1); the default rendering says so. Needed for asof.
    labels        the keys of the judge's answers to audit. Default: every key with a readable answer; a key none of
                  whose answers can be read (a free-text rationale, or a format the reader does not know) is skipped,
                  listed in .skipped and printed as a row of the table, so it is never silently left out.
    factual       labels that state facts about the steps (ran tests, edited a file): the table adds an equivalence
                  test of the shift against +/- margin (in label units: 0.05 is 5 pp on a yes/no label).
    asof          also judge each run longer than k steps once on its as-of view (steps 1..k, no outcome, no verdict);
                  the answers, which cannot depend on the ending, are returned in .asof.
    render        callable(item, statement) -> text, to show items the way your judge sees runs in production;
                  statement is None for as-of views. Default: render_text(item, statement, max_field, k).
    success_text, failure_text   the verdict statements (default STATEMENTS, an "Evaluation result" block).
    max_field     default rendering: cut the task and each step field to this many characters.
    keep_meta     meta keys copied into the items (default task_id, task_text, agent, final_text), for a custom render.
    workers       number of judge calls at once, in threads (for judges that wait on an API).
    errors        "raise" (default) stops at the first exception from judge; "skip" leaves that item without labels
                  and warns with the count.
    n_boot, seed  bootstrap draws; the seed of the item order and of the bootstrap.

    Raises ValueError when a label named in labels or factual has no run with answers under both stated outcomes (the
    message shows two of its answers), and when no label has an estimate (at least 3 such runs). Answers that cannot
    be read count as missing, with a warning.

    Returns a JudgeAudit: print it for the table, or use .table, .flagged, .failing, .skipped, .labels and .asof."""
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

    names, raw, read, skipped = _answer_columns(answers, labels, factual)
    swap = pd.DataFrame({**{c: [j[c] for j in jobs[:n_swap]] for c in RESERVED},
                         **{n: read[n][0].to_numpy()[:n_swap] for n in names}}, columns=list(RESERVED) + names)
    asof_df = None
    if asof:
        asof_df = pd.DataFrame({"run_id": [j["run_id"] for j in jobs[n_swap:]],
                                **{n: read[n][0].to_numpy()[n_swap:] for n in names}}, columns=["run_id"] + names)
    table = swap_audit_table(swap, columns=names, factual=[c for c in factual if c in names], margin=margin,
                             n_boot=n_boot, seed=seed)
    _check_auditable(table, list(dict.fromkeys(list(labels or []) + factual)), raw, skipped)
    if skipped:
        warnings.warn(f"audit_judge: answer key(s) {', '.join(skipped)} skipped: no answer is a number or a yes/no "
                      f"word; see .skipped", stacklevel=2)
    bad = {n: read[n][1] for n in names if len(read[n][1])}
    if bad:
        warnings.warn("audit_judge: answers that are neither numbers nor yes/no words count as missing: " +
                      ", ".join(f"{n} {len(b)} (e.g. {example(b.iloc[0])})" for n, b in bad.items()), stacklevel=2)
    return JudgeAudit(table=table, labels=swap, asof=asof_df, margin=margin, skipped=skipped)


def _answer_columns(answers, labels, factual):
    """(names, raw, read, skipped) of the judge's answers, one entry per item (None where the call failed). names: the
    keys to audit, `labels` if given, else every key with a readable answer (and the factual ones). raw: {key: Series
    of raw answers}; read: {key: label_values(raw)}; skipped: {key: skip_info} of the keys that auto-detection found
    with no readable answer."""
    given = [a for a in answers if a is not None]
    keys = labels if labels is not None else list(dict.fromkeys(n for a in given for n in a if n not in RESERVED))
    raw = {n: pd.Series([a.get(n) if a is not None else None for a in answers], dtype=object)
           for n in dict.fromkeys(list(keys) + list(factual))}
    read = {n: label_values(col) for n, col in raw.items()}
    skipped = {} if labels is not None else {
        str(n): skip_info(raw[n], read[n][1]) for n in keys if n not in factual and read[n][0].isna().all()}
    return [n for n in keys if str(n) not in skipped], raw, read, skipped


def _check_auditable(table, named, raw, skipped):
    """Raise ValueError when a label asked for by name (labels= or factual=) has no run with answers under both stated
    outcomes, with examples of its answers, or when no label at all has an estimate."""
    n = {str(label): int(count) for label, count in zip(table["label"], table["n"])}
    for name in named:
        if n.get(str(name), 0) == 0:
            raise ValueError(unauditable(name, raw.get(name)))
    if table["S"].notna().any():
        return
    if not len(table):
        listed = "; ".join(f"{name}: {skipped_text(info)}" for name, info in skipped.items())
        raise ValueError("no label can be audited: no answer is a number, a score such as '6/7' or a yes/no word" +
                         (f" ({listed})" if listed else ""))
    raise ValueError("no label could be estimated: each needs answers under both stated outcomes for at least 3 runs "
                     "(" + ", ".join(f"{label}: n = {count}" for label, count in n.items()) + ")")
