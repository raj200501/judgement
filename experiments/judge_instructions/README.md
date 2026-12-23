# Judge instructions, verbatim

Each judge subagent was started with one line: "Read <data dir>/JUDGE_INSTRUCTIONS.md and follow it exactly with
<BATCH> = ... and <MODEL> = ...". These are copies of those files. The judging questions themselves are inside each
rendered item, which the `build_*.py` scripts generate deterministically. The paths inside the files are the ones the
judges saw, under `/home/user/data` on the machine that ran them; the scripts now default to `~/judgement-data`.

| File | Experiment | Data folder |
|---|---|---|
| `hindsight.md` | Exp 1 (twins, outcome swap) | `/home/user/data/hindsight` |
| `decisions.md` | Exp 3 (sibling next actions) | `/home/user/data/decisions` |
| `dashboard.md` | Exp 4 (dashboard leakage share) | `/home/user/data/dashboard` |
| `implicit.md` | Exp 6 and Exp 6 with Opus (no outcome statement) | `/home/user/data/implicit` |
| `implicit7.md` | Exp 7 (narration removed) | `/home/user/data/implicit7` |
| `debias.md` | Exp 8 (debiasing instruction) | `/home/user/data/debias` |
| `frontier.md` | Exp 9 (outcome swaps on frontier-agent traces) | `/home/user/data/frontier` |
| `frontier_forecast.md` | Exp 9b (outcome legibility: forecasts from as-of and full traces) | `/home/user/data/frontier` |
| `frontier_patch.md` | Exp 9c (outcome legibility: forecasts from the complete final patch) | `/home/user/data/frontier` |
| `frontier_rationale.md` | Exp 9d (post hoc: does a judge's rationale mention the verdict? A condition-blind classifier of the Exp 9 rationales) | `/home/user/data/frontier` |
| `exp2_rubric_miner.md` | Exp 2 (side-by-side rubric mining on twins; copy of `EXP2_INSTRUCTIONS.md`) | `/home/user/data/hindsight` |

The first Exp 1 batches (Opus b000-b007, Haiku b000-b003) received the same judging wording inline in their prompt,
before it was moved into `JUDGE_INSTRUCTIONS.md` (experiments/hindsight/PREREG.md, Deviations (a)).
