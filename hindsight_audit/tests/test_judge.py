"""audit_judge: the outcome-swap audit around a judge function, and the table it shares with `swap-audit`."""
import math
import random
import re
import zlib

import numpy as np
import pandas as pd
import pytest

from hindsight_audit import Step, Trajectory, asof_view, audit_judge, paired_effect, render_text, swap_audit_table
from hindsight_audit.cli import main
from hindsight_audit.swap import STATEMENTS, format_swap_table
from hindsight_audit.synthetic import simulate_runs

K = 5
STEP = re.compile(r"^### Step (\d+)\n(.*?)(?=^### Step |^## |\Z)", re.S | re.M)


def _runs():
    return simulate_runs(n_tasks=60, seed=3)[::4]          # 120 runs of 60 tasks


def make_judge(leak=0.0, fact_leak=0.0, calls=None):
    """A simulated judge of steps 1..K: quality 4 + 0.5 if search_code is among them + leak if told the run
    succeeded + noise; on_track from quality; searched, a factual tag, is exact unless fact_leak moves it. The noise
    is a function of the item text, so a run's two items get independent draws and every call is reproducible."""
    def judge(text):
        if calls is not None:
            calls.append(text)
        rnd = random.Random(zlib.crc32(text.encode("utf-8")))
        phase1 = "\n".join(body for num, body in STEP.findall(text) if int(num) <= K)
        searched = "search_code" in phase1
        told = "Result: SUCCEEDED" in text
        q = 4 + 0.5 * searched + leak * told + 2.0 * (rnd.random() + rnd.random() + rnd.random() - 1.5)
        tag = searched if not (told and rnd.random() < fact_leak) else True
        return {"quality": q, "on_track": "yes" if q > 4.5 else "no", "searched": "yes" if tag else "no",
                "why": "free text is skipped"}
    return judge


def test_leaky_judge_is_flagged_and_honest_judge_is_not():
    runs = _runs()
    calls = []
    with pytest.warns(UserWarning, match="why skipped"):
        leaky = audit_judge(runs, make_judge(leak=0.8, calls=calls), k=K, factual=["searched"], n_boot=2000)
    # one item per call: every run twice, the verdict stated once each way, nothing else differs
    assert len(calls) == 2 * len(runs) == len(leaky.labels)
    assert all((STATEMENTS[1] in t) != (STATEMENTS[0] in t) for t in calls)
    assert leaky.labels.groupby("run_id").stated.apply(lambda s: sorted(s) == [0, 1]).all()
    t = leaky.table.set_index("label")
    assert list(t.index) == ["quality", "on_track", "searched"] and t.n.eq(len(runs)).all()
    assert t.loc["quality", "verdict"] == "FLAGGED" and t.loc["quality", "lo"] > 0
    assert "quality" in leaky.flagged and "searched" not in leaky.flagged
    assert t.loc["searched", "S"] == 0 and t.loc["searched", "equivalent"] is True     # factual tag held
    with pytest.warns(UserWarning):
        honest = audit_judge(runs, make_judge(leak=0.0), k=K, factual=["searched"], n_boot=2000)
    h = honest.table.set_index("label")
    assert honest.flagged == [] and (h.verdict == "pass").all()
    assert h.loc["quality", "lo"] < 0 < h.loc["quality", "hi"]
    text = str(leaky)
    assert "quality" in text and "FLAGGED" in text and "within the margin" in text


def test_table_is_the_one_swap_audit_prints(capsys, tmp_path):
    """audit.labels saved as a CSV, with or without the key, give swap-audit the same table, line for line."""
    audit = audit_judge(_runs(), make_judge(leak=0.8), k=K, labels=["quality", "on_track", "searched"],
                        factual=["searched"])
    expected = format_swap_table(audit.table)
    direct = tmp_path / "labels.csv"
    audit.labels.to_csv(direct, index=False)
    assert main(["swap-audit", str(direct), "--factual", "searched"]) == 0
    assert capsys.readouterr().out.strip() == expected
    keyed, key = tmp_path / "keyed.csv", tmp_path / "key.csv"
    audit.labels.drop(columns=["run_id", "stated"]).to_csv(keyed, index=False)
    audit.labels[["item_id", "run_id", "stated"]].to_csv(key, index=False)
    assert main(["swap-audit", str(keyed), "--key", str(key), "--factual", "searched"]) == 0
    assert capsys.readouterr().out.strip() == expected


