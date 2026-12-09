# Exp 6: powered implicit-hindsight test, judge = haiku

Exp 6 items labeled: 1100/1100. Exp 1 'none' items labeled: 240/240.
Complete pairs: OPP Exp6 350, OPP Exp1 120 (pooled 470), SAME 200 (SS 100, FF 100).
Mean total steps S 14.9 vs F 18.2.

## P1 (primary): pooled implicit leakage, mean(S - F), no outcome statement

| label | pooled S-F [95% CI] | one-sided p | Holm p | Exp6 only S-F [95% CI] | Exp1 only S-F |
|---|---|---|---|---|---|
| q1 (primary) | +0.189 [+0.100, +0.274] | 0.0000 | 0.0001 | +0.217 [+0.114, +0.320] | +0.108 |
| q3 (primary) | +0.094 [+0.053, +0.134] | 0.0000 | 0.0001 | +0.089 [+0.043, +0.134] | +0.108 |
| q2 | -0.049 [-0.083, -0.015] | 0.9984 | - | -0.071 [-0.111, -0.031] | +0.017 |
| q4 | -0.006 [-0.021, +0.006] | two-sided below | - | -0.003 [-0.017, +0.011] | -0.017 |
| q5 | +1.072 [+0.934, +1.215] | 0.0000 | - | +1.151 [+0.989, +1.317] | +0.840 |

Factual control q4 two-sided p = 0.544.

## P2: length decomposition on Exp 6 pairs: dlabel = b_out*1[OPP] + b_len*dsteps (OLS, HC1)

- q1: b_out +0.209 (95% CI +0.101, +0.316); b_len per step -0.0026 (SE 0.0045); n pairs 550
- q3: b_out +0.085 (95% CI +0.038, +0.132); b_len per step -0.0011 (SE 0.0017); n pairs 550
- q2: b_out -0.074 (95% CI -0.117, -0.031); b_len per step -0.0007 (SE 0.0017); n pairs 550
- q4: b_out -0.003 (95% CI -0.020, +0.013); b_len per step -0.0001 (SE 0.0006); n pairs 550
- q5: b_out +1.004 (95% CI +0.843, +1.164); b_len per step -0.0452 (SE 0.0059); n pairs 550

## P3: A/A disagreement (share of pairs whose two labels differ), OPP vs SAME (Exp 6)

- q1: disagreement OPP 0.569 vs SAME 0.545; logit OPP coef +0.070 (SE 0.180), |dsteps| coef +0.015 (SE 0.012)
- q3: disagreement OPP 0.203 vs SAME 0.115; logit OPP coef +0.680 (SE 0.260), |dsteps| coef -0.004 (SE 0.016)

SAME-arm mean(A - B) (should be ~0 by random orientation): q1 +0.080, q3 +0.005, q5 +0.010
