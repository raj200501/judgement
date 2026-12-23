"""The generic trace format: JSONL, one run per line.

    {"run_id": "r17", "task_id": "issue-42", "outcome": 1,
     "steps": [{"action": "bash {\"command\": \"ls\"}", "observation": "setup.py\\nsrc", "text": "Let me look around.",
                "t": 1765000000.25}],
     "group": "issue-42|agent-v3",
     "meta": {"anything": "else"}}

Required: run_id, task_id, outcome, steps. outcome is 1 for success and 0 for failure (any number is accepted); null
means unknown, as in an as-of view. Each step needs action and observation; text (the agent's narration before or
around the action) and t (a timestamp, number or string) are optional. Optional run keys: group, the context key used
to find twins and branch points (defaults to task_id; set it to task_id plus the agent version when one task is run by
several agents or prompts), and meta (a dict, carried through). Unknown top-level keys are kept in meta. Ids are read
as strings.

Mapping to the classes: run_id -> Trajectory.id, group (or task_id) -> Trajectory.group, outcome -> Trajectory.outcome
(NaN when null), task_id -> Trajectory.meta["task_id"], meta -> Trajectory.meta; action, observation, text, t ->
Step.action, Step.observation, Step.thought, Step.t. Steps are numbered from 1 in every CSV and in the documentation:
step k is steps[k - 1].
"""
import gzip
import json
import math
import re
import sys

from .trajectory import Step, Trajectory

RUN_KEYS = ("run_id", "task_id", "outcome", "steps", "group", "meta")
_SCORE_OF = re.compile(r"([-+]?(?:\d+\.?\d*|\.\d+))\s*/\s*(?:\d+\.?\d*|\.\d+)")     # "6/7": a score and its maximum


def _open_text(path, mode):
    """(file object, whether we opened it and must close it)."""
    if path == "-" or path is None:
        return (sys.stdin if "r" in mode else sys.stdout), False
    if hasattr(path, "read") or hasattr(path, "write"):
        return path, False
    path = str(path)
    if path.endswith(".gz"):
        return gzip.open(path, mode + "t", encoding="utf-8"), True
    return open(path, mode, encoding="utf-8"), True


def _as_text(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    return json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)


def outcome_value(v):
    """Outcome as a float: None and empty strings become NaN, booleans 1.0/0.0, common words map to 1/0."""
    if v is None:
        return float("nan")
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower()
    if s in ("", "nan", "none", "null", "na", "n/a", "unknown"):
        return float("nan")
    if s in ("true", "yes", "success", "succeeded", "pass", "passed", "resolved", "ok"):
        return 1.0
    if s in ("false", "no", "failure", "failed", "fail", "error", "unresolved"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return float("nan")


def answer_value(v):
    """A judge's answer as a float, the way the audits read label values. A string is stripped of whitespace and of
    trailing ".", "!" and "?" and lowercased; then y/n, yes/no and true/false are 1/0, a number with a "/max" suffix is
    the number ("6/7" is 6.0), and everything outcome_value reads is read the same way (numbers, booleans, pass/fail).
    NaN when the answer is blank, unreadable or infinite."""
    if isinstance(v, str):
        s = v.strip().rstrip(".!?").strip().lower()
        if s in ("y", "n"):
            return 1.0 if s == "y" else 0.0
        m = _SCORE_OF.fullmatch(s)
        v = m.group(1) if m else s
    x = outcome_value(v)
    return x if math.isfinite(x) else float("nan")


def task_id(traj):
    """The task id of a run: meta["task_id"] if present, else its group."""
    return traj.meta.get("task_id", traj.group)


def n_steps(traj):
    return len(traj.steps)


def step_from_dict(d):
    if not isinstance(d, dict):
        raise ValueError(f"a step must be a JSON object, got {type(d).__name__}")
    return Step(action=_as_text(d.get("action")), observation=_as_text(d.get("observation")),
                thought=_as_text(d.get("text")), t=d.get("t"))


def step_to_dict(s):
    d = {"action": s.action, "observation": s.observation}
    if s.thought:
        d["text"] = s.thought
    if s.t is not None:
        d["t"] = s.t
    return d


def run_from_dict(d):
    """One generic-format record -> Trajectory."""
    if not isinstance(d, dict):
        raise ValueError(f"a run must be a JSON object, got {type(d).__name__}")
    missing = [k for k in ("run_id", "steps") if k not in d]
    if missing:
        raise ValueError(f"run is missing {', '.join(missing)}")
    rid = str(d["run_id"])
    tid = str(d["task_id"]) if d.get("task_id") is not None else rid
    group = str(d["group"]) if d.get("group") is not None else tid
    meta = dict(d.get("meta") or {})
    meta.update({k: v for k, v in d.items() if k not in RUN_KEYS})
    meta["task_id"] = tid
    steps = d.get("steps") or []
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    return Trajectory(id=rid, group=group, steps=[step_from_dict(s) for s in steps],
                      outcome=outcome_value(d.get("outcome")), meta=meta)


def _jsonable_outcome(y):
    try:
        y = float(y)
    except (TypeError, ValueError):
        return None
    if math.isnan(y):
        return None
    return int(y) if y.is_integer() else y


def run_to_dict(traj):
    """Trajectory -> one generic-format record (a dict ready for json.dumps)."""
    meta = dict(traj.meta)
    tid = meta.pop("task_id", traj.group)
    d = {"run_id": str(traj.id), "task_id": str(tid), "outcome": _jsonable_outcome(traj.outcome)}
    if str(traj.group) != str(tid):
        d["group"] = str(traj.group)
    d["steps"] = [step_to_dict(s) for s in traj.steps]
    if meta:
        d["meta"] = meta
    return d


def iter_runs(path):
    """Yield Trajectory objects from a generic-format JSONL file ('-' for stdin; .gz is decompressed)."""
    fh, own = _open_text(path, "r")
    try:
        for i, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield run_from_dict(json.loads(line))
            except (ValueError, TypeError) as e:
                raise ValueError(f"{path}, line {i}: {e}") from None
    finally:
        if own:
            fh.close()


def read_runs(path):
    """List of Trajectory objects from a generic-format JSONL file."""
    return list(iter_runs(path))


def write_runs(trajs, path):
    """Write Trajectory objects as generic-format JSONL ('-' for stdout; .gz is compressed). Returns the count."""
    fh, own = _open_text(path, "w")
    n = 0
    try:
        for t in trajs:
            fh.write(json.dumps(run_to_dict(t), ensure_ascii=False, default=str) + "\n")
            n += 1
    finally:
        if own:
            fh.close()
    return n
