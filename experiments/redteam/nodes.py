"""Branch-node rows and run rows for the Llama SWE-agent runs (8B, 70B and 405B), built from
$JUDGEMENT_DATA/derived/nebius_cmdseq.parquet (JUDGEMENT_DATA defaults to ~/judgement-data) the way experiments/pilot/heldout_branch_validation.py builds them
(KEEP_ALL=1).

- A context is instance | issue | system prompt | model.
- A node is a prefix of identical (command, observation) steps, within the first 12 steps, after which at least two
  distinct next steps are taken. Every node is kept, whatever its outcomes.
- Contexts with fewer than 4 runs contribute no nodes.

The committed hindsight_audit.branch_nodes builds exactly the pilot's nodes: 210,384 node rows, 29,622 nodes and 4,077
contexts. The action classes are the pilot's (hindsight_audit/demo_nebius.py keeps the same function).
"""
import os
import sys
from collections import Counter

import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO)
from hindsight_audit import Step, Trajectory, branch_nodes, node_effects  # noqa: E402
from hindsight_audit.demo_nebius import aclass  # noqa: E402

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
CMDSEQ = os.path.join(DATA_ROOT, "derived", "nebius_cmdseq.parquet")
HAS = ["create_repro", "search", "navigate", "edit", "shell_inspect", "run_python", "create_other", "other"]
MIN_RUNS = 4
MAX_DEPTH = 12


def load_runs(path=CMDSEQ):
    df = pd.read_parquet(path)
    ctx = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
    return [Trajectory(id=i, group=g, steps=[Step(c, o) for c, o in zip(cm, ob)], outcome=float(y))
            for i, (g, cm, ob, y) in enumerate(zip(ctx, df.cmds, df.obsh, df.target))]


def node_rows(runs):
    """Returns (per-class contrasts vs siblings, R). R has one row per (node, run): node, group, depth, cls, y."""
    n = Counter(t.group for t in runs)
    sub = [t for t in runs if n[t.group] >= MIN_RUNS]
    per_class, R = node_effects(sub, branch_nodes(sub, max_depth=MAX_DEPTH), classify=lambda k: aclass(k[0]))
    assert (len(R), R.node.nunique(), R.group.nunique()) == (210384, 29622, 4077), "node rows differ from the pilot's"
    return per_class, R


def run_rows(runs):
    """One row per run: group, y and has_<class> (the run took an action of that class at some step)."""
    rows = []
    for t in runs:
        classes = {aclass(s.action) for s in t.steps}
        rows.append(dict(group=t.group, y=t.outcome, **{f"has_{c}": c in classes for c in HAS}))
    return pd.DataFrame(rows)
