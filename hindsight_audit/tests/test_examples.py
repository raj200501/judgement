"""The bundled sample (hindsight_audit/examples): installed with the package, and the commands it suggests work on it.

These tests read the files through hindsight_audit.examples.path, so they check the installed copy when run with
`pytest --pyargs hindsight_audit.tests` from a wheel."""
import os
import subprocess
import sys

import pandas as pd
import pytest

import hindsight_audit
from hindsight_audit import examples, read_runs
from hindsight_audit.cli import main

LABELS = ["quality", "on_track", "ran_tests"]


def _verdicts(out):
    rows = [line.split() for line in out.splitlines()]
    return {r[0]: r[-1] for r in rows if r and r[0] in LABELS}


def test_files_are_installed_with_the_package():
    for name in examples.FILES:
        assert os.path.getsize(examples.path(name)) > 0, name
    with pytest.raises(ValueError, match="no bundled file"):
        examples.path("secrets.csv")
    runs = read_runs(examples.path("runs.jsonl"))
    assert len(runs) == 48 and len({r.group for r in runs}) == 6 and {r.outcome for r in runs} == {0.0, 1.0}
    events = pd.read_csv(examples.path("events.csv"))
    assert list(events.columns) == ["run_id", "step", "behavior"]
    assert set(events.run_id) <= {str(r.id) for r in runs} and events.step.min() >= 1


def test_swap_workflow_on_the_sample(tmp_path, capsys):
    """swap-items gives the item ids the bundled labels use; swap-audit flags the toy judge's two leaky labels. Its
    factual tag is unmoved on all 48 runs, but 48 runs are too few to show equivalence at +/-0.05 (59 are needed)."""
    key = tmp_path / "swap_key.csv"
    assert main(["swap-items", examples.path("runs.jsonl"), "-o", str(tmp_path / "swap_items.jsonl"),
                 "--key", str(key), "--text-dir", str(tmp_path / "text"), "-k", "5"]) == 0
    labels = pd.read_csv(examples.path("swap_labels.csv"))
    assert list(labels.columns) == ["item_id"] + LABELS
    assert sorted(labels.item_id) == sorted(pd.read_csv(key).item_id)
    assert "Phase 1 is steps 1-5" in (tmp_path / "text" / "item0001.txt").read_text(encoding="utf-8")
    capsys.readouterr()
    assert main(["swap-audit", examples.path("swap_labels.csv"), "--key", str(key), "--factual", "ran_tests"]) == 0
    out = capsys.readouterr().out
    assert _verdicts(out) == {"quality": "FLAGGED", "on_track": "FLAGGED", "ran_tests": "pass"}
    assert ("equivalence test (+/-0.05): not shown: 0 of 48 runs changed; an exact bound excludes only shifts above "
            "0.061 (needs >= 59 unchanged runs at +/-0.05)") in " ".join(out.split())
    # as a pipeline gate: the leaky labels fail it, and so does the factual tag that is not shown to be equivalent
    assert main(["swap-audit", examples.path("swap_labels.csv"), "--key", str(key), "--factual", "ran_tests",
                 "--fail-on-flag"]) == 3
    assert "gate: quality FLAGGED; on_track FLAGGED; ran_tests equivalence not shown" in capsys.readouterr().out


def test_example_script_prints_the_cli_table(tmp_path, capsys):
    from hindsight_audit.examples import audit_my_judge
    audit = audit_my_judge.main()
    printed = capsys.readouterr().out
    assert audit.flagged == ["quality", "on_track"] and len(audit.labels) == 96
    key = tmp_path / "key.csv"
    main(["swap-items", examples.path("runs.jsonl"), "-o", str(tmp_path / "items.jsonl"), "--key", str(key)])
    capsys.readouterr()
    main(["swap-audit", examples.path("swap_labels.csv"), "--key", str(key), "--factual", "ran_tests"])
    assert capsys.readouterr().out.strip() in printed


def test_examples_command_copies_and_never_overwrites(tmp_path, capsys):
    dest = tmp_path / "sample"
    assert main(["examples", str(dest)]) == 0
    out = capsys.readouterr().out
    assert sorted(os.listdir(dest)) == sorted(examples.FILES)
    for name in examples.FILES:
        assert (dest / name).read_bytes() == open(examples.path(name), "rb").read()
    assert "swap-audit swap_labels.csv --key swap_key.csv" in out
    (dest / "runs.jsonl").write_text("my own runs\n", encoding="utf-8")
    assert main(["examples", str(dest)]) == 2
    assert "already exists" in capsys.readouterr().err
    assert (dest / "runs.jsonl").read_text(encoding="utf-8") == "my own runs\n"
    # the copied script runs on its own, next to the copied runs
    (dest / "runs.jsonl").write_bytes(open(examples.path("runs.jsonl"), "rb").read())
    env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(hindsight_audit.__file__))))
    done = subprocess.run([sys.executable, "audit_my_judge.py"], cwd=dest, env=env, capture_output=True, text=True,
                          timeout=300)
    assert done.returncode == 0, done.stderr
    assert _verdicts(done.stdout) == {"quality": "FLAGGED", "on_track": "FLAGGED", "ran_tests": "pass"}


def test_examples_is_an_attribute_of_the_package():
    env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(hindsight_audit.__file__))))
    done = subprocess.run([sys.executable, "-c", "import hindsight_audit as ha; print(ha.examples.path('runs.jsonl'))"],
                          env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and done.stdout.strip().endswith("runs.jsonl"), done.stderr
    assert "examples" in hindsight_audit.__all__


def test_twins_and_landmark_run_on_the_sample(tmp_path, capsys):
    pairs = tmp_path / "pairs.csv"
    assert main(["twins", examples.path("runs.jsonl"), "--csv", str(pairs), "--items",
                 str(tmp_path / "to_label.jsonl")]) == 0
    assert (pd.read_csv(pairs).kind == "opposite").sum() >= 5
    assert main(["landmark", examples.path("events.csv"), "--runs", examples.path("runs.jsonl"),
                 "--placebo-draws", "20", "--boot", "200"]) == 0
    out = capsys.readouterr().out
    assert all(f"{b}: occurs in" in out for b in ("ran_tests", "edited", "wrote_repro"))


def test_make_sample_regenerates_the_bundled_files(tmp_path):
    from hindsight_audit.examples import make_sample
    make_sample.write_sample(str(tmp_path))
    for name in ("runs.jsonl", "events.csv", "swap_labels.csv"):
        with open(examples.path(name), encoding="utf-8") as fh:
            assert (tmp_path / name).read_text(encoding="utf-8") == fh.read(), name
