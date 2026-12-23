"""Negative-control scan and post-write control extraction."""
import math

import numpy as np
import pandas as pd
import pytest

from hindsight_audit import Step, Trajectory, negative_control_scan, post_write_controls


def _data(n_tasks=400, runs=8, seed=1):
    rng = np.random.default_rng(seed)
    task = np.repeat([f"t{j}" for j in range(n_tasks)], runs)
    base = np.repeat(rng.uniform(0.2, 0.8, n_tasks), runs)
    n = len(task)
    driver = (rng.random(n) < 0.4).astype(float)                     # a real cause: -10 pp
    y = (rng.random(n) < base - 0.10 * driver).astype(float)
    B = pd.DataFrame(dict(
        driver=driver,
        reverse=(rng.random(n) < 0.2 + 0.4 * y).astype(float),       # caused by the outcome: a null that looks causal
        noise=(rng.random(n) < 0.3).astype(float),                   # independent of everything
        rare=(rng.random(n) < 0.005).astype(float)))                 # below the prevalence rule
    return B, task, y


def test_scan_flags_reverse_caused_control_and_reports_false_positive_rate():
    B, task, y = _data()
    T, s = negative_control_scan(B, task, y, controls=["reverse", "noise"], n_boot=300)
    t = T.set_index("behavior")
    assert t.loc["driver", "flagged"] and t.loc["driver", "effect"] < 0
    assert t.loc["reverse", "flagged"] and t.loc["reverse", "rank"] == 1
    assert not t.loc["noise", "flagged"]
    assert not t.loc["rare", "evaluated"] and s["skipped"] == ["rare"]
    assert (s["n_controls"], s["n_controls_flagged"], s["share_controls_flagged"]) == (2, 1, 0.5)
    assert (s["n_others"], s["n_others_flagged"], s["controls_in_top"], s["top"]) == (1, 1, 2, 3)
    assert s["n_runs"] == len(y) and s["n_tasks"] == 400 and s["nominal_rate"] == pytest.approx(0.05)
    # the effect is the within-task (task fixed effects) coefficient
    d = pd.DataFrame(dict(y=y, x=B.driver, task=task))
    dm = d[["y", "x"]] - d.groupby("task")[["y", "x"]].transform("mean")
    assert t.loc["driver", "effect"] == pytest.approx((dm.x * dm.y).sum() / (dm.x ** 2).sum(), abs=1e-12)
    assert t.loc["driver", "lo"] < t.loc["driver", "effect"] < t.loc["driver", "hi"]


def test_scan_options_and_missing_rows():
    B, task, y = _data(n_tasks=100)
    y = y.copy()
    y[:5] = np.nan
    B.loc[5:9, "noise"] = np.nan
    T, s = negative_control_scan(B, task, y, controls=["noise"], z_flag=3.0, n_boot=0,
                                 strata=[f"{a}|{i % 2}" for i, a in enumerate(task)])
    assert s["n_runs"] == len(y) - 10 and s["rule"] == "|z| > 3"
    assert s["nominal_rate"] == pytest.approx(math.erfc(3 / math.sqrt(2)))
    assert set(T.columns) >= {"behavior", "control", "evaluated", "prevalence", "effect", "lo", "hi", "z", "flagged",
                              "rank"}
    with pytest.raises(ValueError):
        negative_control_scan(B, task, y, controls=["not_there"])


def test_post_write_controls():
    edit = lambda s: s.action.startswith("edit")
    runs = [
        Trajectory("a", "t", [Step("read x", "1"), Step("edit x", ""), Step("run_tests", "ok"),
                              Step("read x", "2", thought="The bug is now fixed.")], 1.0),
        Trajectory("b", "t", [Step("edit x", ""), Step("edit y", "")], 0.0, meta={"final_text": "Successfully fixed it."}),
        Trajectory("c", "t", [Step("read x", "1")], 0.0),
        Trajectory("d", "t", [Step("edit x", ""), Step("ls", ""), Step("ls", ""), Step("ls", "")], 0.0),
    ]
    P = post_write_controls(runs, edit)
    assert P.loc["a"].tolist() == [2, 1, 0, 1]
    assert P.loc["b"].tolist() == [0, 0, 0, 1]
    assert P.loc["c"].isna().all()                                    # no potential write: undefined
    assert P.loc["d"].tolist() == [3, 1, 1, 0]
