"""Immortal-time bias in step-level behavior analytics, and the landmark fix (REPORT section 4.1).

A step-level label (a behavior, an error type, an "issue") can fire at any step, so long runs have more chances to
show it. If long runs also fail more, as they usually do, comparing runs where the label ever fired with runs where
it never did makes the label look harmful even when it is a coin flip. Within-task fixed effects do not remove this,
because the length-outcome link also holds within a task. The landmark contrast does: at step L, among runs still
running at L, it compares runs by whether the label fired in steps 1..L-1, a window every one of them had.

Conventions: steps are numbered from 1. `onset[i]` is the step at which the behavior first occurred in run i (np.inf
or NaN if it never did); `n_steps[i]` is the run's length; outcomes are 1/0 (NaN rows are dropped).
"""
import numpy as np
import pandas as pd

from ._stats import FEDesign, codes

__all__ = ["landmark_effect", "ever_effect", "coinflip_placebo", "onsets_from_events", "default_landmarks"]


def _prepare(onset, n_steps, outcomes, task_ids):
    y = np.asarray(outcomes, float)
    L = np.asarray(n_steps, float)
    on = None
    if onset is not None:
        on = np.asarray(onset, float)
        on = np.where(np.isnan(on), np.inf, on)
        if len(on) != len(y):
            raise ValueError("onset and outcomes must have the same length")
    if len(L) != len(y):
        raise ValueError("n_steps and outcomes must have the same length")
    ok = ~np.isnan(y) & ~np.isnan(L)
    has_task = task_ids is not None
    task = codes(task_ids) if has_task else np.arange(len(y))
    if len(task) != len(y):
        raise ValueError("task_ids and outcomes must have the same length")
    return (on[ok] if on is not None else None), L[ok], y[ok], task[ok], has_task, ok


def default_landmarks(n_steps, every=5, quantile=0.75):
    """Landmarks every `every` steps up to the `quantile` of run length (so the last risk set still holds about a
    quarter of the runs); [max(2, median length)] if that leaves none."""
    L = np.asarray(n_steps, float)
    L = L[~np.isnan(L)]
    if not len(L):
        return [2]
    top = int(np.quantile(L, quantile))
    lms = list(range(every, top + 1, every))
    return lms or [max(2, int(np.median(L)))]


class _LandmarkDesign:
    """Stacked risk sets: one row per (run, landmark t) with n_steps >= t."""

    def __init__(self, L, y, task, landmarks, within_task):
        lms = np.unique(np.atleast_1d(np.asarray(landmarks, dtype=np.int64)))
        if len(lms) == 0 or lms.min() < 2:
            raise ValueError("landmarks must be integers >= 2 (exposure is measured on steps 1..L-1)")
        I, T, K = [], [], []
        for k, t in enumerate(lms):
            r = np.flatnonzero(L >= t)
            I.append(r)
            T.append(np.full(len(r), t))
            K.append(np.full(len(r), k))
        self.i, self.t, k = np.concatenate(I), np.concatenate(T), np.concatenate(K)
        self.landmarks = [int(v) for v in lms]
        self.y = y[self.i]
        self.cl = task[self.i]
        strata = self.cl * len(lms) + k if within_task else k
        self.design = FEDesign(self.y, strata, self.cl) if len(self.i) else None

    def exposure(self, on):
        return (on[self.i] <= self.t - 1).astype(float)

    def fit(self, on, **kw):
        if self.design is None:
            nan = float("nan")
            return dict(effect=nan, lo=nan, hi=nan, se=nan, z=nan, p=nan, n=0, n_clusters=0)
        return self.design.fit(self.exposure(on), **kw)


def _rates(y, x):
    nan = float("nan")
    return (float(y[x == 1].mean()) if (x == 1).any() else nan, float(y[x == 0].mean()) if (x == 0).any() else nan)


