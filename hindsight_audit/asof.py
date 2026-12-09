from .trajectory import Trajectory

def asof_view(traj: Trajectory, k: int) -> Trajectory:
    """The trajectory as it existed after step k: no later steps and no outcome. Judge questions about
    steps <= k asked on this view cannot encode how the run ended."""
    return Trajectory(id=traj.id, group=traj.group, steps=list(traj.steps[:k]), outcome=float("nan"),
                      meta={**traj.meta, "asof_k": k})
