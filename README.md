# Free experiments hidden in production logs

Research on Judgment Labs' thesis that **production agent data is the highest-signal source for improving agents**.
It asks what can go wrong when you mine that data with LLM judges and behavior analytics, and what the logs themselves
offer to catch it. Everything runs on public trajectory datasets, with Claude subagents as judges and no paid APIs.

**Start with [REPORT.md](REPORT.md).**

## The short version
1. **Outcome leakage.** A process judge that knows how a run ended rates byte-identical early steps differently.
   - That manufactures "early behavior predicts failure" signals where the true difference is exactly zero.
   - Hiding the verdict does not remove the leak, and neither does stripping the agent's narration: the later
     commands and observations carry at least part of it.
   - Telling the judge to ignore the outcome removes about a quarter of the stated-verdict leak and no detectable
     part of the implicit one.
   - A stronger judge (Opus) resists the stated verdict better, but not the implicit channel: with no outcome stated it
     shifts identical early steps as much as Haiku does on quality (pre-registered, 470 twin pairs).
   - Only *point-in-time* (as-of) rendering removes it.
2. **Judge-free phantom drivers.**
   - Longer runs fail more, so any label that can fire at any step looks like a failure driver. Within-task fixed
     effects do not fix this; landmarking does.
   - Behaviors that provably cannot change the outcome still rank as top drivers for a Llama-70B agent, even within
     task and with landmarks. For frontier agents those effects are small.
3. **A calibrated referee from the logs themselves.**
   - Sibling runs that share an identical history and then sample different actions are natural experiments.
   - Their effect estimates are calibrated on held-out tasks (slope ≈ 0.9), where dashboard-style estimates are not
     (0.04-0.14).
   - They found that a practice the agent's own prompt endorses, "reproduce the bug first", lowers one agent's resolve rate.

## Layout
| Path | What it is |
|---|---|
| `REPORT.md` | The write-up: results, recommendations, novelty and limitations |
| `hindsight_audit/` | Toolkit: twin finder, leakage audits, as-of views, branch-point natural experiments, held-out calibration (numpy and pandas, with simulation tests) |
| `experiments/hindsight/` | Exp 1-2: twin outcome-swap audit, and rubric mining on twins |
| `experiments/decisions/` | Exp 3: do outcome-blind judges pick the causally better action? |
| `experiments/dashboard/` | Exp 4: leakage share of a realistic dashboard (full + outcome vs as-of) |
| `experiments/replication_openhands/` | Exp 5: natural experiments on a second, stronger agent |
| `experiments/implicit/` | Exp 6-7: the implicit channel (no outcome statement), placebo twins, narration vs observations; Opus replication |
| `experiments/debias/` | Exp 8: does telling the judge to ignore the outcome work? |
| `experiments/immortal/` | Exposure-length ("immortal steps") phantom drivers and the landmark fix |
| `experiments/provable_nulls/` | Negative controls from execution semantics |
| `experiments/audit/` | Judge-integrity audit over every judge transcript |
| `experiments/judge_instructions/` | The instructions every judge subagent followed, verbatim |
| `experiments/labels/` | Every raw judge label joined to its item key (`export_labels.py`) |
| `experiments/CORRECTIONS.md` | Statistical corrections from the red team, applied to the analysis code |
| `research/notes/` | Literature, novelty audit (78 arXiv queries), red-team reviews |
| `ideas/` | Ideation tournament (54 ideas, ranked) |

Every experiment folder has a `PREREG.md`, committed before any label was collected or any outcome association was
computed. Deviations are appended to it and listed in the results.

## Reproducing
- **Data:** the public Hugging Face datasets nebius/SWE-agent-trajectories, nebius/SWE-rebench-openhands-trajectories
  and nebius/SWE-rebench-leaderboard-trajectories, all CC-BY-4.0 and downloaded to `/home/user/data`.
- **Python:** 3.13 with numpy, pandas, pyarrow, scipy and scikit-learn (the session used `/home/user/venv`). The
  toolkit itself needs only numpy and pandas, plus scikit-learn for `phantom_auc`.
- **Steps:**
  1. Each `build_*.py` renders judge items deterministically from the data. Seeds are in the scripts.
  2. Judges ran as Claude subagents that read item files and wrote JSON. Their instructions are copied in
     `experiments/judge_instructions/`. The raw labels are in `experiments/labels/` and in the per-experiment results
     folders.
  3. Each `analyze*.py` reproduces the tables from those labels.
- **No-LLM pipelines:** `experiments/immortal/run_all.sh` and `experiments/provable_nulls/run_all.sh` rerun
  end to end on CPU.
- **Toolkit tests:** `python -c "import hindsight_audit.tests.test_audit as t; [getattr(t, f)() for f in dir(t) if f.startswith('test_')]"`