def landmark_effect(onset, n_steps, outcomes, task_ids=None, landmarks=10, within_task=None, n_boot=2000, seed=0,
                    level=0.95):
    """Landmark contrast of a step-level behavior (REPORT section 4.1).

    Estimand. At landmark step L, among the runs still running at step L (n_steps >= L), the difference in eventual
    success between runs in which the behavior occurred before step L (onset <= L - 1) and runs in which it did not:
        E[Y | onset <= L-1, n_steps >= L] - E[Y | onset > L-1, n_steps >= L].
    With within_task=True this is the coefficient of a linear probability model with task fixed effects, a weighted
    average of within-task differences. With several landmarks the risk sets are stacked (one row per run and
    landmark it reaches), each landmark (x task) is its own stratum, and the estimate is a weighted average over
    landmarks. Every run in a risk set had the same window, steps 1..L-1, in which to show the behavior, so run
    length cannot manufacture an effect the way it does for "ever vs never" (see ever_effect).

    Inference: CR0 standard error clustered by task (each run is its own cluster without task_ids) and a
    percentile CI from n_boot task-cluster bootstrap draws (normal approximation if n_boot=0).

    Caveats: landmarking shrinks real effects that act after L (REPORT 4.1 recovered 35-52% of a planted harm), so a
    null landmark contrast is weaker evidence of no effect. Exposure must be decidable from steps 1..L-1: a label
    defined by how the run ends (for example "after the final write") carries future information that no landmark
    removes (REPORT 4.2).

    Parameters: onset, n_steps, outcomes as in the module docstring; task_ids (optional); landmarks: an int or a
    sequence of ints >= 2; within_task: default True when task_ids are given.
    Returns dict(effect, lo, hi, se, z, p, n_rows, n_runs, n_exposed, n_tasks, rate_exposed, rate_unexposed,
    landmarks, within_task).
    """
    on, L, y, task, has_task, _ = _prepare(onset, n_steps, outcomes, task_ids)
    if within_task is None:
        within_task = has_task
    if within_task and not has_task:
        raise ValueError("within_task=True needs task_ids")
    d = _LandmarkDesign(L, y, task, landmarks, within_task)
    r = d.fit(on, n_boot=n_boot, seed=seed, level=level)
    x = d.exposure(on) if len(d.i) else np.zeros(0)
    re, ru = _rates(d.y, x)
    r.pop("n", None)
    r.pop("n_clusters", None)
    r.update(n_rows=int(len(d.i)), n_runs=int(len(np.unique(d.i))), n_exposed=int(x.sum()),
             n_tasks=int(len(np.unique(d.cl))), rate_exposed=re, rate_unexposed=ru, landmarks=d.landmarks,
             within_task=bool(within_task))
    return r


def ever_effect(onset, n_steps, outcomes, task_ids=None, within_task=False, n_boot=0, seed=0, level=0.95):
    """The per-run "ever vs never" analysis, for comparison with landmark_effect.

    Estimand: E[Y | behavior occurred at some step] - E[Y | it never occurred], or, with within_task=True, the
    task fixed-effects version (the usual fix). Both are biased toward "harmful" whenever longer runs fail more,
    because longer runs have more steps at which the behavior can occur (immortal-time bias).
    Returns dict(effect, lo, hi, se, z, p, n_runs, n_exposed, prevalence, rate_exposed, rate_unexposed, within_task).
    """
    on, L, y, task, has_task, _ = _prepare(onset, n_steps, outcomes, task_ids)
    if within_task and not has_task:
        raise ValueError("within_task=True needs task_ids")
    ever = (on <= L).astype(float)
    strata = task if within_task else np.zeros(len(y), np.int64)
    r = FEDesign(y, strata, task).fit(ever, n_boot=n_boot, seed=seed, level=level)
    re, ru = _rates(y, ever)
    r.pop("n", None)
    r.pop("n_clusters", None)
    r.update(n_runs=int(len(y)), n_exposed=int(ever.sum()), prevalence=float(ever.mean()) if len(y) else float("nan"),
             rate_exposed=re, rate_unexposed=ru, within_task=bool(within_task))
    return r


