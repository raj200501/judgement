# Free experiments hidden in production logs

Research on Judgment Labs' thesis that **production agent data is the highest-signal source for improving agents**.
It asks what can go wrong when you mine that data with LLM judges and behavior analytics, and what the logs themselves
offer to catch it. Everything runs on public trajectory datasets, with Claude subagents as judges and no paid APIs.

**Start with [REPORT.md](REPORT.md).** The same report as a self-contained web page is `page/index.html`: download it
and open it in a browser.

## The short version
1. **Outcome leakage.** A process judge that knows how a run ended rates byte-identical early steps differently.
   - That manufactures "early behavior predicts failure" signals where the true difference is exactly zero.
   - Hiding the verdict does not remove the leak, and neither does stripping the agent's narration: the later
     commands and observations carry at least part of it.
   - With Haiku, telling the judge to ignore the outcome trims the stated-verdict leak on quality by about a quarter
     (ratio 0.72 [0.52, 0.97]). It makes no detectable change on on-track or on the implicit leak.
   - A stronger judge (Opus) resists the stated verdict better, but not the implicit channel: with no outcome stated it
     shifts identical early steps, and its quality leak is not detectably smaller than Haiku's (pre-registered, 470
     twin pairs).
   - Only *point-in-time* (as-of) rendering removes it.
2. **Judge-free phantom drivers.**
   - Longer runs fail more, so any label that can fire at any step looks like a failure driver. Within-task fixed
     effects do not fix this; landmarking does.
   - Behaviors that provably cannot change the outcome still rank as top drivers for a Llama-70B agent, even within
     task and with landmarks. For frontier agents those effects are small.
3. **A calibrated referee from the logs themselves.**
   - Sibling runs that share an identical history and then sample different actions are natural experiments.
   - For the Llama-3.1 SWE-agent, their effect estimates are calibrated on held-out tasks (slope 0.90-0.96), where
     dashboard-style estimates are not (0.04-0.14). For a stronger agent (Qwen3-Coder on OpenHands), branch effects
     were near zero and did not transfer (held-out slope 0.07 ± 0.30).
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
| `experiments/audit/` | Judge-integrity audit over all 780 judge transcripts (its output is committed; the transcripts are not), and the claims-audit records |
| `experiments/judge_instructions/` | The judge and rubric-miner instructions, verbatim (the first Exp 1 batches got the same wording inline) |
| `experiments/labels/` | Every raw judge label joined to its item key (`export_labels.py`) |
| `experiments/CORRECTIONS.md` | Statistical corrections from the red team, applied to the analysis code |
| `research/notes/` | Literature, novelty audits (78 arXiv queries; natural experiments; the implicit channel), red-team reviews |
| `ideas/` | Ideation tournament (54 ideas in 24 clusters; clusters scored and ranked on their best representative) |
| `page/` | The report as one self-contained HTML page, and the script that builds it from REPORT.md |

Each numbered experiment (Exp 1-8) has a `PREREG.md` committed before its labels were collected. The immortal-steps
and provable-nulls studies are also pre-registered, but their plans list pilot outcome associations that were already
known. The provable-nulls plan was committed together with its results; its SHA-256 had been recorded beforehand in
`results/prereg_sha256.txt`. The pilot folders (`experiments/pilot/`, `experiments/temporal_pilot/`), where the
reproduce-first finding was first seen, were not pre-registered. Deviations are appended to the plans of Exp 1, 3, 4
and 6-8; Exp 5, the immortal-steps study and the provable-nulls study list theirs under "Deviations" in the folder's
RESULTS.md.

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
  3. Each judge experiment's `analyze*.py` reproduces its tables from the raw judge outputs and item keys under
     `/home/user/data/<exp>/` (`out/<model>/*.json` and `key.parquet`, not committed; rerun `build_*.py` to regenerate
     the items). The same labels, joined to their keys, are committed in `experiments/labels/` as an audit trail, but
     the scripts do not read them.
- **No-LLM pipelines:** `experiments/immortal/run_all.sh` and `experiments/provable_nulls/run_all.sh` rerun
  end to end on CPU.
- **Toolkit tests:** `python -c "import hindsight_audit.tests.test_audit as t; [getattr(t, f)() for f in dir(t) if f.startswith('test_')]"`

## Data and attribution
All agent trajectories come from three public datasets published by Nebius on Hugging Face under
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/):
- [nebius/SWE-agent-trajectories](https://huggingface.co/datasets/nebius/SWE-agent-trajectories)
- [nebius/SWE-rebench-openhands-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories)
- [nebius/SWE-rebench-leaderboard-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories)

The trajectories themselves are not redistributed here. Files under `experiments/` contain material derived from them:
instance ids, step indices, run outcomes, short quoted commands, and judge labels and rationales written about rendered
trajectory prefixes.
Two gated datasets (TRAIL, SWE-chat) were not used.
