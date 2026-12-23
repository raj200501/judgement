"""Landmark estimator, ever-vs-never baseline and the coin-flip placebo."""
import numpy as np
import pandas as pd
import pytest

from hindsight_audit import coinflip_placebo, default_landmarks, ever_effect, landmark_effect, onsets_from_events
from hindsight_audit.synthetic import simulate_runs


def _world(n_tasks=200, seed=1):
    runs = simulate_runs(n_tasks=n_tasks, seed=seed)
    L = np.array([len(r.steps) for r in runs], float)
    y = np.array([r.outcome for r in runs])
    task = np.array([r.group for r in runs])
    repro = np.array([2.0 if r.steps[1].action == "write_repro_script" else np.inf for r in runs])
    return L, y, task, repro


def _fe_coef(y, x, strata):
    """Coefficient of x in OLS of y on x and stratum dummies."""
    D = pd.get_dummies(pd.Series(strata).astype(str)).to_numpy(float)
    return np.linalg.lstsq(np.column_stack([x, D]), y, rcond=None)[0][0]


def test_single_landmark_is_a_difference_in_means_with_cluster_se():
    rng = np.random.default_rng(0)
    n = 400
    L = rng.integers(2, 30, n).astype(float)
    y = rng.integers(0, 2, n).astype(float)
    onset = np.where(rng.random(n) < 0.5, rng.integers(1, 30, n), np.inf)
    task = rng.integers(0, 60, n)
    r = landmark_effect(onset, L, y, task, landmarks=8, within_task=False, n_boot=0)
    risk = L >= 8
    x = (onset <= 7)[risk].astype(float)
    yy, cl = y[risk], task[risk]
    assert r["effect"] == pytest.approx(yy[x == 1].mean() - yy[x == 0].mean(), abs=1e-12)
    assert (r["n_rows"], r["n_exposed"], r["landmarks"]) == (risk.sum(), x.sum(), [8])
    # CR0 standard error clustered by task
    xt, yt = x - x.mean(), yy - yy.mean()
    e = yt - r["effect"] * xt
    meat = sum(np.sum((xt * e)[cl == c]) ** 2 for c in np.unique(cl))
    assert r["se"] == pytest.approx(np.sqrt(meat) / np.sum(xt ** 2), rel=1e-10)
    assert (r["lo"], r["hi"]) == pytest.approx((r["effect"] - 1.959964 * r["se"], r["effect"] + 1.959964 * r["se"]),
                                               abs=1e-5)


def test_stacked_landmarks_within_task_match_dummy_regression():
    rng = np.random.default_rng(1)
    n = 300
    L = rng.integers(2, 25, n).astype(float)
    y = rng.integers(0, 2, n).astype(float)
    onset = np.where(rng.random(n) < 0.6, rng.integers(1, 25, n), np.inf)
    task = rng.integers(0, 40, n)
    r = landmark_effect(onset, L, y, task, landmarks=[5, 10], n_boot=200, seed=3)
    rows = [(i, t) for t in (5, 10) for i in range(n) if L[i] >= t]
    i, t = np.array(rows).T
    x = (onset[i] <= t - 1).astype(float)
    strata = [f"{task[a]}-{b}" for a, b in zip(i, t)]
    assert r["within_task"] and r["effect"] == pytest.approx(_fe_coef(y[i], x, strata), abs=1e-10)
    assert r["lo"] < r["effect"] < r["hi"] and r["n_runs"] == len(set(i))


def test_ever_effect_and_inputs():
    y = np.array([1, 0, 1, 0, 1, np.nan])
    onset = np.array([1, 2, np.inf, np.nan, 9, 1])
    L = np.array([3, 3, 3, 3, 5, 3])                       # onset 9 > length 5: never occurred
    r = ever_effect(onset, L, y)
    assert r["effect"] == pytest.approx(1 / 2 - 2 / 3) and (r["n_runs"], r["n_exposed"]) == (5, 2)
    with pytest.raises(ValueError):
        landmark_effect(onset, L, y, landmarks=[1])
    with pytest.raises(ValueError):
        ever_effect(onset, L, y, within_task=True)
    assert default_landmarks(np.arange(1, 41)) == [5, 10, 15, 20, 25, 30]
    assert default_landmarks([3, 3, 4]) == [3]


def test_landmark_recovers_a_planted_early_effect():
    L, y, task, repro = _world()
    # every run reaches step 3, so the landmark at 3 is the randomized comparison itself
    r = landmark_effect(repro, L, y, task, landmarks=[3], n_boot=500)
    assert r["n_runs"] == len(y) and r["hi"] < 0 and -0.25 < r["effect"] < -0.05
    later = landmark_effect(repro, L, y, task, landmarks=default_landmarks(L), n_boot=500)
    assert later["hi"] < 0                                 # still detected among the runs reaching later landmarks


def test_coinflip_placebo_flags_naive_not_landmark():
    L, y, task, _ = _world()
    assert np.corrcoef(L, y)[0, 1] < -0.3                  # the planted length-outcome link
    summ, draws = coinflip_placebo(L, y, task, p=0.02, n_draws=40, seed=0,
                                   analyses={"custom_ever": lambda on: ever_effect(on, L, y, task)})
    s = summ.set_index("analysis")
    assert s.loc["ever_vs_never", "share_flagged"] >= 0.9
    assert s.loc["ever_vs_never", "mean_effect"] < -0.05
    assert s.loc["ever_vs_never_within_task", "share_flagged"] >= 0.5
    assert s.loc["landmark", "share_flagged"] <= 0.1
    assert abs(s.loc["landmark", "mean_effect"]) < 0.02
    # a custom analysis sees the same draws, aligned with the input runs
    d = draws.pivot(index="draw", columns="analysis", values="z")
    assert np.allclose(d["custom_ever"], d["ever_vs_never"])
    assert len(draws) == 40 * 4 and summ.attrs["landmarks"] == default_landmarks(L)


def test_onsets_from_events():
    ev = pd.DataFrame(dict(run_id=["a", "a", "a", "b", 7], step=[3, 1, 5, 2, 4]))
    one = onsets_from_events(ev, ["a", "b", "c", 7])
    assert one["event"].tolist() == [1, 2, np.inf, 4]
    two = onsets_from_events(ev.assign(behavior=["x", "x", "y", "x", "x"]), ["a", "b"], min_count=2)
    assert list(two.columns) == ["x", "y"] and two.loc["a"].tolist() == [3, np.inf] and two.loc["b", "x"] == np.inf