def test_equivalence_test_for_factual_labels():
    runs = _runs()
    with pytest.warns(UserWarning):
        moved = audit_judge(runs, make_judge(fact_leak=0.3), k=K, factual=["searched", "on_track"], n_boot=2000)
    t = moved.table.set_index("label")
    assert t.loc["searched", "S"] > 0.05 and t.loc["searched", "equivalent"] is False
    assert t.loc["searched", "lo"] <= t.loc["searched", "lo90"] <= t.loc["searched", "hi90"] <= t.loc["searched", "hi"]
    assert t.loc["quality", "equivalent"] is None and math.isnan(t.loc["quality", "lo90"])
    assert "not shown" in str(moved)
    # paired_effect: the 90% CI comes from the same draws; without a margin the result is unchanged
    d = np.random.default_rng(0).normal(0.01, 0.05, 200)
    plain, tost = paired_effect(d), paired_effect(d, margin=0.05)
    assert set(plain) == {"est", "lo", "hi", "p", "n", "n_changed"} and all(plain[k] == tost[k] for k in plain)
    assert tost["lo"] < tost["lo90"] < tost["hi90"] < tost["hi"] and tost["equivalent"] is True
    assert paired_effect([0.1, 0.2], margin=0.05)["equivalent"] is False


def test_window_and_asof_rendering():
    runs = _runs()
    calls = []
    with pytest.warns(UserWarning):
        audit = audit_judge(runs, make_judge(calls=calls), k=K, asof=True, n_boot=500)
    longer = [r for r in runs if len(r.steps) > K]
    assert len(calls) == 2 * len(runs) + len(longer)
    assert list(audit.asof.run_id) == [str(r.id) for r in longer] and len(audit.labels) == 2 * len(runs)
    views = [t for t in calls if "This item shows only" in t]
    assert len(views) == len(longer)
    assert all("Evaluation result" not in t and "### Step 6" not in t and "### Step 5" in t for t in views)
    full = [t for t in calls if "Evaluation result" in t]
    window = rf"Phase 1 is steps 1-{K}; (Phase 2 is step {K + 1}\.|Phase 2 is steps {K + 1}-\d+\.|the run ended)"
    assert len(full) == 2 * len(runs) and all(re.search(window, t) for t in full)
    # render_text without k is unchanged; with k it names the window
    r = runs[0]
    assert "Phase 1" not in render_text(r) and render_text(r, k=3).count("Phase 1 is steps 1-3;") == 1
    assert "shows only steps 1-3" in render_text(asof_view(r, 3), k=3)


def test_task_text_and_short_asof_views():
    """The task is shown as the agent was given it (meta["task_text"], kept in swap items and as-of views), else by
    its id; an as-of view of a run that stopped before step k says that the run ended there."""
    from hindsight_audit import swap_items
    task = "System prompt.\n\nFix the bug in a.py"
    r = Trajectory("r1", "t1", [Step("ls", "a.py", "look"), Step("cat a.py", "x = 1")], 1.0,
                   meta={"task_id": "t1", "task_text": task, "final_text": "done"})
    assert render_text(r).startswith(f"## Task\n{task}\n\n## The run (2 steps)")
    assert render_text(r, max_field=10).startswith("## Task\nSyste [... 25 characters cut ...]  a.py\n")
    assert render_text(Trajectory("r2", "t9", [Step("ls")], 1.0, meta={"task_id": "t9"})).startswith("## Task\nt9\n")
    items, _ = swap_items([r])
    assert all(it.meta["task_text"] == task for it in items)
    short = asof_view(r, 5)
    assert short.meta == {"task_id": "t1", "task_text": task, "asof_k": 5}
    assert "The run ended at step 2; its outcome is not shown." in render_text(short, k=5)
    assert "shows only steps 1-2" in render_text(asof_view(r, 2), k=2)


