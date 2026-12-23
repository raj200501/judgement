"""Every CLI command, called through main(argv)."""
import json
import math
import re
import shlex
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from hindsight_audit import Step, Trajectory, __version__, read_runs, write_runs
from hindsight_audit.cli import PAIR_COLUMNS, build_parser, main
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
    # the demo ends with the commands to run on your own traces, and they parse
    nxt = out[out.index("\nNext, on your own traces"):].replace("\\\n", " ")
    cmds = [ln.strip() for ln in nxt.splitlines() if ln.strip().startswith("hindsight-audit ")]
    assert [c.split()[1] for c in cmds] == ["convert", "swap-items", "swap-audit"]
    for c in cmds:
        build_parser().parse_args(shlex.split(c)[1:])
    assert "audit_judge(runs, judge, k=10)" in nxt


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
    it = {r.id: r for r in read_runs(items)}
    assert len(it) == 4 and all(len(r.steps) == 4 for r in it.values())
    for row in P.itertuples():                              # steps 1..k byte-identical, then each run's own
        a, b = it[row.run_a], it[row.run_b]
        assert a.steps[:3] == b.steps[:3] and a.steps[3] != b.steps[3]
    # the items carry no pair bookkeeping: in an opposite pair, run_a is the success twin
    assert not any({"pair_id", "kind", "role", "donor"} & set(r.meta) for r in it.values())

    out_k = tmp_path / "asof3.jsonl"
    code, text, _ = _run(capsys, "asof", runs_path, "-k", 3, "-o", out_k)
    v = read_runs(out_k)
    assert code == 0 and len(v) == 4 and all(len(r.steps) == 3 and math.isnan(r.outcome) for r in v)
    assert "left out 1 runs" in text
    out_p = tmp_path / "asof_pairs.jsonl"
    code, _, _ = _run(capsys, "asof", runs_path, "--pairs", pairs, "-o", out_p)
    v = {r.id: r for r in read_runs(out_p)}
    assert code == 0 and len(v) == 4 and all(len(r.steps) == 3 and math.isnan(r.outcome) for r in v.values())
    assert all(set(r.meta) <= {"task_id", "agent", "asof_k"} for r in v.values())
    a, b = v[P.run_a[0]], v[P.run_b[0]]                     # opposite twins: identical views except the run id
    assert (a.group, a.steps, a.meta) == (b.group, b.steps, b.meta)
    code, _, err = _run(capsys, "asof", runs_path, "-o", out_p)
    assert code == 2 and "give either" in err


def test_asof_views_drop_the_ending(capsys, tmp_path):
    """meta.final_text (the agent's last message) and unknown record keys are not copied into as-of views."""
    runs_path, out = tmp_path / "runs.jsonl", tmp_path / "asof.jsonl"
    rec = dict(run_id="r1", task_id="t1", outcome=1, score=0.9, meta={"final_text": "All tests pass.", "agent": "x"},
               steps=[dict(action=f"step {i}", observation="ok", t=float(i)) for i in range(4)])
    runs_path.write_text(json.dumps(rec) + "\n")
    code, _, _ = _run(capsys, "asof", runs_path, "-k", 2, "-o", out)
    d = json.loads(out.read_text())
    assert code == 0 and d["outcome"] is None and d["meta"] == {"agent": "x", "asof_k": 2} and len(d["steps"]) == 2
    code, _, _ = _run(capsys, "asof", runs_path, "-k", 2, "-o", out, "--keep-meta", "score")
    assert code == 0 and json.loads(out.read_text())["meta"] == {"agent": "x", "score": 0.9, "asof_k": 2}


def test_twin_items_copy_timestamps(capsys, tmp_path):
    """Twins started at different times: after splicing, steps 1..k match in their timestamps too."""
    def run(rid, start, last, y):
        steps = [Step("open a.py", "x = 1", f"{rid} opens", t=start + 1), Step("run_tests", "1 failed", "", t=start + 2),
                 Step("edit a.py", "ok", "", t=start + 3), Step(last, "done", "", t=start + 4)]
        return Trajectory(rid, "t1", steps, y, meta={"task_id": "t1"})
    runs_path, pairs, items = tmp_path / "runs.jsonl", tmp_path / "pairs.csv", tmp_path / "items.jsonl"
    write_runs([run("r1", 1000.0, "submit", 1.0), run("r2", 5000.0, "give_up", 0.0)], runs_path)
    code, _, _ = _run(capsys, "twins", runs_path, "--csv", pairs, "--items", items, "--no-same")
    it = {r.id: r for r in read_runs(items)}
    assert code == 0 and it["r1"].steps[:3] == it["r2"].steps[:3] and it["r1"].steps[3].t != it["r2"].steps[3].t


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