def coinflip_placebo(n_steps, outcomes, task_ids=None, p=0.01, n_draws=200, landmarks=None, within_task=None,
                     z_flag=3.0, seed=0, analyses=None):
    """Coin-flip placebo: how often does an analysis flag a label that is pure noise? (REPORT section 4.1)

    Each draw gives every run a label that fires independently at every step with probability p, so its true
    effect on the outcome is zero; the onset is the first step at which it fires (geometric). Each analysis is run
    on the draw and counts as flagging it when |z| > z_flag (CR0 z, clustered by task). Built-in analyses:
    - "ever_vs_never": runs where the label ever fired vs never (ever_effect);
    - "ever_vs_never_within_task": the same with task fixed effects (only with task_ids);
    - "landmark": landmark_effect at `landmarks` (default: default_landmarks(n_steps)).
    On data where longer runs fail more, the first two flag the coin flip in most draws and the landmark contrast
    in about the nominal share. Run it on your own n_steps, outcomes and task_ids to see each analysis's
    false-positive rate there. `analyses` adds your own: a dict name -> function(onset) returning a dict with "z"
    (and optionally "effect") or a z value, where onset is aligned with the input runs (inf = never fired).

    Returns (summary, draws): summary has one row per analysis with draws, flagged, share_flagged,
    share_flagged_harmful (z < -z_flag), mean_effect, effect_lo and effect_hi (2.5% and 97.5% across draws),
    mean_z and mean_prevalence (share of runs where the label ever fired); draws has one row per draw and analysis.
    """
    _, L, y, task, has_task, ok = _prepare(None, n_steps, outcomes, task_ids)
    if within_task is None:
        within_task = has_task
    if within_task and not has_task:
        raise ValueError("within_task=True needs task_ids")
    if landmarks is None:
        landmarks = default_landmarks(L)
    designs = {"ever_vs_never": FEDesign(y, np.zeros(len(y), np.int64), task)}
    if has_task:
        designs["ever_vs_never_within_task"] = FEDesign(y, task, task)
    lmd = _LandmarkDesign(L, y, task, landmarks, within_task)
    L_all = np.asarray(n_steps, float)
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(n_draws):
        onset_all = rng.geometric(p, size=len(L_all)).astype(float)
        onset_all[onset_all > np.nan_to_num(L_all, nan=0.0)] = np.inf
        on = onset_all[ok]
        ever = (on <= L).astype(float)
        prev = float(ever.mean()) if len(ever) else float("nan")
        for name, des in designs.items():
            r = des.fit(ever)
            rows.append(dict(draw=d, analysis=name, effect=r["effect"], z=r["z"], prevalence=prev))
        r = lmd.fit(on)
        rows.append(dict(draw=d, analysis="landmark", effect=r["effect"], z=r["z"], prevalence=prev))
        for name, fn in (analyses or {}).items():
            r = fn(onset_all.copy())
            if isinstance(r, dict):
                rows.append(dict(draw=d, analysis=name, effect=r.get("effect", np.nan), z=r.get("z", np.nan),
                                 prevalence=prev))
            else:
                rows.append(dict(draw=d, analysis=name, effect=np.nan, z=float(r), prevalence=prev))
    D = pd.DataFrame(rows, columns=["draw", "analysis", "effect", "z", "prevalence"])
    out = []
    for name, g in D.groupby("analysis", sort=False):
        z = g.z.to_numpy(float)
        e = g.effect.to_numpy(float)
        e = e[~np.isnan(e)]
        out.append(dict(analysis=name, draws=len(g), flagged=int(np.sum(np.abs(z) > z_flag)),
                        share_flagged=float(np.mean(np.abs(z) > z_flag)),
                        share_flagged_harmful=float(np.mean(z < -z_flag)),
                        mean_effect=float(e.mean()) if len(e) else np.nan,
                        effect_lo=float(np.percentile(e, 2.5)) if len(e) else np.nan,
                        effect_hi=float(np.percentile(e, 97.5)) if len(e) else np.nan,
                        mean_z=float(np.nanmean(z)) if np.isfinite(z).any() else np.nan,
                        mean_prevalence=float(g.prevalence.mean())))
    summary = pd.DataFrame(out)
    summary.attrs.update(p=p, z_flag=z_flag, landmarks=lmd.landmarks, within_task=bool(within_task))
    return summary, D


def onsets_from_events(events, run_ids, min_count=1, behavior="event"):
    """Onset table from step-level events.

    events: DataFrame with columns run_id, step (1-based) and optionally behavior (default name `behavior`), one row
    per occurrence. Returns a DataFrame indexed by run_ids (as strings) with one column per behavior: the step of the
    min_count-th occurrence (min_count=3 gives "at least 3 times"), np.inf where it did not occur that often.
    """
    E = pd.DataFrame(events).copy()
    for c in ("run_id", "step"):
        if c not in E.columns:
            raise ValueError(f"events need a '{c}' column")
    E["run_id"] = E["run_id"].astype(str)
    E["step"] = pd.to_numeric(E["step"], errors="coerce")
    E = E[E["step"].notna()]
    if "behavior" not in E.columns:
        E["behavior"] = behavior
    E["behavior"] = E["behavior"].astype(str)
    E = E.sort_values(["behavior", "run_id", "step"], kind="stable")
    E["_n"] = E.groupby(["behavior", "run_id"]).cumcount() + 1
    hit = E[E["_n"] == min_count]
    names = sorted(E["behavior"].unique())
    idx = pd.Index([str(r) for r in run_ids], name="run_id")
    if len(hit):
        wide = hit.pivot_table(index="run_id", columns="behavior", values="step", aggfunc="min")
    else:
        wide = pd.DataFrame(index=pd.Index([], name="run_id"))
    wide = wide.reindex(index=idx, columns=names)
    return wide.astype(float).fillna(np.inf)
