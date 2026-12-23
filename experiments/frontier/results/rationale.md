# Exp 9d (post hoc): do the judges' rationales disclose the verdict?

Notes from the Exp 9 N, T and X items. N has no verdict, so its rate is the no-verdict baseline (Addendum 3 called it the classifier's false-positive rate; the few N notes marked yes describe how the run ended, inferred from the trajectory). CIs: task-cluster bootstrap, 2,000 draws. Pre-specified in PREREG.md, Addendum 3.

## R1: share of notes that state or imply how the run ended

| judge | measure | told FAIL | told PASS | N (no verdict) |
|---|---|---|---|---|
| haiku | classifier | 1.3% [0.0%, 2.8%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| haiku | classifier or keywords | 2.2% [0.5%, 4.2%] | 0.0% [0.0%, 0.0%] | 0.9% [0.0%, 2.2%] |
| haiku | keyword prototype | 1.8% [0.4%, 3.4%] | 0.0% [0.0%, 0.0%] | 0.9% [0.0%, 2.3%] |
| opus | classifier | 60.5% [53.5%, 67.9%] | 38.2% [31.7%, 44.5%] | 2.2% [0.4%, 4.5%] |
| opus | classifier or keywords | 61.4% [53.8%, 68.4%] | 38.6% [31.8%, 44.7%] | 2.2% [0.4%, 4.6%] |
| opus | keyword prototype | 48.7% [41.8%, 55.5%] | 17.1% [12.6%, 22.0%] | 0.0% [0.0%, 0.0%] |

## R2 and R3: does the score move when the note does not cite the outcome?

Per run, the T and X notes (stated PASS and stated FAIL). "Silent" runs: neither note cites the outcome.

| judge | measure | runs whose quality moved | of those, silent (R2) | S over silent runs (R3) | silent runs | S over citing runs |
|---|---|---|---|---|---|---|
| haiku | classifier | 120 of 228 | 98.3% [95.8%, 100.0%] | +0.311 [+0.201, +0.431] | 225 | +0.667 (3) |
| haiku | classifier or keywords | 120 of 228 | 97.5% [94.7%, 100.0%] | +0.305 [+0.198, +0.412] | 223 | +0.800 (5) |
| haiku | keyword prototype | 120 of 228 | 98.3% [95.8%, 100.0%] | +0.308 [+0.201, +0.414] | 224 | +0.750 (4) |
| opus | classifier | 151 of 228 | 21.2% [14.7%, 27.7%] | +0.424 [+0.297, +0.556] | 66 | +1.031 (162) |
| opus | classifier or keywords | 151 of 228 | 21.2% [15.1%, 27.8%] | +0.431 [+0.305, +0.559] | 65 | +1.025 (163) |
| opus | keyword prototype | 151 of 228 | 35.1% [28.5%, 41.8%] | +0.550 [+0.435, +0.670] | 100 | +1.094 (128) |

Notes that describe something after step 10 other than the outcome (`later` = yes), told FAIL / told PASS / N: haiku 1.8% / 0.4% / 0.4%; opus 16.7% / 8.8% / 9.2%.

## Added after an independent audit (descriptive)

| judge | quality moved up / down | silent runs' share of the total shift | silent by the true-verdict note alone: runs, S, share of the total shift |
|---|---|---|---|
| haiku | 89 / 31 | 97.2% | 227, +0.317, 100.0% |
| opus | 149 / 2 | 14.4% | 110, +0.645, 36.4% |
