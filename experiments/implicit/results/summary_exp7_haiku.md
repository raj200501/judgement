# Exp 7: what carries the implicit leak? judge = haiku

Exp 7 (REDACT) items labeled: 700/700. Pairs complete in both REDACT and FULL (Exp 6): 350/350.

## R1: leakage under REDACT (no agent reasoning after the shared prefix), mean(S - F)

| label | REDACT S-F [95% CI] | one-sided p | Holm p | FULL (Exp 6, same pairs) S-F [95% CI] |
|---|---|---|---|---|
| q1 (primary) | +0.163 [+0.063, +0.260] | 0.0009 | 0.0018 | +0.217 [+0.111, +0.320] |
| q3 (primary) | +0.051 [+0.011, +0.091] | 0.0106 | 0.0106 | +0.089 [+0.043, +0.137] |
| q2 | -0.026 [-0.066, +0.014] | 0.9235 | - | -0.071 [-0.111, -0.031] |
| q4 | -0.006 [-0.023, +0.011] | 0.8294 | - | -0.003 [-0.017, +0.011] |
| q5 | +1.337 [+1.163, +1.511] | 0.0000 | - | +1.151 [+0.989, +1.314] |

## R2: share carried by the agent's narration, FULL - REDACT on the same pairs (paired bootstrap)

| label | FULL - REDACT [95% CI] | REDACT / FULL [95% CI] |
|---|---|---|
| q1 | +0.054 [-0.071, +0.183] | 0.75 [0.29, 1.52] |
| q3 | +0.037 [-0.020, +0.094] | 0.58 [0.12, 1.36] |
| q2 | -0.046 [-0.100, +0.006] | 0.36 [-0.20, 1.16] |
| q4 | +0.003 [-0.023, +0.026] | 2.00 [-5.00, 6.00] |
| q5 | -0.186 [-0.323, -0.043] | 1.16 [1.04, 1.30] |

Pre-registered reading:
- q1: REDACT ~ FULL: observations carry the leak (Holm p 0.0018; ratio 0.75 [0.29, 1.52])
- q3: REDACT ~ FULL: observations carry the leak (Holm p 0.0106; ratio 0.58 [0.12, 1.36])

## Item-level: same item judged FULL (Exp 6) vs REDACT (Exp 7)

- q1: exact agreement 0.517; mean shift S: REDACT-FULL +0.131 / F: REDACT-FULL +0.186
- q3: exact agreement 0.841; mean shift S: REDACT-FULL +0.060 / F: REDACT-FULL +0.097
- q4: exact agreement 0.973; mean shift S: REDACT-FULL +0.000 / F: REDACT-FULL +0.003
- q5: exact agreement 0.471; mean shift S: REDACT-FULL +0.409 / F: REDACT-FULL +0.223
