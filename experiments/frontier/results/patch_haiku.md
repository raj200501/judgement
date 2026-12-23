# Exp 9c results (legibility of the final patch): haiku

- Output files: 46 of 46 batches; items with a valid forecast: 228 of 228.
- P1: AUROC of p_pass for resolved: 0.530 [0.474, 0.586] (pair bootstrap, 2000 draws).
- P2: within-pair accuracy (resolved run forecast higher; ties half): 0.561 (114 pairs).
- P3: AUROC_patch - AUROC_N (Exp 9b, whole rendered run, same judge; N AUROC on these runs 0.438): +0.091 [+0.020, +0.166] (paired pair bootstrap).
- Mean p_pass: resolved 45.1, failed 43.1.
- The empty-patch run (failed): p_pass 1.
- Without it: AUROC 0.525.

By scaffold: claude-code AUROC 0.62 (n=60); codex AUROC 0.49 (n=48); cursor AUROC 0.52 (n=60); swelike-py AUROC 0.50 (n=60)
