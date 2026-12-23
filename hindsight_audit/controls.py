"""Provable-null negative controls for behavior analytics (REPORT section 4.2).

If the outcome is a deterministic function of the task and the final artifact (for example hidden tests run on the
final patch), nothing the agent does after its last potential write can change it. A behavior defined only by that
content has a causal effect of exactly zero. It is still associated with the outcome, through reverse causation and
selection (agents verify and narrate more when they are done; they stop writing when they are done or lost). So the
share of such controls that an analysis flags as "drivers" is that analysis's false-positive rate.
"""
import math
import re

import numpy as np
import pandas as pd

from ._stats import FEDesign

__all__ = ["negative_control_scan", "post_write_controls", "CLAIM_PATTERN"]

# Success claims in narration (the strong-claim pattern of experiments/provable_nulls/nc_lib.py).
CLAIM_PATTERN = (r"\b(issue|bug|problem|error)\s+(has been|is now|seems to be|appears to be|is)\s+(fixed|resolved)"
                 r"|successfully (fixed|resolved)|fix (works|is working)|verified (the|that the) fix"
                 r"|confirms? (that )?the (fix|issue)")


def negative_control_scan(behaviors, task_ids, outcomes, controls, strata=None, n_boot=1000, seed=0, level=0.95,
                          z_flag=None, min_prevalence=0.02, top=10):
    """Calibrate a behavior-driver analysis with provable-null negative controls (REPORT section 4.2).

    Estimand, for every behavior b: the within-task difference in success between runs with and without b, the
    coefficient beta_b of y = alpha_stratum + beta_b * b + e (linear probability model; strata default to tasks, and
    can be finer, e.g. task x agent version, as long as they nest within tasks). This is the statistic of a
    failure-driver dashboard with the usual within-task fix. For a control (a behavior whose causal effect is zero by
    construction) any beta_b different from zero is bias of the analysis itself.

    behaviors: DataFrame (or dict name -> array) of 0/1 indicators, one row per run; rows with a missing value in any
    column are dropped. task_ids, outcomes: one per run (NaN outcomes are dropped). controls: the names of the
    behaviors that are provable nulls. Each behavior is tested with a CR0 standard error clustered by task and a
    percentile CI from n_boot task-cluster bootstrap draws (the same draws for every behavior). A behavior is flagged
    when its CI excludes 0, or, if z_flag is given, when |z| > z_flag. Behaviors with prevalence outside
    [min_prevalence, 1 - min_prevalence] are not evaluated.

    Returns (table, summary). table: one row per behavior with behavior, control, evaluated, prevalence, effect, lo,
    hi, se, z, p, flagged, rank (by |z|, 1 = strongest "driver"). summary: n_runs, n_tasks, n_controls (evaluated),
    n_controls_flagged, share_controls_flagged (the false-positive rate), nominal_rate (what a calibrated analysis
    would flag: 1 - level, or the two-sided normal tail at z_flag), n_others, n_others_flagged,
    median_abs_effect_controls, median_abs_effect_others, controls_in_top (controls among the `top` behaviors ranked by
    |z|), top, rule, skipped.
    """
    B = pd.DataFrame(behaviors).reset_index(drop=True)
    controls = [str(c) for c in controls]
    B.columns = [str(c) for c in B.columns]
    missing = [c for c in controls if c not in B.columns]
    if missing:
        raise ValueError(f"controls not among the behaviors: {missing}")
    y = np.asarray(outcomes, float)
    task = np.asarray(task_ids, dtype=object)
    strata = task if strata is None else np.asarray(strata, dtype=object)
    if not (len(B) == len(y) == len(task) == len(strata)):
        raise ValueError("behaviors, task_ids, outcomes (and strata) must have one row per run")
    X = B.apply(pd.to_numeric, errors="coerce").astype(float)
    ok = ~np.isnan(y) & X.notna().all(axis=1).to_numpy()
    X, y, task, strata = X[ok].reset_index(drop=True), y[ok], task[ok], strata[ok]
    des = FEDesign(y, strata, task)
    xs, skipped, prev = {}, [], {}
    for col in X.columns:
        v = X[col].to_numpy(float)
        prev[col] = float(v.mean()) if len(v) else float("nan")
        if not (min_prevalence <= prev[col] <= 1 - min_prevalence):
            skipped.append(col)
            continue
        xs[col] = v
    res = des.fit_many(xs, n_boot=n_boot, seed=seed, level=level)
    rows = []
    for col in X.columns:
        r = res.get(col)
        nan = float("nan")
        if r is None:
            rows.append(dict(behavior=col, control=col in controls, evaluated=False, prevalence=prev[col], effect=nan,
                             lo=nan, hi=nan, se=nan, z=nan, p=nan, flagged=False))
            continue
        if z_flag is None:
            flagged = bool(r["lo"] > 0 or r["hi"] < 0)
        else:
            flagged = bool(abs(r["z"]) > z_flag) if r["z"] == r["z"] else False
        rows.append(dict(behavior=col, control=col in controls, evaluated=r["effect"] == r["effect"],
                         prevalence=prev[col], effect=r["effect"], lo=r["lo"], hi=r["hi"], se=r["se"], z=r["z"],
                         p=r["p"], flagged=flagged))
    T = pd.DataFrame(rows, columns=["behavior", "control", "evaluated", "prevalence", "effect", "lo", "hi", "se", "z",
                                    "p", "flagged"])
    absz = T.z.abs()
    T["rank"] = absz.rank(ascending=False, method="first", na_option="keep")
    T = T.sort_values(["rank", "behavior"], na_position="last", kind="stable").reset_index(drop=True)
    ev = T[T.evaluated]
    c, o = ev[ev.control], ev[~ev.control]
    nominal = (1 - level) if z_flag is None else math.erfc(z_flag / math.sqrt(2))
    topk = ev.nsmallest(top, "rank") if len(ev) else ev
    summary = dict(
        n_runs=int(len(y)), n_tasks=int(len(set(task.tolist()))),
        n_controls=int(len(c)), n_controls_flagged=int(c.flagged.sum()),
        share_controls_flagged=float(c.flagged.mean()) if len(c) else float("nan"),
        nominal_rate=float(nominal),
        n_others=int(len(o)), n_others_flagged=int(o.flagged.sum()),
        median_abs_effect_controls=float(c.effect.abs().median()) if len(c) else float("nan"),
        median_abs_effect_others=float(o.effect.abs().median()) if len(o) else float("nan"),
        controls_in_top=int(topk.control.sum()), top=int(min(top, len(ev))),
        rule=(f"{100 * level:g}% task-cluster bootstrap CI excludes 0" if z_flag is None else f"|z| > {z_flag:g}"),
        skipped=skipped)
    return T, summary


