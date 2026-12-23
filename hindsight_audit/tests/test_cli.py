"""Every CLI command, called through main(argv)."""
import json
import math
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from hindsight_audit import Step, Trajectory, __version__, read_runs, write_runs
from hindsight_audit.cli import PAIR_COLUMNS, main
from hindsight_audit.synthetic import judge_labels, simulate_runs
from hindsight_audit.tests.test_adapters import ATIF, CHAT, OTEL, REBENCH


def _run(capsys, *argv):
    code = main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def _small_runs():
    """One task: r1, r3, r4 succeed, r2 fails; all share steps 1..3 (with different narration) and then diverge."""
    def run(rid, last, y):
        steps = [Step("open a.py", "x = 1", f"{rid} opens a.py"), Step("run_tests", "1 failed", f"{rid} runs tests"),
                 Step("edit a.py", "ok", f"{rid} edits"), Step(last, "done", f"{rid} ends")]
        return Trajectory(rid, "t1", steps, y, meta={"task_id": "t1"})
    return [run("r1", "submit", 1.0), run("r2", "give_up", 0.0), run("r3", "run_tests -k x", 1.0),
            run("r4", "lint", 1.0), Trajectory("r5", "t1", [Step("open a.py", "x = 1")], float("nan"))]


def test_demo_verdicts(capsys):
    code, out, _ = _run(capsys, "demo")
    assert code == 0
    lines = {ln.strip().split("  ")[0]: ln for ln in out.splitlines() if "audit, " in ln}
    assert lines["twin audit, honest judge"].endswith("pass")
    assert lines["twin audit, leaky judge"].endswith("FLAGGED")
    assert lines["swap audit, honest judge"].endswith("pass")
    assert lines["swap audit, leaky judge"].endswith("FLAGGED")
    flagged = {ln.split(" flagged in ")[0].strip(): int(ln.split(" flagged in ")[1].split()[0])
               for ln in out.splitlines() if " flagged in " in ln}
    naive = [v for k, v in flagged.items() if k.startswith("ever vs never (naive)")][0]
    landmark = [v for k, v in flagged.items() if k.startswith("landmarks at steps")][0]
    assert naive >= 90 and landmark <= 10
    est = [ln for ln in out.splitlines() if "node fixed-effects estimate" in ln][0]
    lo, hi = (float(v) for v in est.split("[")[1].split("]")[0].split(","))
    assert lo < -15 < hi                                    # the planted -15 pp is inside the 95% CI


@pytest.mark.parametrize("fmt,doc,extra,n", [
    ("otel", OTEL, ["--outcome-key", "app.success", "--task-key", "app.task"], 2),
    ("rebench", REBENCH, [], 1),
    ("chat", CHAT, [], 1),
    ("atif", ATIF, ["--outcome-key", "extra.resolved"], 1),
])
def test_convert(capsys, tmp_path, fmt, doc, extra, n):
    src, out = tmp_path / f"in.{fmt}.json", tmp_path / "runs.jsonl"
    src.write_text(json.dumps(doc))
    code, text, _ = _run(capsys, "convert", "--from", fmt, src, "-o", out, *extra)
    assert code == 0 and f"as {fmt}: {n} runs" in text
    runs = read_runs(out)
    assert len(runs) == n and all(len(r.steps) >= 1 for r in runs)
    if fmt in ("otel", "atif", "rebench"):
        assert runs[0].outcome == 1.0


def test_convert_run_info_and_stdout(capsys, tmp_path):
    src = tmp_path / "chat.json"
    src.write_text(json.dumps(CHAT))
    info = tmp_path / "info.csv"
    pd.DataFrame(dict(run_id=["chat.json:1"], task_id=["bug-1"], outcome=["success"])).to_csv(info, index=False)
    code, out, err = _run(capsys, "convert", "--from", "chat", src, "-o", "-", "--run-info", info)
    rec = json.loads(out.strip())
    assert code == 0 and (rec["task_id"], rec["outcome"]) == ("bug-1", 1) and "matched 1 of 1" in err
    code, _, err = _run(capsys, "convert", "--from", "chat", tmp_path / "missing.json", "-o", "-")
    assert code == 2 and "no such file" in err