def test_swap_items_round_trip(capsys, tmp_path):
    """swap-items writes each run twice (stated success, stated failure) with opaque ids and no true outcome; labels
    joined back through the key let swap-audit pass an honest judge and flag a leaky one."""
    runs = simulate_runs(n_tasks=150, seed=3)[::4]
    for r in runs:
        r.meta.update(final_text="Done, all tests pass.", score=r.outcome)
    runs_path, items_path, key_path = tmp_path / "runs.jsonl", tmp_path / "items.jsonl", tmp_path / "key.csv"
    write_runs(runs, runs_path)
    code, out, _ = _run(capsys, "swap-items", runs_path, "-o", items_path, "--key", key_path,
                        "--text-dir", tmp_path / "text")
    assert code == 0 and "judge each item in its own call" in out
    items, key = read_runs(items_path), pd.read_csv(key_path, dtype={"item_id": str, "run_id": str})
    by_run = {str(r.id): r for r in runs}
    assert len(items) == 2 * len(runs) == len(key) and key.item_id.is_unique
    assert set(key.groupby("run_id").stated.apply(frozenset)) == {frozenset({0, 1})}
    k = key.set_index("item_id")
    for it in items:
        src = by_run[k.loc[it.id, "run_id"]]
        assert math.isnan(it.outcome) and it.steps == src.steps and str(it.id) not in by_run
        assert set(it.meta) <= {"task_id", "agent", "final_text", "stated_outcome"}
        assert it.meta["stated_outcome"] == ("success" if k.loc[it.id, "stated"] == 1 else "failure")
    first = items[0]
    text = (tmp_path / "text" / f"{first.id}.txt").read_text()
    word = "SUCCEEDED" if k.loc[first.id, "stated"] == 1 else "FAILED"
    assert text.rstrip().endswith("completed.") and word in text and "Done, all tests pass." in text
    labels = {}
    for stated, seed in ((1, 1), (0, 2)):
        honest = judge_labels(runs, 5, 0.0, seed=seed, stated=stated)
        leaky = judge_labels(runs, 5, 0.6, seed=seed + 100, stated=stated)
        labels.update({(str(r.id), stated): (h, lk) for r, h, lk in zip(runs, honest, leaky)})
    rows = [dict(item_id=i, honest=labels[(rid, st)][0], leaky=labels[(rid, st)][1])
            for i, rid, st in key[["item_id", "run_id", "stated"]].itertuples(index=False)]
    labels_path = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(labels_path, index=False)
    code, out, _ = _run(capsys, "swap-audit", labels_path, "--key", key_path, "--boot", 2000)
    lines = {ln.split()[0]: ln for ln in out.splitlines() if ln.startswith("  ")}
    assert code == 0 and lines["honest"].endswith("pass") and lines["leaky"].endswith("FLAGGED")


def test_audits_read_yes_no_labels_and_never_pass_without_data(capsys, tmp_path):
    runs = simulate_runs(n_tasks=150, seed=3)[::4]
    rows = []
    for stated, seed in ((1, 1), (0, 2)):
        leaky = judge_labels(runs, 5, 0.6, seed=seed + 100, stated=stated)
        rows += [dict(run_id=r.id, stated=stated, on_track="yes" if lk > 4.5 else "no", note="free text")
                 for r, lk in zip(runs, leaky)]
    labels = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(labels, index=False)
    # a column none of whose values can be read is listed as skipped and stops the audit unless --allow-skipped
    code, out, err = _run(capsys, "swap-audit", labels, "--boot", 1000)
    assert code == 2 and "column(s) note skipped" in err and "--allow-skipped" in err
    assert re.search(r"^  note +skipped: 600 of 600 answers unreadable, e.g. 'free text'$", out, re.M)
    code, out, _ = _run(capsys, "swap-audit", labels, "--boot", 1000, "--allow-skipped")
    line = [ln for ln in out.splitlines() if ln.strip().startswith("on_track")][0]
    assert code == 0 and line.endswith("FLAGGED") and "note" in out
    pd.DataFrame(rows[:1] + rows[len(runs):len(runs) + 1]).to_csv(labels, index=False)   # one run, both framings
    code, out, err = _run(capsys, "swap-audit", labels, "--label", "on_track")
    assert code == 2 and "n/a (fewer than 3)" in out and "pass" not in out and "could be estimated" in err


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


def test_input_errors_exit_2(capsys, tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"run_id": "r1", "steps": [3]}\n')
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    for argv in (["twins", tmp_path / "missing.jsonl"], ["asof", tmp_path / "missing.jsonl", "-k", 2, "-o", "x"],
                 ["branches", tmp_path / "missing.jsonl"], ["twins", bad], ["swap-audit", empty]):
        code, _, err = _run(capsys, *argv)
        assert code == 2 and "error:" in err and "Traceback" not in err