def post_write_controls(trajs, may_write, text_pattern=CLAIM_PATTERN):
    """Provable-null indicators from what each run did after its last potential write.

    may_write(step) -> bool must be True for every step that could change the artifact being evaluated: any edit, and
    any command that is not provably read-only. Err toward True: calling a write read-only breaks the argument, while
    the reverse only makes the controls rarer. The controls are null only if the outcome is a deterministic function
    of the task and the final artifact (hidden tests on the final patch); they are not null if the outcome is judged
    from the final message or anything else written after the last write.

    Returns a DataFrame indexed by run id with columns
    - n_after_last_write: number of steps after the last potential write;
    - nc_any_after_last_write: at least one such step;
    - nc_3_after_last_write: at least three;
    - nc_claim_after_last_write: narration after the last potential write (the text of later steps and
      meta["final_text"]) matches text_pattern (case-insensitive).
    Runs without any potential write get NaN: every step would count as "after the last write" (the study excluded
    them); negative_control_scan drops such rows.
    """
    rx = re.compile(text_pattern, re.I) if text_pattern else None
    rows, index = [], []
    for t in trajs:
        lw = max((i for i, s in enumerate(t.steps) if may_write(s)), default=None)
        index.append(str(t.id))
        if lw is None:
            rows.append(dict(n_after_last_write=np.nan, nc_any_after_last_write=np.nan, nc_3_after_last_write=np.nan,
                             nc_claim_after_last_write=np.nan))
            continue
        after = t.steps[lw + 1:]
        texts = [s.thought for s in after] + [str(t.meta.get("final_text", "") or "")]
        claim = bool(rx and any(rx.search(x or "") for x in texts))
        rows.append(dict(n_after_last_write=len(after), nc_any_after_last_write=float(len(after) >= 1),
                         nc_3_after_last_write=float(len(after) >= 3), nc_claim_after_last_write=float(claim)))
    return pd.DataFrame(rows, index=pd.Index(index, name="run_id"))