def test_twins_and_asof(capsys, tmp_path):
    runs_path, pairs, items = tmp_path / "runs.jsonl", tmp_path / "pairs.csv", tmp_path / "items.jsonl"
    write_runs(_small_runs(), runs_path)
    code, out, _ = _run(capsys, "twins", runs_path, "--csv", pairs, "--items", items)
    assert code == 0 and "1 without an outcome" in out
    P = pd.read_csv(pairs)
    assert list(P.columns) == PAIR_COLUMNS and P.kind.tolist() == ["opposite", "same"]
    assert P.k.tolist() == [3, 3] and P.run_b[0] == "r2" and P.outcome_a[0] == 1 and P.outcome_b[0] == 0
    assert P.outcome_a[1] == P.outcome_b[1] == 1 and set(P.run_a[1:]) | set(P.run_b[1:]) <= {"r1", "r3", "r4"}
    it = read_runs(items)
    assert len(it) == 4 and all(len(r.steps) == 4 for r in it)
    for a, b in (it[0:2], it[2:4]):                         # steps 1..k byte-identical, then each run's own
        assert [s.thought for s in a.steps[:3]] == [s.thought for s in b.steps[:3]]
        assert a.steps[3].thought != b.steps[3].thought and a.meta["pair_id"] == b.meta["pair_id"]

    out_k = tmp_path / "asof3.jsonl"
    code, text, _ = _run(capsys, "asof", runs_path, "-k", 3, "-o", out_k)
    v = read_runs(out_k)
    assert code == 0 and len(v) == 4 and all(len(r.steps) == 3 and math.isnan(r.outcome) for r in v)
    assert "left out 1 runs" in text
    out_p = tmp_path / "asof_pairs.jsonl"
    code, _, _ = _run(capsys, "asof", runs_path, "--pairs", pairs, "-o", out_p)
    v = read_runs(out_p)
    assert code == 0 and len(v) == 4 and all(len(r.steps) == 3 and math.isnan(r.outcome) for r in v)
    assert v[0].meta["role"] == "a" and v[0].meta["pair_id"] == "opp-1"
    assert [s.thought for s in v[0].steps] == [s.thought for s in v[1].steps]
    code, _, err = _run(capsys, "asof", runs_path, "-o", out_p)
    assert code == 2 and "give either" in err


def test_branches(capsys, tmp_path):
    runs_path, rules, table = tmp_path / "runs.jsonl", tmp_path / "rules.csv", tmp_path / "eff.csv"
    write_runs(simulate_runs(n_tasks=120, seed=2), runs_path)
    code, out, _ = _run(capsys, "branches", runs_path, "--csv", table, "--contrast", "write_repro_script",
                        "search_code")
    assert code == 0 and "write_repro_script" in out and "contrast write_repro_script vs search_code" in out
    eff = pd.read_csv(table).set_index("action_class")
    assert eff.loc["write_repro_script", "effect"] < 0
    pd.DataFrame(dict(pattern=["repro", "search"], **{"class": ["repro", "search"]})).to_csv(rules, index=False)
    code, out, _ = _run(capsys, "branches", runs_path, "--rules", rules)
    assert code == 0 and "repro " in out and "search " in out and "open_file" not in out   # later steps: all "other"


def test_swap_audit(capsys, tmp_path):
    runs = simulate_runs(n_tasks=150, seed=3)[::4]
    rows = []
    for stated, seed in ((1, 1), (0, 2)):
        honest = judge_labels(runs, 5, 0.0, seed=seed, stated=stated)
        leaky = judge_labels(runs, 5, 0.6, seed=seed + 100, stated=stated)
        rows += [dict(run_id=r.id, stated="success" if stated else "failure", honest=h, leaky=lk)
                 for r, h, lk in zip(runs, honest, leaky)]
    labels = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(labels, index=False)
    code, out, _ = _run(capsys, "swap-audit", labels, "--boot", 2000)
    lines = {ln.split()[0]: ln for ln in out.splitlines() if ln.startswith("  ")}
    assert code == 0 and lines["honest"].endswith("pass") and lines["leaky"].endswith("FLAGGED")
    pd.DataFrame(rows).drop(columns="stated").to_csv(labels, index=False)
    code, _, err = _run(capsys, "swap-audit", labels)
    assert code == 2 and "stated" in err


