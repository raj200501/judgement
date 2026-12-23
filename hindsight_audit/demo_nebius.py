"""End-to-end demo of hindsight_audit on the public Nebius SWE-agent trajectories (80,036 runs).
1) find trajectory twins (identical action+observation prefixes, divergent outcomes)
2) find branch nodes and estimate per-action-class causal effects with node fixed effects
3) check held-out calibration of node-FE estimates vs naive (observational) estimates
Usage: python -m hindsight_audit.demo_nebius [path to nebius_cmdseq.parquet]
(from the repository root, or anywhere once the package is installed). Without a path it reads
$JUDGEMENT_DATA/derived/nebius_cmdseq.parquet; JUDGEMENT_DATA defaults to ~/judgement-data.
Reading .parquet needs pyarrow.
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd

from hindsight_audit import Step, Trajectory, find_twins, branch_nodes, node_effects, heldout_calibration


def default_path():
    """$JUDGEMENT_DATA/derived/nebius_cmdseq.parquet, read when called; JUDGEMENT_DATA defaults to ~/judgement-data."""
    root = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
    return os.path.join(root, "derived", "nebius_cmdseq.parquet")


def aclass(cmd):
    c = (cmd or "").strip()
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create_repro" if re.search(r"repro|bug|issue|test", c, re.I) else "create_other"
    if nm in ("python", "python3"): return "run_tests" if re.search(r"test", c) else "run_python"
    if nm in ("pytest", "tox"): return "run_tests"
    if nm in ("search_dir", "search_file", "find_file", "grep", "find"): return "search"
    if nm in ("open", "goto", "scroll_down", "scroll_up"): return "navigate"
    if nm in ("ls", "cd", "pwd", "cat", "head", "tail"): return "shell_inspect"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"

def main(path=None):
    t0 = time.time()
    df = pd.read_parquet(path or default_path())
    trajs = [Trajectory(id=i, group=f"{r.instance_id}|{r.issue_h}|{r.sys_h}|{r.model_name}",
                        steps=[Step(c, o) for c, o in zip(r.cmds, r.obsh)], outcome=float(r.target))
             for i, r in enumerate(df.itertuples())]
    print(f"loaded {len(trajs)} trajectories in {time.time() - t0:.0f}s")
    pairs = find_twins(trajs, min_shared=3)
    print(f"twin pairs (k>=3): {len(pairs)} over {len(set(p.group for p in pairs))} contexts; "
          f"median shared prefix {np.median([p.k for p in pairs]):.0f}")
    nodes = branch_nodes(trajs, max_depth=12)
    print(f"branch nodes: {len(nodes)}")
    eff, R = node_effects(trajs, nodes, classify=lambda k: aclass(k[0]))
    print("node-FE effects (contrast of class vs sibling actions at the same node; cluster SE by context):")
    print(eff.round(4).to_string(index=False))
    cal = heldout_calibration(R)
    print(f"held-out calibration slope, node-FE (joint) estimator: {cal['slope']:.2f} (SE {cal['se']:.2f}, n={cal['n']})")
    # naive comparison: per-class success rates across ALL runs (observational dashboard), used as predictions
    run_rows = []
    for t in trajs:
        for s in t.steps[:12]:
            run_rows.append((t.group, aclass(s.action), t.outcome))
    N = pd.DataFrame(run_rows, columns=["group", "cls", "y"])
    naive = (N.groupby("cls").y.mean() - N.y.mean()).to_dict()
    R2 = R.assign(pred=R.cls.map(naive).fillna(0.0))
    pdm = R2.pred - R2.groupby("node").pred.transform("mean")
    yd = R2.y - R2.groupby("node").y.transform("mean")
    print(f"held-out-style slope of naive (dashboard) class effects on node-demeaned outcomes: "
          f"{float((pdm * yd).sum() / (pdm ** 2).sum()):.2f}  (not cross-fitted; naive effects use all runs)")
    print(f"done in {time.time() - t0:.0f}s")

if __name__ == "__main__":
    main(*sys.argv[1:])
