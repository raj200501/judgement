"""hindsight_audit: audit LLM trajectory judges for outcome leakage, check behavior analytics for phantom drivers,
and estimate behavior effects from the free natural experiments inside production trace stores.

Core ideas
- Trajectory twins: runs of the same task/context whose first k steps are identical and whose outcomes differ.
  Any judge label about steps 1..k must be equal for both twins; differences are errors by construction.
- Outcome-swap audit: show the judge each run twice, stated as a success and as a failure (swap_items); any shift
  in labels about the process (not the outcome) is outcome leakage. audit_judge(runs, judge) runs the whole audit
  around a judge function.
- As-of judging: label step-k questions from the prefix only, so labels cannot encode the ending.
- Branch-node natural experiments: where sibling runs share an identical history and then sample different
  actions, outcome differences estimate the causal value of the action for this agent.
- Landmarks: compare runs still running at step L by whether a behavior occurred before L, so run length cannot
  make a step-level label look like a failure driver (immortal-time bias); coin-flip placebos measure the problem.
- Provable-null negative controls: behaviors after the last potential write cannot change a test-based outcome, so
  the share of them an analysis flags is its false-positive rate.
"""
__version__ = "1.4.0"

from .trajectory import Step, Trajectory
from .twins import find_twins, branch_nodes, TwinPair, BranchNode, find_same_outcome_twins, SamePair, splice_text
from .audit import paired_effect, twin_gap, outcome_swap_effect, phantom_auc, twin_aa_check
from .asof import asof_view, asof_views
from .swap import swap_items, render_text, swap_audit_table, audit_judge, JudgeAudit
from .natural_experiments import node_effects, joint_effects, heldout_calibration, class_branch_nodes, contrast_effect
from .landmark import landmark_effect, ever_effect, coinflip_placebo, onsets_from_events, default_landmarks
from .controls import negative_control_scan, post_write_controls
from .io import read_runs, iter_runs, write_runs, run_from_dict, run_to_dict
from .adapters import (format_call, otel_to_runs, read_otel, rebench_to_run, read_rebench, chat_to_run, read_chat,
                       atif_to_run, read_atif)
from . import examples
__all__ = ["Step", "Trajectory", "find_twins", "branch_nodes", "TwinPair", "BranchNode", "paired_effect", "twin_gap",
           "outcome_swap_effect", "phantom_auc", "asof_view", "swap_items", "render_text", "swap_audit_table",
           "audit_judge", "JudgeAudit", "node_effects", "joint_effects", "heldout_calibration", "class_branch_nodes",
           "contrast_effect",
           "find_same_outcome_twins", "SamePair", "splice_text", "twin_aa_check", "asof_views",
           "landmark_effect", "ever_effect", "coinflip_placebo", "onsets_from_events", "default_landmarks",
           "negative_control_scan", "post_write_controls",
           "read_runs", "iter_runs", "write_runs", "run_from_dict", "run_to_dict",
           "format_call", "otel_to_runs", "read_otel", "rebench_to_run", "read_rebench", "chat_to_run", "read_chat",
           "atif_to_run", "read_atif", "examples", "__version__"]
