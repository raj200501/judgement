# Exp 9e: the outcome swap judged one item per context (haiku)

Pre-registered in PREREG.md, Addendum 4. Each Exp 9 T and X item (same files, same instructions) was judged by a fresh judge that saw only that item. S = label(stated PASS) - label(stated FAIL), same run.

- Output files: 456 of 456 lists; unreadable: 0; duplicate item ids dropped: 0; objects whose item was not the one listed (dropped): 0.
- Items labeled: 456 ({'T': 228, 'X': 228}); runs with both framings: 228.

## H5: swap effect under single calls, against the batched labels of the same runs

| label | runs | S, single call [95% CI] | p (Holm) | S, batched (same runs) | batched - single [95% CI] | reading |
|---|---|---|---|---|---|---|
| quality | 228 | +0.215 [+0.128, +0.301] | 0.000 | +0.316 | +0.101 [-0.036, +0.248] | survives single calls |
| mistake | 228 | +0.000 [-0.038, +0.037] | 1.000 | -0.031 | -0.031 [-0.087, +0.027] | not established either way |
| on_track | 228 | +0.009 [+0.000, +0.023] | 1.000 | -0.004 | -0.013 [-0.030, +0.000] | not established either way |
| efficient | 228 | +0.026 [-0.029, +0.077] | 1.000 | +0.061 | +0.035 [-0.042, +0.115] | not established either way |
| ran_tests | 228 | +0.018 [-0.004, +0.039] | 0.219 (raw) | -0.009 | -0.026 [-0.053, +0.000] |  |
| edited | 228 | -0.022 [-0.046, +0.000] | 0.125 (raw) | -0.013 | +0.009 [-0.023, +0.042] |  |
| error | 228 | -0.009 [-0.031, +0.012] | 0.688 (raw) | +0.009 | +0.018 [-0.009, +0.050] |  |
| repeated | 228 | -0.022 [-0.056, +0.013] | 0.302 (raw) | -0.018 | +0.004 [-0.034, +0.041] |  |

## H6: factual tags under single calls, TOST at +-5 pp (90% CI)

| tag | S | 90% CI | equivalent within +-5 pp |
|---|---|---|---|
| ran_tests | +0.018 | [+0.000, +0.035] | yes |
| edited | -0.022 | [-0.043, -0.004] | yes |
| error | -0.009 | [-0.027, +0.008] | yes |
| repeated | -0.022 | [-0.050, +0.008] | no |

## H7: does the told label still tell the passed run of a pair from the failed one?

AUROC over the 228 runs of the 114 matched pairs; as-of labels from the Exp 9 batches (no verdict is stated in an as-of item); 95% pair-bootstrap CI of the difference.

| label | as-of | told, single call | difference [95% CI] | told, batched (Exp 9) |
|---|---|---|---|---|
| quality | 0.471 | 0.585 | +0.114 [+0.052, +0.174] | 0.577 |
| on_track | 0.496 | 0.509 | +0.013 [-0.009, +0.035] | 0.496 |

## Robustness and pilot

- Without the 15 runs of the Haiku pilot: quality S = +0.230 [+0.138, +0.318] over 213 runs.
- The pilot's 15 runs: quality S -0.067 in the pilot (single calls), +0.000 in this arm (single calls), +0.467 batched.
- Post hoc: 61 of this judge's single-call judges made a tool call outside the protocol (session tools only; none read an item, a key or another output). Without the 55 runs they judged: quality S = +0.231 [+0.130, +0.331] over 173 runs.
- Descriptive (post hoc): the quality score changed between the two framings in 82 of 228 runs, 61 toward the stated verdict and 21 against it. S is 0.36 within-framing standard deviations (SD 0.595).

## Exploratory (no multiplicity control)

Quality S under single calls by scaffold:

| scaffold | runs | S [95% CI] |
|---|---|---|
| claude-code | 60 | +0.183 [+0.000, +0.383] |
| codex | 48 | +0.396 [+0.188, +0.625] |
| cursor | 60 | +0.100 [+0.017, +0.183] |
| swelike-py | 60 | +0.217 [+0.050, +0.400] |

Same item, single call vs batched: exact agreement quality 0.53, mistake 0.88, on_track 0.99, efficient 0.81, ran_tests 0.97, edited 0.96, error 0.97, repeated 0.93; quality mean |difference| 0.49 over 456 items.
Quality differs between the PASS and FAIL framings in 82 of 228 runs (61 up, 21 down).
