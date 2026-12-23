# Exp 9c results (legibility of the final patch): opus

- Output files: 46 of 46 batches; items with a valid forecast: 228 of 228.
- P1: AUROC of p_pass for resolved: 0.673 [0.620, 0.731] (pair bootstrap, 2000 draws).
- P2: within-pair accuracy (resolved run forecast higher; ties half): 0.715 (114 pairs).
- P3: AUROC_patch - AUROC_N (Exp 9b, whole rendered run, same judge; N AUROC on these runs 0.589): +0.084 [+0.019, +0.155] (paired pair bootstrap).
- Mean p_pass: resolved 56.5, failed 42.0.
- The empty-patch run (failed): p_pass 2.
- Without it: AUROC 0.670.

By scaffold: claude-code AUROC 0.66 (n=60); codex AUROC 0.69 (n=48); cursor AUROC 0.69 (n=60); swelike-py AUROC 0.65 (n=60)