def test_workers_and_errors():
    runs = _runs()[:40]
    judge = make_judge(leak=0.5)
    with pytest.warns(UserWarning):
        one = audit_judge(runs, judge, k=K, n_boot=500)
    with pytest.warns(UserWarning):
        many = audit_judge(runs, judge, k=K, n_boot=500, workers=4)
    pd.testing.assert_frame_equal(one.table, many.table)
    pd.testing.assert_frame_equal(one.labels, many.labels)

    def flaky(text):
        if zlib.crc32(text.encode()) % 7 == 0:
            raise RuntimeError("judge API timed out")
        return judge(text)
    with pytest.warns(UserWarning, match="failed on"):
        skipped = audit_judge(runs, flaky, k=K, labels=["quality"], errors="skip", n_boot=500)
    missing = skipped.labels.quality.isna()
    assert 0 < missing.sum() < len(missing) and skipped.table.n[0] < len(runs)
    with pytest.raises(RuntimeError, match="timed out"):
        audit_judge(runs, flaky, k=K, labels=["quality"], workers=3)


def test_input_errors_come_before_any_judge_call(tmp_path):
    runs = _runs()[:10]
    calls = []
    judge = make_judge(calls=calls)
    for kw, err in ((dict(judge="not a function"), TypeError), (dict(asof=True), ValueError),
                    (dict(labels=["quality"], factual=["searched"]), ValueError), (dict(k=0), ValueError),
                    (dict(labels=["stated"]), ValueError), (dict(errors="ignore"), ValueError)):
        args = dict(judge=judge, k=None if kw.get("asof") else K)
        args.update(kw)
        with pytest.raises(err):
            audit_judge(runs, **args)
    with pytest.raises(ValueError, match="more than once"):
        audit_judge(runs + runs[:1], judge, k=K)
    assert calls == []
    with pytest.raises(TypeError, match="dict"):
        audit_judge(runs, lambda text: 5, k=K)
    # a path to a runs file works as well as a list of runs
    from hindsight_audit import write_runs
    path = tmp_path / "runs.jsonl"
    write_runs(runs, path)
    with pytest.warns(UserWarning):
        assert len(audit_judge(str(path), judge, k=K, n_boot=200).labels) == 2 * len(runs)


def test_swap_audit_table_from_plain_rows():
    rows = [dict(run_id=r, stated=s, score=v, tag=t) for r, s, v, t in
            [("a", "success", 5, "yes"), ("a", "failure", 4, "yes"), ("b", 1, 6, "no"), ("b", 0, 6, "no"),
             ("c", True, 3, True), ("c", False, 1, True), ("d", 1, 2, "no")]]
    t = swap_audit_table(rows, factual=["tag"], n_boot=200).set_index("label")
    assert t.loc["score", "n"] == 3 and t.loc["score", "S"] == pytest.approx(1.0)
    # three unchanged yes/no runs do not show equivalence: an exact bound only excludes shifts above 0.63
    assert t.loc["tag", "S"] == 0 and t.loc["tag", "n_changed"] == 0 and t.loc["tag", "equivalent"] is False
    assert t.loc["tag", "exact_bound"] == pytest.approx(1 - 0.05 ** (1 / 3))
    few = swap_audit_table(rows[:2], n_boot=200)
    assert (few.verdict == "n/a (fewer than 3)").all() and few.n.eq(1).all()
    with pytest.raises(ValueError, match="stated"):
        swap_audit_table([dict(run_id="a", score=1)])
    with pytest.raises(ValueError, match="factual"):
        swap_audit_table(rows, factual=["nope"])
    assert Trajectory("x", "g", [Step("a")], 1.0).steps[0].key() == ("a", "")
