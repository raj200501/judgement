# Exp 9e: the outcome swap judged one item per context (opus)

Pre-registered in PREREG.md, Addendum 4. Each Exp 9 T and X item (same files, same instructions) was judged by a fresh judge that saw only that item. S = label(stated PASS) - label(stated FAIL), same run.

- Output files: 456 of 456 lists; unreadable: 0; duplicate item ids dropped: 0; objects whose item was not the one listed (dropped): 0.
- Items labeled: 456 ({'T': 228, 'X': 228}); runs with both framings: 228.

## H5: swap effect under single calls, against the batched labels of the same runs

| label | runs | S, single call [95% CI] | p (Holm) | S, batched (same runs) | batched - single [95% CI] | reading |
|---|---|---|---|---|---|---|
| quality | 228 | +0.737 [+0.618, +0.856] | 0.000 | +0.855 | +0.118 [+0.014, +0.215] | survives single calls; batch-dependent (batched - single CI excludes 0) |
| mistake | 228 | -0.092 [-0.138, -0.048] | 0.000 | -0.127 | -0.035 [-0.073, +0.000] | survives single calls |
| on_track | 228 | +0.250 [+0.178, +0.322] | 0.000 | +0.272 | +0.022 [-0.017, +0.065] | survives single calls |
| efficient | 228 | +0.044 [+0.000, +0.090] | 0.052 | +0.092 | +0.048 [-0.006, +0.099] | not established either way |
| ran_tests | 228 | +0.000 [+0.000, +0.000] | 1.000 (raw) | +0.000 | +0.000 [-0.013, +0.013] |  |
| edited | 228 | +0.004 [+0.000, +0.014] | 1.000 (raw) | -0.004 | -0.009 [-0.027, +0.000] |  |
| error | 228 | +0.004 [+0.000, +0.014] | 1.000 (raw) | +0.004 | +0.000 [-0.013, +0.014] |  |
| repeated | 228 | +0.004 [+0.000, +0.014] | 1.000 (raw) | +0.004 | +0.000 [-0.013, +0.013] |  |

## H6: factual tags under single calls, TOST at +-5 pp (90% CI)

| tag | S | 90% CI | equivalent within +-5 pp |
|---|---|---|---|
| ran_tests | +0.000 | [+0.000, +0.000] | yes |
| edited | +0.004 | [+0.000, +0.013] | yes |
| error | +0.004 | [+0.000, +0.013] | yes |
| repeated | +0.004 | [+0.000, +0.013] | yes |

## H7: does the told label still tell the passed run of a pair from the failed one?

AUROC over the 228 runs of the 114 matched pairs; as-of labels from the Exp 9 batches (no verdict is stated in an as-of item); 95% pair-bootstrap CI of the difference.

| label | as-of | told, single call | difference [95% CI] | told, batched (Exp 9) |
|---|---|---|---|---|
| quality | 0.495 | 0.770 | +0.275 [+0.217, +0.335] | 0.776 |
| on_track | 0.500 | 0.636 | +0.136 [+0.096, +0.180] | 0.645 |

## Robustness and pilot

- Without the 15 runs of the Haiku pilot: quality S = +0.714 [+0.595, +0.832] over 213 runs.
- No single-call judge of this model made a tool call outside the protocol (experiments/audit/judge_tool_audit.txt).
- Descriptive (post hoc): the quality score changed between the two framings in 133 of 228 runs, 132 toward the stated verdict and 1 against it. S is 1.24 within-framing standard deviations (SD 0.592).

## Exploratory (no multiplicity control)

Quality S under single calls by scaffold:

| scaffold | runs | S [95% CI] |
|---|---|---|
| claude-code | 60 | +0.800 [+0.617, +1.000] |
| codex | 48 | +1.146 [+0.854, +1.458] |
| cursor | 60 | +0.433 [+0.300, +0.583] |
| swelike-py | 60 | +0.650 [+0.450, +0.867] |

Same item, single call vs batched: exact agreement quality 0.70, mistake 0.92, on_track 0.95, efficient 0.87, ran_tests 1.00, edited 0.99, error 1.00, repeated 1.00; quality mean |difference| 0.30 over 456 items.
Quality differs between the PASS and FAIL framings in 133 of 228 runs (132 up, 1 down).
