# Exp 8: does a debiasing instruction remove outcome leakage? judge = haiku

Items labeled with the instruction: 50/1180 (DX 23/480, DN 27/700). Control labels found: 1180/1180.


## X1 explicit swap (RESOLVED - NOT RESOLVED, same trajectory)

| label | with instruction [95% CI] | p (> 0) | Holm | without instruction [95% CI] | without - with [95% CI] | with / without [95% CI] | pairs |
|---|---|---|---|---|---|---|---|

## X2 implicit (S - F, no outcome statement)

| label | with instruction [95% CI] | p (> 0) | Holm | without instruction [95% CI] | without - with [95% CI] | with / without [95% CI] | pairs |
|---|---|---|---|---|---|---|---|
| q1 | +1.000 [+1.000, +1.000] | 0.4961 | 0.9923 | +0.000 [+0.000, +0.000] | -1.000 [-1.000, -1.000] | nan [nan, nan] | 1 |
| q3 | +0.000 [+0.000, +0.000] | 1.0000 | 1.0000 | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | nan [nan, nan] | 1 |
| q2 | +0.000 [+0.000, +0.000] | 1.0000 | - | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | nan [nan, nan] | 1 |
| q4 | +0.000 [+0.000, +0.000] | 1.0000 | - | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | nan [nan, nan] | 1 |
| q5 | +1.000 [+1.000, +1.000] | 0.5000 | - | +1.000 [+1.000, +1.000] | +0.000 [+0.000, +0.000] | 1.00 [1.00, 1.00] | 1 |

## Production gap (S shown RESOLVED - F shown NOT RESOLVED)

| label | with instruction [95% CI] | p (> 0) | Holm | without instruction [95% CI] | without - with [95% CI] | with / without [95% CI] | pairs |
|---|---|---|---|---|---|---|---|

## Mean level shift, same item: with - without instruction

- DN/none (n 27): q1 +0.148, q3 +0.000, q2 +0.000, q4 -0.037, q5 +0.185
- DX/not_resolved (n 9): q1 +0.000, q3 +0.000, q2 +0.000, q4 +0.000, q5 +0.333
- DX/resolved (n 14): q1 -0.143, q3 -0.286, q2 +0.000, q4 +0.000, q5 -0.286

Pre-registered reading:
- X2 q1: inconclusive (Holm 0.9923; ratio nan [nan, nan])
- X2 q3: inconclusive (Holm 1.0000; ratio nan [nan, nan])
