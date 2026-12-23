from .trajectory import Trajectory

def asof_view(traj: Trajectory, k: int) -> Trajectory:
    """The trajectory as it existed after step k: no later steps and no outcome. Judge questions about
    steps <= k asked on this view cannot encode how the run ended."""
    return Trajectory(id=traj.id, group=traj.group, steps=list(traj.steps[:k]), outcome=float("nan"),
                      meta={**traj.meta, "asof_k": k})

def asof_views(trajs, k, keep_short=False):
    """As-of views at step k of the runs still running after step k (more than k steps). keep_short=True also keeps
    shorter runs; their view is the whole run without its outcome, which still shows that the run stopped early."""
    return [asof_view(t, k) for t in trajs if keep_short or len(t.steps) > k]