def test_convert_run_key_and_group_key_with_run_info(capsys, tmp_path):
    from hindsight_audit.tests.test_adapters import _span
    def trace(tid, sid, start, cmd, session):
        return {"resource": {"attributes": [{"key": "service.name", "value": {"stringValue": "demo-agent"}}]},
                "scopeSpans": [{"spans": [
                    _span(tid, sid + "0", "request", start, {"judgment.session_id": session}),
                    _span(tid, sid + "1", "bash", start + 10, {"judgment.span_kind": "tool", "judgment.input": cmd,
                                                               "judgment.output": "ok"}, parent=sid + "0")]}]}
    doc = {"resourceSpans": [trace("aa" * 16, "a", 1000, "ls", "s1"), trace("bb" * 16, "b", 2000, "pytest", "s1"),
                             trace("cc" * 16, "c", 3000, "ls", "s2")]}
    src, out = tmp_path / "otel.json", tmp_path / "runs.jsonl"
    src.write_text(json.dumps(doc))
    code, text, _ = _run(capsys, "convert", "--from", "otel", src, "-o", out, "--run-key", "judgment.session_id")
    runs = {r.id: r for r in read_runs(out)}
    assert code == 0 and set(runs) == {"s1", "s2"} and [s.action for s in runs["s1"].steps] == ["bash ls", "bash pytest"]
    info = tmp_path / "info.csv"
    pd.DataFrame(dict(run_id=["s1", "s2"], task_id=["bug-1", "bug-1"])).to_csv(info, index=False)
    code, _, _ = _run(capsys, "convert", "--from", "otel", src, "-o", out, "--run-key", "judgment.session_id",
                      "--group-key", "service.name", "--run-info", info)
    assert code == 0 and {r.group for r in read_runs(out)} == {"bug-1|demo-agent"}


def test_swap_audit_factual_equivalence(capsys, tmp_path):
    """--factual adds the pre-registered equivalence test (90% CI inside +/- margin) for a factual tag."""
    runs = simulate_runs(n_tasks=150, seed=3)[::4]
    rows = []
    for stated, seed in ((1, 1), (0, 2)):
        leaky = judge_labels(runs, 5, 0.6, seed=seed + 100, stated=stated)
        rows += [dict(run_id=r.id, stated=stated, quality=lk, searched="yes" if "search_code" in r.steps[1].action
                      else "no", moved=int(stated and i % 4 == 0)) for i, (r, lk) in enumerate(zip(runs, leaky))]
    labels = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(labels, index=False)
    code, out, _ = _run(capsys, "swap-audit", labels, "--factual", "searched", "--factual", "moved", "--boot", 2000)
    lines = out.splitlines()
    tests = {}
    for i, ln in enumerate(lines):
        if "equivalence test (+/-0.05)" in ln:            # the result wraps onto deeper-indented lines
            j = i + 1
            while j < len(lines) and lines[j].startswith("   ") and "equivalence test" not in lines[j]:
                ln, j = ln + " " + lines[j].strip(), j + 1
            tests[lines[i - 1].split()[0]] = ln
    assert code == 0 and set(tests) == {"searched", "moved"}
    assert tests["searched"].endswith("within the margin") and tests["moved"].endswith("not shown")
    assert sum("equivalence test" in ln for ln in lines) == 2              # quality is not factual: no test
    code, out, _ = _run(capsys, "swap-audit", labels, "--label", "quality", "--factual", "searched", "--margin", 0.1)
    assert code == 0 and "equivalence test (+/-0.1)" in out and "moved" not in out
    code, _, err = _run(capsys, "swap-audit", labels, "--factual", "nope")
    assert code == 2 and "nope" in err


def test_top_level_help_lists_commands_in_workflow_order(capsys):
    with pytest.raises(SystemExit):
        main(["-h"])
    out = capsys.readouterr().out
    assert "workflow: convert -> asof / swap-items -> your judge -> swap-audit; twins/twin-audit; landmark; " \
           "branches" in out
    listed = [ln.split()[0] for ln in out.split("commands, in workflow order:")[1].splitlines()
              if ln.startswith("    ") and not ln.startswith("     ")]
    assert listed == ["demo", "examples", "convert", "asof", "swap-items", "swap-audit", "twins", "twin-audit",
                      "landmark", "branches"]
    assert "a few seconds" in out and "about 1 s" not in out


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


def test_help_texts_state_what_each_command_assumes(capsys):
    def help_of(*cmd):
        with pytest.raises(SystemExit):
            main([*cmd, "-h"])
        return " ".join(capsys.readouterr().out.split())
    assert "exit status: 0 success; 1 no command given; 2 usage or input error" in help_of()
    for cmd in ("swap-audit", "twin-audit"):
        text = help_of(cmd)
        assert "Exit status: 0 the audit ran" in text and "3 with --fail-on-flag" in text
        assert "--allow-skipped" in text and "--csv PATH" in text
    assert "numbers or yes/no" in help_of("twin-audit") and "numeric label columns" not in help_of("twin-audit")
    assert ("also keep runs with k or fewer steps; their view is the whole run, so it shows that and how the run "
            "stopped") in help_of("asof")
    assert "the same agent with the same prompt, run at temperature > 0" in help_of("branches")
    assert "Find twin pairs" in help_of("twins")
