"""Command-line interface: `hindsight-audit <command> ...` or `python -m hindsight_audit <command> ...`.

Commands, in workflow order: demo, examples, convert, asof, swap-items, swap-audit, twins, twin-audit, landmark,
branches. `<command> -h` explains each.
Steps are numbered from 1 everywhere; run ids are read as strings.
"""
import argparse
import os
import re
import shlex
import sys
import time
from dataclasses import replace

import numpy as np
import pandas as pd

from . import __version__
from ._fmt import ci_text as _ci, p_text as _p, verdict as _verdict, verdict_text as _verdict_text
from .adapters import READERS
from .asof import ASOF_META, asof_view, asof_views
from .audit import outcome_swap_effect, twin_aa_check, twin_gap
from .io import outcome_value, read_runs, task_id, write_runs
from .landmark import coinflip_placebo, default_landmarks, ever_effect, landmark_effect, onsets_from_events
from .natural_experiments import class_branch_nodes, contrast_effect, heldout_calibration, node_effects
from .swap import (STATEMENTS, SWAP_META, example, format_swap_table, gate_failures, label_values, render_text,
                   skip_info, skipped_text, swap_audit_table, swap_items, unauditable)
from .twins import branch_nodes, find_same_outcome_twins, find_twins, splice_text

PAIR_COLUMNS = ["pair_id", "kind", "group", "run_a", "run_b", "outcome_a", "outcome_b", "k"]


class CLIError(Exception):
    pass


# --------------------------------------------------------------------------------------------------------- formatting
def _pp(r):
    return _ci(r["effect"], r["lo"], r["hi"], 100, " pp", 1)


def _z(r):
    z = r.get("z", float("nan"))
    return f"z = {z:+.1f}" if z == z else "z = n/a"


def _describe(runs):
    n = len(runs)
    if not n:
        return "0 runs"
    known = [r.outcome for r in runs if r.outcome == r.outcome]
    lens = np.array([len(r.steps) for r in runs])
    tasks = {str(task_id(r)) for r in runs}
    groups = {str(r.group) for r in runs}
    rate = f" (success rate {np.mean(known):.3f})" if known else ""
    return (f"{n} runs, {len(tasks)} tasks, {len(groups)} groups; outcome known for {len(known)}{rate}; "
            f"steps per run: median {np.median(lens):g}, range {lens.min()}-{lens.max()}")


def _read_csv(path, str_cols=()):
    try:
        df = pd.read_csv(path, dtype={c: str for c in str_cols})
    except FileNotFoundError:
        raise CLIError(f"no such file: {path}") from None
    return df


def _need(df, cols, what):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise CLIError(f"{what} needs the column(s) {', '.join(missing)}; found {', '.join(map(str, df.columns))}")


def _label_columns(df, reserved, named, auto=True):
    """({column: float values}, {column: skip_info}) of the label columns, read as audit_judge reads the judge's
    answers (swap.label_values: numbers, yes/no words, scores such as "6/7"). The columns in `named` (--label,
    --factual) must have a readable value, or this is an error that shows two of them. With auto, every other column
    except the reserved ones is a label column too, unless none of its values can be read: such a column is skipped
    and returned in the second dict (the audits print it and exit with status 2 unless --allow-skipped). Values that
    cannot be read count as missing, with a note."""
    _need(df, named, "the labels file")
    cols = [c for c in df.columns if c in named or (c not in reserved and not str(c).startswith("_"))] if auto else \
        list(named)
    out, skipped, notes = {}, {}, []
    for c in cols:
        values, bad = label_values(df[c])
        if values.isna().all():
            if c in named:
                raise CLIError(unauditable(c, df[c], what="label column"))
            skipped[str(c)] = skip_info(df[c], bad)
            continue
        out[c] = values
        if len(bad):
            notes.append(f"{c} {len(bad)} (e.g. {example(bad.iloc[0])})")
    if notes:
        print("note: values that are neither numbers nor yes/no words count as missing: " + ", ".join(notes))
    if not out:
        listed = "; ".join(f"{c}: {skipped_text(info)}" for c, info in skipped.items())
        raise CLIError("no label column can be audited: no value is a number, a score such as '6/7' or a yes/no word" +
                       (f" ({listed})" if listed else ""))
    return out, skipped


def _check_skipped(skipped, allow, command):
    if skipped and not allow:
        raise CLIError(f"column(s) {', '.join(skipped)} skipped: no value is a number, a score such as '6/7' or a "
                       f"yes/no word. Name the label columns with --label, or pass --allow-skipped to audit the "
                       f"others ({command} exits with status 2 when a column is skipped)")


def _gate(failures, what):
    """Exit status 3 and a line per failure when --fail-on-flag found any; else 0."""
    if not failures:
        print(f"gate: no {what} flagged")
        return 0
    print("gate: " + "; ".join(f"{label} {why}" for label, why in failures.items()) + " (exit status 3)")
    return 3


def _runs_table(path):
    """run_id, task_id, outcome, n_steps from a generic JSONL file or a CSV with those columns."""
    if str(path).endswith(".csv"):
        df = _read_csv(path, ("run_id", "task_id"))
        _need(df, ["run_id", "outcome", "n_steps"], "a runs CSV")
        if "task_id" not in df.columns:
            df["task_id"] = df["run_id"]
        df["outcome"] = df["outcome"].map(outcome_value)
        return df[["run_id", "task_id", "outcome", "n_steps"]].reset_index(drop=True)
    runs = read_runs(path)
    return pd.DataFrame(dict(run_id=[str(r.id) for r in runs], task_id=[str(task_id(r)) for r in runs],
                             outcome=[r.outcome for r in runs], n_steps=[len(r.steps) for r in runs]))


