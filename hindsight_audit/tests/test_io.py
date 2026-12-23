"""Generic JSONL format: round trips and the documented defaults."""
import io
import json
import math

import pytest

from hindsight_audit import Step, Trajectory, read_runs, write_runs
from hindsight_audit.asof import asof_view
from hindsight_audit.io import iter_runs, run_from_dict, run_to_dict


def _runs():
    return [
        Trajectory(id="r1", group="t1", outcome=1.0, meta={"task_id": "t1", "agent": "v2"},
                   steps=[Step("bash {\"command\": \"ls\"}", "a.py", "Look first.", 1765000000.5), Step("submit", "")]),
        Trajectory(id="r2", group="t1|v3", outcome=0.0, meta={"task_id": "t1"},
                   steps=[Step("bash {\"command\": \"ls\"}", "a.py", t="2026-01-01T00:00:00Z")]),
    ]


def test_round_trip(tmp_path):
    p = tmp_path / "runs.jsonl"
    assert write_runs(_runs(), p) == 2
    back = read_runs(p)
    for a, b in zip(_runs(), back):
        assert (a.id, a.group, a.outcome, a.meta) == (b.id, b.group, b.outcome, b.meta)
        assert [(s.action, s.observation, s.thought, s.t) for s in a.steps] == \
               [(s.action, s.observation, s.thought, s.t) for s in b.steps]


def test_record_layout_and_defaults(tmp_path):
    d1, d2 = (run_to_dict(r) for r in _runs())
    assert d1 == {"run_id": "r1", "task_id": "t1", "outcome": 1,
                  "steps": [{"action": "bash {\"command\": \"ls\"}", "observation": "a.py", "text": "Look first.",
                             "t": 1765000000.5}, {"action": "submit", "observation": ""}],
                  "meta": {"agent": "v2"}}
    assert d2["group"] == "t1|v3" and "meta" not in d2
    # group defaults to task_id; unknown top-level keys are kept in meta; ids become strings
    r = run_from_dict({"run_id": 7, "task_id": "x", "outcome": True, "steps": [], "agent": "a"})
    assert (r.id, r.group, r.outcome, r.meta) == ("7", "x", 1.0, {"agent": "a", "task_id": "x"})


def test_null_outcome_and_asof(tmp_path):
    view = asof_view(_runs()[0], 1)
    p = tmp_path / "asof.jsonl.gz"
    write_runs([view], p)
    back = read_runs(p)[0]
    assert math.isnan(back.outcome) and len(back.steps) == 1 and back.meta["asof_k"] == 1
    assert json.loads(run_from_dict_line(p))["outcome"] is None


def run_from_dict_line(p):
    import gzip
    with gzip.open(p, "rt") as fh:
        return fh.readline()


def test_outcome_words_and_file_objects():
    buf = io.StringIO('{"run_id": "a", "task_id": "t", "outcome": "failure", "steps": [{"action": "x"}]}\n\n'
                      '{"run_id": "b", "task_id": "t", "outcome": null, "steps": []}\n')
    runs = list(iter_runs(buf))
    assert runs[0].outcome == 0.0 and runs[0].steps[0].observation == "" and math.isnan(runs[1].outcome)


def test_bad_line_reports_line_number(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text('{"run_id": "a", "steps": []}\n{"task_id": "t"}\n')
    with pytest.raises(ValueError, match="line 2"):
        read_runs(p)
