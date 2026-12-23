from .trajectory import Trajectory

# Meta keys an as-of view keeps by default: what a live monitor already knows at step k (the task, its text as the
# agent was given it, and the agent).
ASOF_META = ("task_id", "task_text", "agent")


def asof_view(traj: Trajectory, k: int, keep_meta=ASOF_META) -> Trajectory:
    """The trajectory as it existed after step k: steps 1..k, no outcome, and only the meta keys in keep_meta
    (default: task_id, task_text and agent) plus asof_k. Every other meta key is dropped because it can carry the
    ending: the adapters put the agent's last message in meta["final_text"], and unknown record keys can hold scores
    or verdicts. Judge questions about steps <= k asked on this view cannot encode how the run ended."""
    meta = {key: traj.meta[key] for key in keep_meta if key in traj.meta}
    meta["asof_k"] = k
    return Trajectory(id=traj.id, group=traj.group, steps=list(traj.steps[:k]), outcome=float("nan"), meta=meta)


def asof_views(trajs, k, keep_short=False, keep_meta=ASOF_META):
    """As-of views at step k of the runs still running after step k (more than k steps). keep_short=True also keeps
    shorter runs; their view is the whole run without its outcome, which still shows that the run stopped early and
    how (render_text says "The run ended at step n; its outcome is not shown.")."""
    return [asof_view(t, k, keep_meta) for t in trajs if keep_short or len(t.steps) > k]
