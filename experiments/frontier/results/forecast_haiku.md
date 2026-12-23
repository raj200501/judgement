# Exp 9b results (outcome legibility): haiku

- Output files: 92 of 92 batches; items with a valid forecast: 456 of 456.

| quantity | as-of (A, first 10 steps) | full run, no outcome (N) |
|---|---|---|
| L1: AUROC of p_pass for resolved | 0.501 [0.455, 0.546] | 0.438 [0.391, 0.486] |
| L3: within-pair accuracy (resolved run forecast higher; ties half) | 0.491 [0.412, 0.570] (114 pairs) | 0.395 [0.311, 0.482] (114 pairs) |
| mean p_pass, resolved runs | 33.6 | 48.2 |
| mean p_pass, failed runs | 32.9 | 50.9 |

- L2: AUROC_N - AUROC_A = -0.063 [-0.127, +0.002] (paired pair bootstrap).
- L4: AUROC of the agent's own success claim in its final message: 0.491. The claim is the pre-registered `final_claims_success`, a keyword match for success vocabulary (such as "fixed", "resolved", "verified"), not a judged reading of the message. Mean p_pass (N) when the keyword matches: 51.1; when it does not: 46.3.
- Share of runs whose final message matches the success keywords: resolved 0.67, failed 0.68.

By scaffold (N): claude-code AUROC 0.44 (n=60); codex AUROC 0.40 (n=48); cursor AUROC 0.40 (n=60); swelike-py AUROC 0.51 (n=60)