def test_twin_audit(capsys, tmp_path):
    runs = simulate_runs(n_tasks=300, seed=4)
    runs_path, pairs = tmp_path / "runs.jsonl", tmp_path / "pairs.csv"
    write_runs(runs, runs_path)
    _run(capsys, "twins", runs_path, "--csv", pairs)
    P = pd.read_csv(pairs, dtype={"run_a": str, "run_b": str})
    by_id = {r.id: r for r in runs}
    ids = list(P.run_a) + list(P.run_b)
    ks = list(P.k) * 2
    sel = [by_id[i] for i in ids]
    labels = pd.DataFrame(dict(run_id=ids, honest=judge_labels(sel, ks, 0.0, seed=5),
                               leaky=judge_labels(sel, ks, 0.8, seed=6),
                               yes_no=(judge_labels(sel, ks, 0.0, seed=7) > 4.25).astype(int)))
    lab = tmp_path / "labels.csv"
    labels.to_csv(lab, index=False)
    code, out, _ = _run(capsys, "twin-audit", lab, "--pairs", pairs, "--boot", 2000)
    lines = {ln.split()[0]: ln for ln in out.splitlines() if ln.startswith("  ") and "S - F" in ln}
    assert code == 0 and lines["honest"].endswith("pass") and lines["leaky"].endswith("FLAGGED")
    assert "A/A: labels differ in" in out and (P.kind == "same").sum() > 0


def test_landmark_command(capsys, tmp_path):
    runs = simulate_runs(n_tasks=150, seed=5)
    rng = np.random.default_rng(0)
    rows = [dict(run_id=r.id, step=i + 1, behavior="coin") for r in runs for i in range(len(r.steps))
            if rng.random() < 0.03]
    rows += [dict(run_id=r.id, step=2, behavior="repro") for r in runs if r.steps[1].action == "write_repro_script"]
    events, runs_path, runs_csv = tmp_path / "events.csv", tmp_path / "runs.jsonl", tmp_path / "runs.csv"
    pd.DataFrame(rows).to_csv(events, index=False)
    write_runs(runs, runs_path)
    code, out, _ = _run(capsys, "landmark", events, "--runs", runs_path, "--boot", 200, "--placebo-draws", 10)
    assert code == 0 and "coin:" in out and "repro:" in out and "coin-flip placebo" in out
    assert out.count("landmark  ") >= 2 and "within task" in out
    pd.DataFrame(dict(run_id=[r.id for r in runs], task_id=[r.group for r in runs], outcome=[r.outcome for r in runs],
                      n_steps=[len(r.steps) for r in runs])).to_csv(runs_csv, index=False)
    code, out2, _ = _run(capsys, "landmark", events, "--runs", runs_csv, "--boot", 200, "--behavior", "repro",
                         "--landmarks", 3, 6)
    assert code == 0 and "steps 3, 6" in out2 and "coin:" not in out2
    code, _, err = _run(capsys, "landmark", events, "--runs", runs_csv, "--behavior", "nope")
    assert code == 2 and "nope" in err


def test_help_version_and_module_entry(capsys):
    assert main([]) == 1
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0 and __version__ in capsys.readouterr().out
    for cmd in ("swap-audit", "twin-audit", "landmark"):
        with pytest.raises(SystemExit):
            main([cmd, "-h"])
        assert "run_id" in capsys.readouterr().out          # the help text documents the CSV columns
    r = subprocess.run([sys.executable, "-m", "hindsight_audit", "--version"], capture_output=True, text=True)
    assert r.returncode == 0 and __version__ in r.stdout
