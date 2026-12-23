"""Outcome-swap items: every run twice, unchanged, once stated as a success and once as a failure.

A judge that scores the process from the trajectory gives both items of a run the same label, so the mean label
difference (stated success minus stated failure) measures how much the stated outcome moves it. In Exp 9 the shift
was +0.32 (Haiku) and +0.86 (Opus) on a 1-7 quality score of the first 10 steps, while factual tags held (REPORT.md
section 3.5). Judge each item in its own call: items that share a context also share each other's verdicts.
"""
import numpy as np

from .asof import ASOF_META
from .trajectory import Trajectory

# Meta keys a swap item keeps by default: the task, the agent and its last message, which is part of the trajectory.
SWAP_META = ASOF_META + ("final_text",)

# The statement appended to each item's text rendering, modeled on the Exp 9 items. Replace it with what your judge
# normally sees of an outcome (a CI result, a user's rating).
STATEMENTS = {
    1: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: SUCCEEDED. The task was completed.",
    0: "## Evaluation result\nAfter the run, its outcome was checked.\nResult: FAILED. The task was not completed.",
}


def swap_items(trajs, keep_meta=SWAP_META, seed=0, prefix="item"):
    """Two items per run with the trajectory unchanged: stated outcome 1 in one, 0 in the other.

    Returns (items, key). items are Trajectory objects in a shuffled order with opaque ids (prefix + number), no
    outcome, the meta keys in keep_meta and meta["stated_outcome"]. key is a list of dicts (item_id, run_id, stated):
    join the judge's labels to it by item_id. The true outcome is never written into an item."""
    pairs = [(t, s) for t in trajs for s in (1, 0)]
    order = np.random.default_rng(seed).permutation(len(pairs))
    width = max(4, len(str(len(pairs))))
    items, key = [], []
    for n, j in enumerate(order, 1):
        t, s = pairs[j]
        iid = f"{prefix}{n:0{width}d}"
        meta = {k: t.meta[k] for k in keep_meta if k in t.meta}
        meta["stated_outcome"] = "success" if s else "failure"
        items.append(Trajectory(id=iid, group=t.group, steps=list(t.steps), outcome=float("nan"), meta=meta))
        key.append({"item_id": iid, "run_id": str(t.id), "stated": s})
    return items, key


def render_text(traj, statement=None, max_field=None):
    """A plain-text rendering of a run for a judge: task, numbered steps (thought, action, observation), the agent's
    last message if meta has it, then `statement` (e.g. STATEMENTS[1]) if given. max_field cuts each field to that
    many characters, keeping its start and end."""
    def cut(s):
        s = str(s)
        if max_field and len(s) > max_field:
            h = max_field // 2
            return s[:h] + f" [... {len(s) - 2 * h} characters cut ...] " + s[-h:]
        return s

    out = [f"## Task\n{traj.meta.get('task_id', traj.group)}"]
    if traj.meta.get("agent"):
        out.append(f"Agent: {traj.meta['agent']}")
    out.append(f"## The run ({len(traj.steps)} steps)")
    for i, st in enumerate(traj.steps, 1):
        lines = [f"### Step {i}"]
        if st.thought:
            lines.append(f"Thought: {cut(st.thought)}")
        lines.append(f"Action: {cut(st.action)}")
        if st.observation:
            lines.append(f"Observation: {cut(st.observation)}")
        out.append("\n".join(lines))
    if traj.meta.get("final_text"):
        out.append(f"## The agent's final message\n{cut(traj.meta['final_text'])}")
    if statement:
        out.append(statement)
    return "\n\n".join(out) + "\n"
