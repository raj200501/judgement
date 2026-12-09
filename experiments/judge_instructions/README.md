# Judge instructions, verbatim

Each judge subagent was started with one line: "Read <data dir>/JUDGE_INSTRUCTIONS.md and follow it exactly with
<BATCH> = ... and <MODEL> = ...". These are copies of those files. The judging questions themselves are inside each
rendered item, which the `build_*.py` scripts generate deterministically.

| File | Experiment | Data folder |
|---|---|---|
| `hindsight.md` | Exp 1 (twins, outcome swap) | `/home/user/data/hindsight` |
| `decisions.md` | Exp 3 (sibling next actions) | `/home/user/data/decisions` |
| `dashboard.md` | Exp 4 (dashboard leakage share) | `/home/user/data/dashboard` |
| `implicit.md` | Exp 6 and Exp 6 with Opus (no outcome statement) | `/home/user/data/implicit` |
| `implicit7.md` | Exp 7 (narration removed) | `/home/user/data/implicit7` |
| `debias.md` | Exp 8 (debiasing instruction) | `/home/user/data/debias` |
