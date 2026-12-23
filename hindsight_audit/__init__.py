"""hindsight_audit: audit LLM trajectory judges for outcome leakage, and estimate behavior effects from the
free natural experiments inside production trace stores.

Core ideas
- Trajectory twins: runs of the same task/context whose first k steps are identical and whose outcomes differ.
  Any judge label about steps 1..k must be equal for both twins; differences are errors by construction.
- Outcome-swap audit: randomize the outcome statement the judge sees; any shift in labels about the process
  (not the outcome) is outcome leakage.
- As-of judging: label step-k questions from the prefix only, so labels cannot encode the ending.
- Branch-node natural experiments: where sibling runs share an identical history and then sample different
  actions, outcome differences estimate the causal value of the action for this agent.
"""
from .trajectory import Step, Trajectory
from .twins import find_twins, branch_nodes, TwinPair, BranchNode
from .audit import paired_effect, twin_gap, outcome_swap_effect, phantom_auc
from .asof import asof_view
from .natural_experiments import node_effects, joint_effects, heldout_calibration, class_branch_nodes, contrast_effect
from .io import read_runs, iter_runs, write_runs, run_from_dict, run_to_dict
from .adapters import (format_call, otel_to_runs, read_otel, rebench_to_run, read_rebench, chat_to_run, read_chat,
                       atif_to_run, read_atif)
__all__ = ["Step", "Trajectory", "find_twins", "branch_nodes", "TwinPair", "BranchNode", "paired_effect", "twin_gap",
           "outcome_swap_effect", "phantom_auc", "asof_view", "node_effects", "joint_effects", "heldout_calibration", "class_branch_nodes", "contrast_effect",
           "read_runs", "iter_runs", "write_runs", "run_from_dict", "run_to_dict",
           "format_call", "otel_to_runs", "read_otel", "rebench_to_run", "read_rebench", "chat_to_run", "read_chat",
           "atif_to_run", "read_atif"]
