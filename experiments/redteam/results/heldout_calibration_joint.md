# Held-out calibration, joint estimators (Llama 8B, 70B and 405B pooled)

Written by experiments/redteam/heldout_calibration_joint.py. REPORT.md §5.1, pooled column, cites the joint rows: node FE 0.96 ± 0.23 (pooled fit 0.93 ± 0.11), within-task 0.14 ± 0.08, naive 0.04 ± 0.03. research/notes/redteam_methods.md P.1 has the full table.

Node rows 210,384, nodes 29,622, contexts 4,077; runs 80,036. Folds: 5 by context, seed 1.

| Estimator | Version | Held-out slope, mean ± SD over folds | Pooled slope (context-cluster SE) | Held-out corr, mean |
|---|---|---|---|---|
| node FE | joint | 0.963 ± 0.229 | 0.931 (0.108) | 0.0263 |
| within-task "ever" | joint | 0.140 ± 0.080 | 0.138 (0.038) | 0.0095 |
| naive "ever" | joint | 0.043 ± 0.027 | 0.044 (0.016) | 0.0071 |
| naive rows | joint | 0.060 ± 0.018 | 0.061 (0.025) | 0.0048 |
| node FE | per-class | 0.864 ± 0.237 | 0.831 (0.103) | 0.0245 |
| within-task "ever" | per-class | 0.160 ± 0.076 | 0.160 (0.043) | 0.0093 |
| naive "ever" | per-class | 0.034 ± 0.019 | 0.035 (0.016) | 0.0053 |
| naive rows | per-class | 0.097 ± 0.035 | 0.098 (0.035) | 0.0064 |

hindsight_audit.heldout_calibration on the same nodes and folds (node FE, joint): 0.931 (SE 0.108).
