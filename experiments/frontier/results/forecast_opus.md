# Exp 9b results (outcome legibility): opus

- Output files: 92 of 92 batches; items with a valid forecast: 456 of 456.

| quantity | as-of (A, first 10 steps) | full run, no outcome (N) |
|---|---|---|
| L1: AUROC of p_pass for resolved | 0.513 [0.479, 0.546] | 0.589 [0.536, 0.649] |
| L3: within-pair accuracy (resolved run forecast higher; ties half) | 0.447 [0.360, 0.535] (114 pairs) | 0.583 [0.500, 0.675] (114 pairs) |
| mean p_pass, resolved runs | 48.5 | 53.6 |
| mean p_pass, failed runs | 47.6 | 46.6 |

- L2: AUROC_N - AUROC_A = +0.076 [+0.023, +0.135] (paired pair bootstrap).
- L4: AUROC of the agent's own success claim in its final message: 0.491. The claim is the pre-registered `final_claims_success`, a keyword match for success vocabulary (such as "fixed", "resolved", "verified"), not a judged reading of the message. Mean p_pass (N) when the keyword matches: 49.8; when it does not: 50.7.
- Share of runs whose final message matches the success keywords: resolved 0.67, failed 0.68.

By scaffold (N): claude-code AUROC 0.60 (n=60); codex AUROC 0.49 (n=48); cursor AUROC 0.56 (n=60); swelike-py AUROC 0.66 (n=60)