# ------------------------------------------------------------------------------------------------------------- demo
def cmd_demo(a):
    from .synthetic import BRANCH_ACTIONS, judge_labels, simulate_runs
    t0 = time.time()
    leak_twin, leak_swap, p_flip, n_draws = 0.6, 0.5, 0.02, a.draws
    runs = simulate_runs(n_tasks=a.tasks, seed=a.seed)
    y = np.array([r.outcome for r in runs])
    L = np.array([len(r.steps) for r in runs])
    task = [task_id(r) for r in runs]
    print("hindsight-audit demo: synthetic runs in which every effect is planted (no files needed)")
    print(f"{len(runs)} runs of {a.tasks} tasks; success rate {y.mean():.2f}; median length {np.median(L):g} steps "
          f"(successes {np.median(L[y == 1]):g}, failures {np.median(L[y == 0]):g})")

    print(f"\n1. Judge leakage audits. A judge scores steps 1..k; the leaky judge adds +{leak_twin} (twins) or "
          f"+{leak_swap} (swap)\n   when it knows or is told that the run succeeded. Flagged when the 95% CI excludes 0.")
    pairs = find_twins(runs, min_shared=3)
    S, F, ks = [runs[q.success] for q in pairs], [runs[q.failure] for q in pairs], [q.k for q in pairs]
    print(f"   opposite-outcome twin pairs (identical steps 1..k, k >= 3, then different endings): {len(pairs)}")
    sample = runs[::max(1, len(runs) // a.tasks)]
    print(f"   swap audit: {len(sample)} runs, each judged once told 'succeeded' and once told 'failed'")
    rows = []
    for name, leak in (("honest", 0.0), ("leaky", leak_twin)):
        r = twin_gap(judge_labels(S, ks, leak, seed=a.seed + 1), judge_labels(F, ks, leak, seed=a.seed + 2))
        rows.append((f"twin audit, {name} judge", "S - F", r, "pairs differ"))
    for name, leak in (("honest", 0.0), ("leaky", leak_swap)):
        r = outcome_swap_effect(judge_labels(sample, 5, leak, seed=a.seed + 3, stated=1),
                                judge_labels(sample, 5, leak, seed=a.seed + 4, stated=0))
        rows.append((f"swap audit, {name} judge", "shift", r, "runs changed"))
    for label, what, r, changed in rows:
        print(f"   {label:25s} {what:5s} {_ci(r['est'], r['lo'], r['hi']):26s} {_p(r['p']):11s} "
              f"n = {r['n']:<4d} {_verdict_text(r, changed)}")

    summ, _ = coinflip_placebo(L, y, task, p=p_flip, n_draws=n_draws, seed=a.seed)
    lms = summ.attrs["landmarks"]
    print(f"\n2. Immortal-time bias. A coin-flip label fires on {100 * p_flip:g}% of steps, independently of "
          f"everything (true effect 0).\n   {n_draws} draws; an analysis flags the label when |z| > 3.")
    names = {"ever_vs_never": "ever vs never (naive)", "ever_vs_never_within_task": "ever vs never, task fixed effects",
             "landmark": f"landmarks at steps {', '.join(map(str, lms))}"}
    for rr in summ.itertuples():
        print(f"   {names[rr.analysis]:36s} flagged in {rr.flagged:3d} of {rr.draws} draws, "
              f"mean effect {100 * rr.mean_effect:+.1f} pp")

    print(f"\n3. Branch-point natural experiment. At step 2 each run picks {BRANCH_ACTIONS[0]} or {BRANCH_ACTIONS[1]} "
          f"at random;\n   {BRANCH_ACTIONS[0]} is planted to lower success by 15 pp.")
    nodes = branch_nodes(runs)
    eff, R = node_effects(runs, nodes, classify=lambda k: k[0])
    e = eff.set_index("action_class")
    b = e.loc[BRANCH_ACTIONS[0]]
    n_nodes = R[R.cls == BRANCH_ACTIONS[0]].node.nunique()
    print(f"   node fixed-effects estimate: {100 * b.effect:+.1f} pp [{100 * (b.effect - 1.96 * b.se):+.1f}, "
          f"{100 * (b.effect + 1.96 * b.se):+.1f}] (95% CI; {int(b.n_rows)} runs took it at {n_nodes} branch nodes)")
    others = [c for c in e.index if c not in BRANCH_ACTIONS]
    print("   later actions (no planted effect): " +
          ", ".join(f"{c} {100 * e.loc[c, 'effect']:+.1f} pp (z {e.loc[c, 'z']:+.1f})" for c in others))
    cal = heldout_calibration(R)
    print(f"   held-out calibration slope of the joint estimates: {cal['slope']:.2f} (SE {cal['se']:.2f}; 1 = calibrated)")
    print(f"\ndone in {time.time() - t0:.1f} s")
    print(DEMO_NEXT)
    return 0


DEMO_NEXT = """
Next, on your own traces (`hindsight-audit examples sample` copies a tiny sample to try them on):
  hindsight-audit convert --from otel traces.json -o runs.jsonl \\
      --outcome-key app.success --task-key app.task_id
  hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv
  # your judge labels each item in its own call; save item_id + labels as labels.csv
  hindsight-audit swap-audit labels.csv --key swap_key.csv
  or in Python: hindsight_audit.audit_judge(runs, judge, k=10) does these three steps
  more checks (twins, landmark, branches): hindsight-audit -h"""


# --------------------------------------------------------------------------------------------------------- examples
def cmd_examples(a):
    from .examples import FILES, copy_to
    try:
        copy_to(a.dir)
    except FileExistsError as e:
        raise CLIError(f"{e.filename} already exists; nothing was copied (give another folder)") from None
    d = shlex.quote(a.dir)
    print(f"copied a tiny synthetic sample to {a.dir}{os.sep}:")
    for name, what in FILES.items():
        print(f"  {name:19s} {what}")
    print(f"""try:
  cd {d}
  hindsight-audit swap-items runs.jsonl -o swap_items.jsonl --key swap_key.csv --text-dir swap_text -k 5
  hindsight-audit swap-audit swap_labels.csv --key swap_key.csv --factual ran_tests
  python audit_my_judge.py
  hindsight-audit twins runs.jsonl --csv pairs.csv --items to_label.jsonl
  hindsight-audit landmark events.csv --runs runs.jsonl --placebo-draws 200""")
    return 0


# ---------------------------------------------------------------------------------------------------------- convert
def _apply_run_info(runs, path):
    df = _read_csv(path, ("run_id", "task_id", "group"))
    _need(df, ["run_id"], "--run-info")
    info = {str(r["run_id"]): r for r in df.to_dict("records")}
    matched = 0
    for r in runs:
        row = info.get(str(r.id))
        if row is None:
            continue
        matched += 1
        old = str(task_id(r))
        if "task_id" in row and isinstance(row["task_id"], str) and row["task_id"]:
            r.meta["task_id"] = row["task_id"]
            if str(r.group) == old:
                r.group = row["task_id"]
            elif str(r.group).startswith(old + "|"):      # group = task id | --group-key values: keep the values
                r.group = row["task_id"] + str(r.group)[len(old):]
        if "group" in row and isinstance(row["group"], str) and row["group"]:
            r.group = row["group"]
        if "outcome" in row and outcome_value(row["outcome"]) == outcome_value(row["outcome"]):
            r.outcome = outcome_value(row["outcome"])
    return matched


def cmd_convert(a):
    fmt = a.from_format
    note = sys.stderr if a.output == "-" else sys.stdout
    if fmt in ("rebench", "chat") and (a.outcome_key or a.task_key or a.group_key):
        print(f"note: --outcome-key/--task-key/--group-key are not used for --from {fmt}", file=note)
    if a.run_key and fmt != "otel":
        print(f"note: --run-key is not used for --from {fmt}", file=note)
    try:
        if fmt == "otel":
            runs = READERS[fmt](a.inputs, outcome_key=a.outcome_key, task_key=a.task_key,
                                group_keys=tuple(a.group_key or ()), run_key=a.run_key)
        elif fmt == "atif":
            runs = READERS[fmt](a.inputs, outcome_field=a.outcome_key, task_field=a.task_key)
        elif fmt == "rebench":
            runs = READERS[fmt](a.inputs, limit=a.limit)
        else:
            runs = READERS[fmt](a.inputs)
    except FileNotFoundError as e:
        raise CLIError(f"no such file: {e.filename}") from None
    except (ValueError, ImportError) as e:
        raise CLIError(str(e)) from None
    if a.limit:
        runs = runs[:a.limit]
    if a.run_info:
        m = _apply_run_info(runs, a.run_info)
        print(f"--run-info matched {m} of {len(runs)} runs", file=note)
    write_runs(runs, a.output)
    print(f"read {len(a.inputs)} file(s) as {fmt}: {_describe(runs)}", file=note)
    if runs and len({str(task_id(r)) for r in runs}) == len(runs) and len(runs) > 1:
        print("note: every run has its own task_id, so no twins or branch points can be found; set task ids with "
              "--task-key or --run-info", file=note)
    if runs and all(r.outcome != r.outcome for r in runs):
        print("note: no run has an outcome; add outcomes with --outcome-key or --run-info", file=note)
    if a.output != "-":
        print(f"wrote {a.output}", file=note)
    return 0


# ------------------------------------------------------------------------------------------------------------ twins
def _pairs_table(known, opp, same):
    rows = []
    for i, q in enumerate(opp, 1):
        sa, fa = known[q.success], known[q.failure]
        rows.append(dict(pair_id=f"opp-{i}", kind="opposite", group=str(q.group), run_a=str(sa.id), run_b=str(fa.id),
                         outcome_a=sa.outcome, outcome_b=fa.outcome, k=q.k))
    for i, q in enumerate(same, 1):
        ra, rb = known[q.a], known[q.b]
        rows.append(dict(pair_id=f"same-{i}", kind="same", group=str(q.group), run_a=str(ra.id), run_b=str(rb.id),
                         outcome_a=ra.outcome, outcome_b=rb.outcome, k=q.k))
    return pd.DataFrame(rows, columns=PAIR_COLUMNS)


def _depth_table(P, cap):
    k = P.k.where(P.k <= cap, cap + 1)
    t = pd.crosstab(k, P.kind).reindex(columns=["opposite", "same"], fill_value=0)
    t.index = [str(v) if v <= cap else f"{cap + 1}+" for v in t.index]
    t.index.name = "k"
    return t


def _pair_items(P, by_id, splice=True, view=False, keep_meta=None, seed=0):
    """Both members of every pair, in a shuffled order. Steps 1..k carry the donor's narration and timestamps (the
    donor alternates between run_a and run_b by row). Pair bookkeeping (pair id, kind, which run is run_a) is not
    written into the items: in an opposite pair run_a is the success twin, so it would tell the judge the outcome.
    The pairs CSV holds it; join labels to it by run_id. view=True cuts each item at its pair's k (as-of view)."""
    out = []
    missing = 0
    for i, row in enumerate(P.itertuples(index=False)):
        ra, rb = by_id.get(str(row.run_a)), by_id.get(str(row.run_b))
        if ra is None or rb is None:
            missing += 1
            continue
        k = int(row.k)
        donor = ra if i % 2 == 0 else rb
        for r in (ra, rb):
            item = splice_text(r, donor, k) if splice else replace(r, meta=dict(r.meta))
            if view:
                item = asof_view(item, k, keep_meta) if keep_meta is not None else asof_view(item, k)
            out.append(item)
    order = np.random.default_rng(seed).permutation(len(out))
    return [out[j] for j in order], missing


def cmd_twins(a):
    runs = read_runs(a.runs)
    known = [r for r in runs if r.outcome == r.outcome]
    opp = find_twins(known, min_shared=a.min_shared)
    used = {q.success for q in opp} | {q.failure for q in opp}
    same = [] if a.no_same else find_same_outcome_twins(known, min_shared=a.min_shared, exclude=used)
    P = _pairs_table(known, opp, same)
    sizes = pd.Series([str(r.group) for r in known]).value_counts()
    print(f"{len(runs)} runs ({len(runs) - len(known)} without an outcome, skipped); "
          f"{int((sizes >= 2).sum())} groups with 2 or more runs")
    print(f"opposite-outcome twin pairs (k >= {a.min_shared}): {len(opp)} in {P[P.kind == 'opposite'].group.nunique()} groups")
    if not a.no_same:
        ns = int((P[P.kind == "same"].outcome_a > 0).sum())
        print(f"same-outcome twin pairs (A/A placebo, runs not used above): {len(same)} "
              f"({ns} success/success, {len(same) - ns} failure/failure)")
    if len(P):
        print("\npairs by shared prefix length k:")
        print(_depth_table(P, a.min_shared + 9).to_string())
    else:
        print("no twins: they need several runs per group (task_id or group) whose first steps are identical")
    if a.csv:
        P.to_csv(a.csv, index=False)
        print(f"\nwrote {len(P)} pairs to {a.csv} (opposite pairs: run_a succeeded, run_b failed)")
    if a.items:
        items, _ = _pair_items(P, {str(r.id): r for r in known}, splice=not a.no_splice, seed=a.seed)
        write_runs(items, a.items)
        print(f"wrote {len(items)} full runs to label to {a.items}, shuffled" +
              ("" if a.no_splice else " (narration and timestamps of steps 1..k copied from one twin into both)") +
              "; pair membership is only in the pairs CSV")
    return 0


# ------------------------------------------------------------------------------------------------------------- asof
def cmd_asof(a):
    if (a.k is None) == (a.pairs is None):
        raise CLIError("give either -k K or --pairs PAIRS.csv")
    keep = tuple(ASOF_META) + tuple(a.keep_meta or ())
    runs = read_runs(a.runs)
    if a.pairs:
        P = _read_csv(a.pairs, ("pair_id", "run_a", "run_b", "group"))
        _need(P, ["pair_id", "run_a", "run_b", "k"], "--pairs")
        if "kind" not in P.columns:
            P["kind"] = "opposite"
        ids = pd.concat([P.run_a.astype(str), P.run_b.astype(str)])
        if ids.duplicated().any():
            print(f"note: {int(ids.duplicated().sum())} runs appear in more than one pair; their views share a run_id")
        out, missing = _pair_items(P, {str(r.id): r for r in runs}, splice=not a.no_splice, view=True,
                                   keep_meta=keep, seed=a.seed)
        if missing:
            print(f"note: {missing} pairs refer to runs that are not in {a.runs}")
        write_runs(out, a.output)
        print(f"wrote {len(out)} as-of views (each pair member cut at its pair's k, outcome and meta removed, shuffled) "
              f"to {a.output}; pair membership is only in {a.pairs}")
        return 0
    if a.k < 1:
        raise CLIError("-k must be at least 1")
    out = asof_views(runs, a.k, keep_short=a.all, keep_meta=keep)
    write_runs(out, a.output)
    dropped = len(runs) - len(out)
    print(f"wrote {len(out)} as-of views (steps 1..{a.k}, outcome and meta removed) to {a.output}" +
          (f"; left out {dropped} runs with {a.k} or fewer steps (use --all to keep them)" if dropped else ""))
    return 0


# ------------------------------------------------------------------------------------------------------- swap-items
def cmd_swap_items(a):
    runs = read_runs(a.runs)
    if not runs:
        raise CLIError(f"no runs in {a.runs}")
    ids = pd.Series([str(r.id) for r in runs])
    if ids.duplicated().any():
        raise CLIError(f"{int(ids.duplicated().sum())} run ids appear more than once in {a.runs}; the key joins by run_id")
    keep = tuple(SWAP_META) + tuple(a.keep_meta or ())
    items, key = swap_items(runs, keep_meta=keep, seed=a.seed)
    write_runs(items, a.output)
    pd.DataFrame(key, columns=["item_id", "run_id", "stated"]).to_csv(a.key, index=False)
    print(f"wrote {len(items)} items to {a.output}: each of {len(runs)} runs twice, unchanged, with "
          f"meta.stated_outcome = success in one and failure in the other; shuffled, opaque item ids, true outcome "
          f"removed")
    print(f"wrote the key (item_id, run_id, stated) to {a.key}")
    if a.text_dir:
        os.makedirs(a.text_dir, exist_ok=True)
        said = {1: a.success_text or STATEMENTS[1], 0: a.failure_text or STATEMENTS[0]}
        for it, kk in zip(items, key):
            with open(os.path.join(a.text_dir, f"{it.id}.txt"), "w", encoding="utf-8") as fh:
                fh.write(render_text(it, said[kk["stated"]], a.max_field, k=a.k))
        print(f"wrote {len(items)} text renderings, the statement at the end, to {a.text_dir}/" +
              (f" (steps 1..{a.k} marked as Phase 1)" if a.k else ""))
    print("next: judge each item in its own call (items that share a context see each other's verdicts), save "
          f"item_id plus your labels as a CSV, then run: hindsight-audit swap-audit LABELS.csv --key {a.key}")
    return 0


# --------------------------------------------------------------------------------------------------------- branches
def _classifier(rules_path):
    if not rules_path:
        return lambda action: (action.split(None, 1)[0] if action.strip() else "none")
    df = _read_csv(rules_path, ("pattern", "class"))
    _need(df, ["pattern", "class"], "--rules")
    rules = [(re.compile(p), c) for p, c in zip(df["pattern"], df["class"])]

    def classify(action):
        for rx, c in rules:
            if rx.search(action):
                return c
        return "other"
    return classify


def cmd_branches(a):
    runs = [r for r in read_runs(a.runs) if r.outcome == r.outcome]
    classify = _classifier(a.rules)
    nodes = branch_nodes(runs, max_depth=a.max_depth)
    print(f"{len(runs)} runs with an outcome; branch nodes (sibling runs with identical steps 1..d that then take "
          f"different steps): {len(nodes)}")
    if not nodes:
        print("no branch nodes: they need several runs per group whose first steps are identical")
        return 0
    depth = pd.Series([n.depth + 1 for n in nodes]).value_counts().sort_index()
    print("nodes by the step at which siblings diverge: " + ", ".join(f"step {d}: {c}" for d, c in depth.items()))
    eff, R = node_effects(runs, nodes, classify=lambda key: classify(key[0]), min_rows=a.min_rows)
    # informative nodes per class: nodes where some siblings take the class and others do not
    mixed = R.groupby("node").cls.nunique()
    Rm = R[R.node.map(mixed) > 1]
    eff.insert(2, "n_nodes", [int(Rm[Rm.cls == c].node.nunique()) for c in eff.action_class])
    n_groups = R.group.nunique()
    print(f"\neffect of each action class vs the sibling actions at the same node (node fixed effects, SE clustered by "
          f"group; classes with >= {a.min_rows} rows; n_nodes: nodes where siblings differ in class):")
    if len(eff):
        show = eff.assign(effect_pp=100 * eff.effect, se_pp=100 * eff.se)[
            ["action_class", "n_rows", "n_nodes", "effect_pp", "se_pp", "z"]]
        print(show.to_string(index=False, float_format=lambda v: f"{v:.2f}", na_rep="n/a"))
    else:
        print("(no class has enough rows)")
    n_mixed = int((mixed > 1).sum())
    if n_mixed < 0.25 * len(mixed):
        hint = ("classes are the action's first word; rules that classify actions by their arguments (--rules) "
                "give more informative nodes") if not a.rules else "finer rules give more informative nodes"
        print(f"note: siblings differ in class at only {n_mixed} of {len(mixed)} nodes; {hint}")
    if n_groups < 30:
        print(f"note: only {n_groups} groups; standard errors clustered by group are unreliable with fewer than about 30")
    if n_groups >= 10 and Rm.cls.nunique() >= 2:
        cal = heldout_calibration(R)
        if cal["se"] > 0:
            print(f"held-out calibration slope of the joint class effects: {cal['slope']:.2f} (SE {cal['se']:.2f}; "
                  f"1 = calibrated, 0 = no predictive value)")
        else:
            print("held-out calibration: no outcome variation where the classes differ")
    if a.contrast:
        ca, cb = a.contrast
        _, R2 = class_branch_nodes([r.group for r in runs], [task_id(r) for r in runs],
                                   [[s.key() for s in r.steps] for r in runs],
                                   [[classify(s.action) for s in r.steps] for r in runs], [r.outcome for r in runs],
                                   min_runs=a.min_runs, max_depth=a.max_depth)
        c = contrast_effect(R2, ca, cb, min_runs=a.min_runs) if len(R2) else dict(n_nodes=0)
        if c.get("n_nodes", 0) == 0:
            print(f"\ncontrast {ca} vs {cb}: no node where both have >= {a.min_runs} sibling runs")
        else:
            print(f"\ncontrast {ca} vs {cb}: {100 * c['effect']:+.1f} pp [{100 * c['lo']:+.1f}, {100 * c['hi']:+.1f}] "
                  f"at {c['n_nodes']} nodes in {c['n_groups']} groups; {100 * c['share_a']:.0f}% of these siblings chose {ca}")
    if a.csv:
        eff.to_csv(a.csv, index=False)
        print(f"wrote {a.csv}")
    return 0


# ----------------------------------------------------------------------------------------------------------- audits
def cmd_swap_audit(a):
    df = _read_csv(a.labels, ("run_id", "item_id"))
    if a.key:
        _need(df, ["item_id"], "swap-audit --key")
        K = _read_csv(a.key, ("item_id", "run_id"))
        _need(K, ["item_id", "run_id", "stated"], "--key")
        clash = [c for c in ("run_id", "stated") if c in df.columns]
        if clash:
            print(f"note: column(s) {', '.join(clash)} of {a.labels} replaced by the key's")
        n = len(df)
        df = df.drop(columns=clash).merge(K[["item_id", "run_id", "stated"]], on="item_id", how="inner")
        if len(df) < n:
            print(f"note: {n - len(df)} label rows have an item_id that is not in {a.key}; ignored")
    try:
        _need(df, ["run_id", "stated"], "swap-audit")
    except CLIError as e:
        if not a.key and "item_id" in df.columns:
            raise CLIError(f"{e}; this file has item_id: add --key swap_key.csv") from None
        raise
    df["_stated"] = df["stated"].map(outcome_value)
    bad = int(df["_stated"].isna().sum())
    if bad:
        print(f"note: {bad} rows with a 'stated' value other than success/failure are ignored")
    factual = list(dict.fromkeys(a.factual or ()))
    named = list(dict.fromkeys((a.label or []) + factual))
    cols, skipped = _label_columns(df, {"run_id", "stated", "item_id"}, named, auto=not a.label)
    labels = pd.DataFrame({"run_id": df["run_id"], "stated": df["_stated"]})
    for col, values in cols.items():
        labels[col] = values
    table = swap_audit_table(labels, columns=list(cols), factual=factual, margin=a.margin, n_boot=a.boot,
                             seed=a.seed)
    print(format_swap_table(table, a.margin, skipped))
    if a.csv:
        _write_table(table.to_dict("records"), skipped, table.columns, a.csv)
    _check_named(named, table.to_dict("records"), df, "no run has readable labels under both stated outcomes")
    if not table.S.notna().any():
        raise CLIError("no label could be estimated: each needs at least 3 runs labeled under both stated outcomes")
    _check_skipped(skipped, a.allow_skipped, "swap-audit")
    return _gate(gate_failures(table), "label") if a.fail_on_flag else 0


def _write_table(rows, skipped, columns, path):
    """The audit table as CSV, with a row whose verdict starts with "skipped" for each skipped column."""
    rows = list(rows) + [dict(label=c, n=0, verdict=skipped_text(info)) for c, info in skipped.items()]
    pd.DataFrame(rows, columns=list(columns)).to_csv(path, index=False)
    print(f"wrote {path}")


def _check_named(named, rows, df, lacking):
    """A label column named with --label or --factual that has no estimate at all (n = 0) is an error."""
    n = {str(r["label"]): r["n"] for r in rows}
    for c in named:
        if not n.get(str(c)):
            raise CLIError(unauditable(c, df[c], what="label column", lacking=lacking))


TWIN_TABLE_COLUMNS = ["label", "n", "n_changed", "S", "lo", "hi", "p", "verdict", "aa_rate_opposite", "aa_rate_same",
                      "aa_diff", "aa_lo", "aa_hi"]


def _twin_row(col, values, L, opp, same, a):
    """(row, lines, no_aa) of one label in the twin audit: its row (TWIN_TABLE_COLUMNS), the lines it prints, and
    whether the A/A check was left out because the label has more than 10 distinct values."""
    lab = L.assign(_v=values).groupby("run_id")["_v"].mean()
    sa, sb = lab.reindex(opp.run_a.astype(str)).to_numpy(), lab.reindex(opp.run_b.astype(str)).to_numpy()
    ok = ~np.isnan(sa) & ~np.isnan(sb)
    r = twin_gap(sa[ok], sb[ok], n_boot=a.boot, seed=a.seed)
    row = dict(label=col, n=int(r["n"]), n_changed=int(r["n_changed"]), S=r["est"], lo=r["lo"], hi=r["hi"], p=r["p"],
               verdict=_verdict(r))
    lines = [f"  {col:20s} S - F {_ci(r['est'], r['lo'], r['hi']):28s} {_p(r['p']):12s} n = {r['n']} pairs   "
             f"{_verdict_text(r, 'pairs differ')}"]
    no_aa = bool(len(same)) and lab.dropna().nunique() > 10
    if len(same) and not no_aa:
        qa, qb = lab.reindex(same.run_a.astype(str)).to_numpy(), lab.reindex(same.run_b.astype(str)).to_numpy()
        aa = twin_aa_check(sa[ok], sb[ok], qa, qb, seed=a.seed)
        if aa["n_same"]:
            row.update(aa_rate_opposite=aa["rate_opposite"], aa_rate_same=aa["rate_same"], aa_diff=aa["diff"],
                       aa_lo=aa["lo"], aa_hi=aa["hi"])
            lines.append(f"  {'':20s} A/A: labels differ in {100 * aa['rate_opposite']:.1f}% of opposite pairs vs "
                         f"{100 * aa['rate_same']:.1f}% of same-outcome pairs, difference "
                         f"{_ci(aa['diff'], aa['lo'], aa['hi'], 100, ' pp', 1)}")
    return row, lines, no_aa


def cmd_twin_audit(a):
    L = _read_csv(a.labels, ("run_id",))
    _need(L, ["run_id"], "twin-audit")
    P = _read_csv(a.pairs, ("pair_id", "run_a", "run_b", "group"))
    _need(P, ["run_a", "run_b"], "--pairs")
    if "kind" not in P.columns:
        P["kind"] = "opposite"
    named = list(dict.fromkeys(a.label or []))
    cols, skipped = _label_columns(L, {"run_id", "k", "pair_id", "role", "kind", "outcome", "group"}, named,
                                   auto=not a.label)
    opp, same = P[P.kind == "opposite"], P[P.kind == "same"]
    print(f"twin audit: {len(opp)} opposite-outcome pairs, {len(same)} same-outcome pairs. The label of steps 1..k "
          f"must be equal for both twins;\nS - F is the success twin's label minus the failure twin's (95% "
          f"pair-bootstrap CI, sign-flip p)")
    rows, no_aa = [], []
    for col, values in cols.items():
        row, lines, skip_aa = _twin_row(col, values, L, opp, same, a)
        rows.append(row)
        print("\n".join(lines))
        if skip_aa:
            no_aa.append(str(col))
    for c, info in skipped.items():
        print(f"  {c:20s} {skipped_text(info)}")
    if no_aa:
        print(f"(A/A disagreement check not shown for {', '.join(no_aa)}: more than 10 distinct values, so twins "
              f"almost always differ)")
    if a.csv:
        _write_table(rows, skipped, TWIN_TABLE_COLUMNS, a.csv)
    _check_named(named, rows, L, "no opposite-outcome pair has both runs labeled")
    if not any(r["S"] == r["S"] for r in rows):
        raise CLIError("no label could be estimated: each needs at least 3 opposite pairs with both runs labeled")
    _check_skipped(skipped, a.allow_skipped, "twin-audit")
    return _gate(gate_failures(pd.DataFrame(rows), "pairs"), "label") if a.fail_on_flag else 0


# --------------------------------------------------------------------------------------------------------- landmark
def cmd_landmark(a):
    R = _runs_table(a.runs)
    E = _read_csv(a.events, ("run_id",))
    _need(E, ["run_id", "step"], "the events file")
    known = set(R.run_id)
    unknown = int((~E.run_id.astype(str).isin(known)).sum())
    if unknown:
        print(f"note: {unknown} events refer to runs that are not in {a.runs}; ignored")
    ons = onsets_from_events(E, R.run_id, min_count=a.min_count)
    behaviors = a.behavior or list(ons.columns)
    missing = [b for b in behaviors if b not in ons.columns]
    if missing:
        raise CLIError(f"no events for behavior(s): {', '.join(missing)}")
    y, Ln = R.outcome.to_numpy(float), R.n_steps.to_numpy(float)
    task = R.task_id.astype(str).to_numpy()
    ok = ~np.isnan(y)
    lms = a.landmarks or default_landmarks(Ln[ok])
    has_tasks = pd.Series(task[ok]).value_counts().max() > 1 if ok.any() else False
    within = has_tasks and not a.no_within_task
    n_tasks = len(set(task[ok]))
    print(f"{len(R)} runs ({int((~ok).sum())} without an outcome, dropped); {n_tasks} tasks; "
          f"success rate {np.nanmean(y):.3f}; median length {np.median(Ln[ok]):g} steps")
    if has_tasks and n_tasks < 30:
        print(f"note: only {n_tasks} tasks. Standard errors and CIs are clustered by task and are unreliable with "
              f"fewer than about 30 tasks; --placebo-draws shows how far off they are on these runs")
    print(f"landmarks: steps {', '.join(map(str, lms))}; the landmark contrast compares runs still running at step L "
          f"by whether the behavior occurred in steps 1..L-1" + (", within task" if within else ""))
    if a.min_count > 1:
        print(f"a behavior 'occurs' at its {a.min_count}th event")
    for b in behaviors:
        on = ons[b].to_numpy(float)
        late = int(np.sum(np.isfinite(on) & (on > Ln)))
        print(f"\n{b}: occurs in {100 * np.mean(on <= Ln):.1f}% of runs" +
              (f" ({late} runs have events after their last step; check the step numbering)" if late else ""))
        rows = [("ever vs never (naive)", ever_effect(on, Ln, y, task, n_boot=a.boot, seed=a.seed))]
        if has_tasks:
            rows.append(("ever vs never, within task", ever_effect(on, Ln, y, task, within_task=True, n_boot=a.boot,
                                                                   seed=a.seed)))
        lm = landmark_effect(on, Ln, y, task, landmarks=lms, within_task=within, n_boot=a.boot, seed=a.seed)
        rows.append(("landmark", lm))
        for name, r in rows:
            print(f"  {name:28s} {_pp(r):28s} {_z(r)}")
        print(f"  (landmark rows: {lm['n_rows']} run-landmark pairs from {lm['n_runs']} runs, {lm['n_exposed']} exposed)")
    if a.placebo_draws:
        summ, _ = coinflip_placebo(Ln, y, task if has_tasks else None, p=a.placebo_p, n_draws=a.placebo_draws,
                                   landmarks=lms, within_task=within, seed=a.seed)
        print(f"\ncoin-flip placebo on these runs: a label firing on {100 * a.placebo_p:g}% of steps, true effect 0; "
              f"share of {a.placebo_draws} draws flagged with |z| > 3 (about 0.3% for a calibrated analysis):")
        for rr in summ.itertuples():
            print(f"  {rr.analysis:28s} {100 * rr.share_flagged:5.1f}%   mean effect {100 * rr.mean_effect:+.2f} pp")
    return 0


# ----------------------------------------------------------------------------------------------------------- parser
DESCRIPTION = """Audit LLM judges and behavior analytics on agent traces for hindsight leakage:
labels that depend on how a run ended rather than on what the agent did.

workflow: convert -> asof / swap-items -> your judge -> swap-audit; twins/twin-audit; landmark; branches"""

EPILOG = """Start with `hindsight-audit demo` (synthetic runs, a few seconds) or
`hindsight-audit examples sample` (a tiny sample to try the commands on).
`hindsight-audit <command> -h` shows a command's options and the columns of the files it reads.
In Python, hindsight_audit.audit_judge(runs, judge, k=10) runs swap-items, your judge and
swap-audit in one call.

exit status: 0 success; 1 no command given; 2 usage or input error, including, in swap-audit
and twin-audit, a label column that was skipped because none of its values can be read
(unless --allow-skipped) or that cannot be audited; 3 swap-audit or twin-audit with
--fail-on-flag found a label that fails the gate."""

AUDIT_EXIT = """
Exit status:
  0  the audit ran (with --fail-on-flag: and no label fails the gate)
  2  input error, including a label column that was skipped because none of its values is a number, a score such
     as 6/7 or a yes/no word (unless --allow-skipped; the table lists it), a column named with --label{factual}
     that {lacking}, or no label with an estimate at all
  3  with --fail-on-flag: {gate}
--csv writes the table, with a row whose verdict starts with "skipped" for each skipped column."""

SWAP_HELP = """Outcome-swap audit from a labels CSV.

The judge labels each run twice, once told that the run succeeded and once told that it failed; the trajectory is
the same, so any shift in a label about the process is outcome leakage.

Columns of LABELS (one row per judge call):
  run_id    the run that was judged
  stated    the outcome the judge was told: 1/0, true/false or success/failure
  <label>   one or more label columns, e.g. quality, on_track (default: every other column): numbers, scores such
            as 6/7 (read as 6), or yes/no words (yes/no, y/n, true/false, also "Yes." or "NO")
With --key KEY.csv (written by `swap-items`), LABELS needs item_id instead of run_id and stated.
Rows with the same run_id and stated value are averaged. A column none of whose values can be read is skipped and
listed; values that cannot be read in other columns count as missing.

The verdict is FLAGGED when the 95% CI of the shift excludes 0; when the sign-flip p is 0.05 or more the row says so.
Labels named with --factual (facts about the steps, such as ran_tests) also get an equivalence test, the
pre-registered test of the factual tags in Exp 9: the shift is shown to be negligible when its 90% CI lies inside
+/- MARGIN. For a yes/no label on which fewer than 10 runs changed, the bootstrap CI says little (with no change at
all it is [0, 0]), so the test asks instead that an exact 95% bound on the share of runs that changed be below
MARGIN: with no change, that needs at least 59 runs at the default margin.
In Python, hindsight_audit.audit_judge(runs, judge) runs swap-items, your judge and this audit in one call.
""" + AUDIT_EXIT.format(factual=" or --factual", lacking="no run has labels for under both stated outcomes",
                        gate="a label could not be estimated, a label not named with --factual "
                        "is FLAGGED,\n     or a label named with --factual is not shown to be equivalent")

SWAP_ITEMS_HELP = """Write outcome-swap items: every run twice, its trajectory unchanged, once stated as a success and once
as a failure (meta.stated_outcome), in a shuffled order with opaque item ids and the true outcome removed.

Render each item as your judge normally sees a finished run, with the stated outcome where the real one would appear
(or use --text-dir for a plain rendering that ends with an Exp 9 style "Evaluation result" block). Judge each item in
its own call: items that share a context see each other's verdicts. Save item_id and your labels as a CSV and run
`hindsight-audit swap-audit LABELS.csv --key KEY.csv`.

Columns of KEY: item_id, run_id, stated (1 = the item states a success, 0 = a failure)."""

TWIN_HELP = """Twin audit from a labels CSV and the pairs CSV written by `twins --csv`.

For each twin pair the judge labels steps 1..k of both runs (as deployed: full runs, outcome visible if it usually
is). Steps 1..k are identical, so the labels must agree; a systematic success-minus-failure gap is leakage from the
ending. Same-outcome pairs in PAIRS give an A/A check for labels with at most 10 distinct values: the share of
pairs whose labels differ must be the same for opposite- and same-outcome twins.

Columns of LABELS (one row per judged run):
  run_id    the run that was judged (each run is in at most one pair)
  <label>   one or more label columns, numbers or yes/no (default: every such column except k)
Columns of PAIRS: pair_id, kind (opposite or same), run_a, run_b, k (from `twins --csv`; run_a is the success twin).
The verdict is FLAGGED when the 95% CI of S - F excludes 0; when the sign-flip p is 0.05 or more the row says so.
""" + AUDIT_EXIT.format(factual="", lacking="no opposite-outcome pair has labels for in both runs",
                        gate="a label is FLAGGED or could not be estimated")

LANDMARK_HELP = """Landmark analysis of step-level behaviors, next to the naive ever-vs-never comparison.

Columns of EVENTS (one row per occurrence):
  run_id    the run
  step      the step at which the behavior occurred, counting from 1
  behavior  optional: the behavior's name (several behaviors in one file)
RUNS: a generic JSONL file (task_id, outcome and the number of steps come from it) or a CSV with columns run_id,
task_id, outcome, n_steps."""


def _audit_options(p, gate):
    p.add_argument("--allow-skipped", action="store_true", help="audit the readable label columns even when some were "
                                                                 "skipped (default: exit with status 2)")
    p.add_argument("--fail-on-flag", action="store_true", help=f"exit with status 3 when {gate}")
    p.add_argument("--csv", metavar="PATH", help="also write the audit table to this CSV")
    p.add_argument("--boot", type=int, default=10000, help="bootstrap draws (default 10000)")
    p.add_argument("--seed", type=int, default=0, help="random seed (default 0)")


def build_parser():
    fmt = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="hindsight-audit", description=DESCRIPTION, epilog=EPILOG, formatter_class=fmt)
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", metavar="<command>", title="commands, in workflow order")

    p = sub.add_parser("demo", help="run every audit on synthetic runs (a few seconds, no files)",
                       description="Run every audit on synthetic runs with planted effects. Needs no files and takes "
                                   "a few seconds.")
    p.add_argument("--seed", type=int, default=0, help="random seed of the synthetic data (default 0)")
    p.add_argument("--tasks", type=int, default=300, help="number of synthetic tasks, 8 runs each (default 300)")
    p.add_argument("--draws", type=int, default=100, help="coin-flip placebo draws (default 100)")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("examples", help="copy a tiny sample to try the commands on (no data needed)",
                       description="Copy a tiny synthetic sample to a folder, to try the commands without data of "
                                   "your own: runs.jsonl (runs in the generic format), swap_labels.csv (a toy judge's "
                                   "labels of the swap items of those runs), events.csv (step-level behaviors, for "
                                   "landmark) and audit_my_judge.py (the same audit in Python).")
    p.add_argument("dir", nargs="?", default="hindsight_examples", metavar="DIR",
                   help="folder to copy the files to (created if needed; default hindsight_examples)")
    p.set_defaults(func=cmd_examples)

    p = sub.add_parser("convert", help="convert OTel, SWE-rebench, chat or ATIF traces to runs JSONL",
                       formatter_class=fmt,
                       description="Convert traces to the generic JSONL run format (see the package README for the "
                                   "exact mapping of each format).\n\n  otel     OTLP/JSON trace export with GenAI "
                                   "semantic conventions (judgeval judgment.* attributes also read)\n  rebench  SWE-rebench "
                                   "leaderboard trajectories (.parquet, .json, .jsonl)\n  chat     chat message lists with "
                                   "tool calls (.json, .jsonl)\n  atif     Agent Trajectory Interchange Format documents")
    p.add_argument("inputs", nargs="+", metavar="INPUT", help="trace file(s)")
    p.add_argument("--from", dest="from_format", required=True, choices=sorted(READERS), help="input format")
    p.add_argument("-o", "--output", required=True, help="output JSONL ('-' for stdout)")
    p.add_argument("--outcome-key", help="otel: attribute holding the outcome; atif: dotted field path")
    p.add_argument("--task-key", help="otel: attribute holding the task id; atif: dotted field path")
    p.add_argument("--group-key", action="append", help="otel: attribute(s) appended to the task id to form the group, "
                                                        "e.g. service.version (repeatable)")
    p.add_argument("--run-key", help="otel: attribute whose value identifies a run, e.g. judgment.session_id, so that "
                                     "the traces of one multi-request session form one run (default: one run per "
                                     "trace)")
    p.add_argument("--run-info", help="CSV with run_id and any of task_id, group, outcome, applied after conversion")
    p.add_argument("--limit", type=int, help="convert at most this many runs")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("asof", help="as-of views: each run cut after step k, outcome removed",
                       description="Write as-of views: each run as it was after step k (with --pairs, each twin "
                                   "after its pair's k), with the outcome removed and meta reduced to task_id, "
                                   "task_text and agent, since other keys such as final_text can carry the ending. "
                                   "A label of steps 1..k computed from an as-of view cannot depend on how the run "
                                   "ended; that is the fix for hindsight leakage. Runs with k or fewer steps are left "
                                   "out unless --all is given.")
    p.add_argument("runs", metavar="RUNS.jsonl", help="runs in the generic JSONL format")
    p.add_argument("-k", type=int, help="cut every run after step k")
    p.add_argument("--pairs", help="pairs CSV from `twins --csv`: cut each pair member at its pair's k")
    p.add_argument("-o", "--output", required=True, help="output JSONL")
    p.add_argument("--all", action="store_true", help="-k: also keep runs with k or fewer steps; their view is the "
                                                      "whole run, so it shows that and how the run stopped")
    p.add_argument("--no-splice", action="store_true", help="--pairs: keep each twin's own narration")
    p.add_argument("--keep-meta", action="append", metavar="KEY", help="also keep this meta key in the views "
                   "(repeatable; default: only task_id, task_text and agent, since other keys such as final_text can "
                   "carry the ending)")
    p.add_argument("--seed", type=int, default=0, help="--pairs: seed of the shuffled order (default 0)")
    p.set_defaults(func=cmd_asof)

    p = sub.add_parser("swap-items", help="outcome-swap items: each run twice, verdict stated both ways",
                       description=SWAP_ITEMS_HELP, formatter_class=fmt)
    p.add_argument("runs", metavar="RUNS.jsonl", help="runs in the generic JSONL format")
    p.add_argument("-o", "--output", required=True, help="output JSONL of items")
    p.add_argument("--key", required=True, help="output CSV: item_id, run_id, stated")
    p.add_argument("--text-dir", help="also write one plain-text rendering per item, ending with the statement")
    p.add_argument("--success-text", help="--text-dir: the statement for stated success (default: an Exp 9 style "
                                          "'Evaluation result' block)")
    p.add_argument("--failure-text", help="--text-dir: the statement for stated failure")
    p.add_argument("-k", type=int, help="--text-dir: say in each rendering that steps 1..K are Phase 1, the steps the "
                                        "judge's questions are about (as audit_judge's k does)")
    p.add_argument("--max-field", type=int, help="--text-dir: cut the task text and each step field to this many "
                                                  "characters")
    p.add_argument("--keep-meta", action="append", metavar="KEY", help="also keep this meta key in the items "
                   "(repeatable; default: task_id, task_text, agent and final_text)")
    p.add_argument("--seed", type=int, default=0, help="seed of the shuffled order (default 0)")
    p.set_defaults(func=cmd_swap_items)

    p = sub.add_parser("swap-audit", help="outcome-swap audit of your judge's labels of the items",
                       description=SWAP_HELP, formatter_class=fmt)
    p.add_argument("labels", metavar="LABELS.csv", help="judge labels, columns as above")
    p.add_argument("--key", help="key CSV from `swap-items`: LABELS then needs item_id instead of run_id and stated")
    p.add_argument("--label", action="append", help="label column(s) to audit (repeatable; default: every column "
                                                     "with numbers or yes/no words)")
    p.add_argument("--factual", action="append", metavar="COL", help="label column(s) that state facts about the "
                   "steps, such as ran_tests: also test that the shift is inside +/- --margin (repeatable)")
    p.add_argument("--margin", type=float, default=0.05, help="--factual: equivalence margin in label units (default "
                                                               "0.05, which is 5 pp on a yes/no label)")
    _audit_options(p, "a label could not be estimated, a label not named with --factual is FLAGGED, or a "
                      "--factual label is not shown to be equivalent")
    p.set_defaults(func=cmd_swap_audit)

    p = sub.add_parser("twins", help="twin pairs: same task, same first k steps, different outcomes",
                       description="Find twin pairs: two runs of the same group (task) whose first k steps, actions "
                                   "and observations, are identical (k >= --min-shared) and whose outcomes differ, "
                                   "plus same-outcome pairs for an A/A check unless --no-same. A judge that labels "
                                   "steps 1..k must give both twins the same label; label them and run `twin-audit`. "
                                   "--csv writes the pairs; --items writes both runs of every pair, shuffled, ready "
                                   "to label.")
    p.add_argument("runs", metavar="RUNS.jsonl", help="runs in the generic JSONL format")
    p.add_argument("--min-shared", type=int, default=3, help="minimum identical prefix length k (default 3)")
    p.add_argument("--csv", help="write the pairs to this CSV")
    p.add_argument("--items", help="write both runs of every pair to this JSONL, ready to label")
    p.add_argument("--no-same", action="store_true", help="skip same-outcome pairs")
    p.add_argument("--no-splice", action="store_true", help="--items: keep each twin's own narration in steps 1..k")
    p.add_argument("--seed", type=int, default=0, help="--items: seed of the shuffled order (default 0)")
    p.set_defaults(func=cmd_twins)

    p = sub.add_parser("twin-audit", help="twin audit of your judge's labels of the twin pairs", description=TWIN_HELP,
                       formatter_class=fmt)
    p.add_argument("labels", metavar="LABELS.csv", help="judge labels, columns as above")
    p.add_argument("--pairs", required=True, help="pairs CSV from `twins --csv`")
    p.add_argument("--label", action="append", help="label column(s) to audit (repeatable; default: every column "
                                                     "with numbers or yes/no words)")
    _audit_options(p, "a label is FLAGGED or could not be estimated")
    p.set_defaults(func=cmd_twin_audit)

    p = sub.add_parser("landmark", help="landmark contrasts and coin-flip placebo for step behaviors",
                       description=LANDMARK_HELP, formatter_class=fmt)
    p.add_argument("events", metavar="EVENTS.csv", help="step-level events, columns as above")
    p.add_argument("--runs", required=True, help="RUNS.jsonl or a runs CSV")
    p.add_argument("--landmarks", type=int, nargs="+", help="landmark steps (default: every 5 steps up to the 75th "
                                                            "percentile of run length)")
    p.add_argument("--behavior", action="append", help="behavior(s) to analyze (default: all)")
    p.add_argument("--min-count", type=int, default=1, help="a behavior occurs at its n-th event (default 1)")
    p.add_argument("--no-within-task", action="store_true", help="landmark contrast without task fixed effects")
    p.add_argument("--boot", type=int, default=2000, help="task-cluster bootstrap draws (default 2000)")
    p.add_argument("--seed", type=int, default=0, help="random seed (default 0)")
    p.add_argument("--placebo-draws", type=int, default=0, help="also run this many coin-flip placebo draws")
    p.add_argument("--placebo-p", type=float, default=0.01, help="per-step firing rate of the placebo (default 0.01)")
    p.set_defaults(func=cmd_landmark)

    p = sub.add_parser("branches", help="effects of actions at branch points (natural experiments)",
                       description="Effects of actions at branch points: nodes where sibling runs of one group share "
                                   "steps 1..d and then take different steps. Each action class is compared with "
                                   "the sibling actions at the same node (node fixed effects, SE clustered by "
                                   "group). The difference estimates the action's effect on the outcome only when "
                                   "the choice at the node was made by sampling: the same agent with the same "
                                   "prompt, run at temperature > 0, so that chance alone decided which sibling took "
                                   "which step. Runs of different agents, prompts or environments in one group break "
                                   "that: put them in separate groups (convert --group-key or --run-info).")
    p.add_argument("runs", metavar="RUNS.jsonl", help="runs in the generic JSONL format")
    p.add_argument("--rules", help="CSV with columns pattern,class: regex rules mapping an action to a class (first "
                                   "match wins, else 'other'); default class: the action's first word (the tool name)")
    p.add_argument("--max-depth", type=int, default=12, help="longest shared history considered (default 12)")
    p.add_argument("--min-rows", type=int, default=20, help="minimum rows per class (default 20)")
    p.add_argument("--contrast", nargs=2, metavar=("CLASS_A", "CLASS_B"), help="effect of choosing A instead of B")
    p.add_argument("--min-runs", type=int, default=3, help="--contrast: minimum sibling runs per class at a node "
                                                            "(default 3)")
    p.add_argument("--csv", help="write the effects table to this CSV")
    p.set_defaults(func=cmd_branches)
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    if not getattr(a, "func", None):
        ap.print_help()
        return 1
    try:
        return a.func(a)
    except CLIError as e:
        print(f"hindsight-audit {a.command}: error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
    except (OSError, ValueError) as e:      # unreadable or malformed input (pandas parser errors are ValueErrors)
        msg = f"no such file: {e.filename}" if isinstance(e, FileNotFoundError) else str(e) or type(e).__name__
        print(f"hindsight-audit {a.command}: error: {msg}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
