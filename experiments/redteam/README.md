# Red-team re-analysis scripts

These scripts recompute four numbers in REPORT.md. Three come from the methods red team's re-analysis
(research/notes/redteam_methods.md) and one from an audit's seed check of Exp 9. The original scripts were never
committed. They read their inputs under `$JUDGEMENT_DATA` (default `~/judgement-data`): `derived/nebius_cmdseq.parquet`
for the first two (built by `experiments/pilot/extract_cmdseq.py`) and the restored judge outputs for the last two
(`experiments/raw_outputs/restore.py`). They rebuild every other intermediate.

Run each from the repository root with `python -I <script>`. Each prints its numbers, writes the results file listed
below and takes under 15 seconds.

| Script | Reproduces | Results file | Cited in |
|---|---|---|---|
| heldout_calibration_joint.py | Held-out calibration slopes, Llama 8B, 70B and 405B pooled (29,622 nodes): node FE 0.96 ± 0.23 (pooled fit 0.93 ± 0.11), within-task 0.14 ± 0.08, naive 0.04 ± 0.03 | results/heldout_calibration_joint.md | REPORT.md §5.1, calibration table, pooled column; redteam_methods.md P.1 |
| joint_effects_vs_search.py | Joint node FE against search, the three models pooled: create_repro −4.3 pp, z = −8.3 | results/joint_effects_vs_search.md | REPORT.md §5.2; redteam_methods.md P.2 |
| h1_power.py | Exp 1 power target for H1: about 480 pairs (481 from SD 0.848 and mean +0.108) | results/h1_power.md | REPORT.md §3.3; redteam_methods.md 1.1 |
| ../frontier/h4_seed_stability.py | Exp 9 H4, Haiku: the lower bound is above 0 for 123 of 200 bootstrap seeds (61.5%) | ../frontier/results/h4_seed_stability.md | REPORT.md §3.5; experiments/frontier/RESULTS.md, H4 |

nodes.py is a helper for the first two scripts. It rebuilds the pilot's branch nodes
(experiments/pilot/heldout_branch_validation.py, KEEP_ALL=1) with hindsight_audit.branch_nodes and checks the counts.
