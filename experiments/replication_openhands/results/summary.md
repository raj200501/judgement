# Exp 5: branch-point natural experiments, Qwen3-Coder/OpenHands vs Llama-3.1-70B/SWE-agent

Effects are resolve-rate differences between sibling branches at nodes with identical history, weighted by 1/(1/n_X+1/n_Y), 95% CIs from a task-cluster bootstrap (10,000 draws). One-sided p for R1 = bootstrap share >= 0.

OpenHands runs: 67074, tasks 6306, contexts 6327, resolve rate 0.479, iteration-limit exits 0.089

### OpenHands (Qwen3-Coder-480B): history key = `exact`

Decision nodes: 961 over 950 tasks; by depth: {0: 935, 1: 23, 2: 3}
Top-2 class pairs: shell_inspect|think 938, navigate|shell_inspect 18, navigate|think 4, navigate|search 1
- navigate - search [top2]: +20.0pp [+20.0, +20.0] (nodes 1, tasks 1)
- navigate - search [any]: +20.0pp [+20.0, +20.0] (nodes 1, tasks 1)
- navigate - shell_inspect [top2]: +4.5pp [+0.0, +9.5] (nodes 18, tasks 18)
- navigate - shell_inspect [any]: +4.5pp [+0.0, +9.6] (nodes 18, tasks 18)
- think - shell_inspect [top2]: -0.1pp [-0.9, +0.8] (nodes 938, tasks 936)
- think - shell_inspect [any]: -0.1pp [-0.9, +0.8] (nodes 938, tasks 936)
- think - navigate [top2]: +9.8pp [+0.0, +30.7] (nodes 4, tasks 4)
- think - navigate [any]: +9.8pp [+0.0, +30.7] (nodes 4, tasks 4)

### OpenHands (Qwen3-Coder-480B): history key = `ao`

Decision nodes: 2619 over 2300 tasks; by depth: {0: 935, 1: 146, 2: 227, 3: 145, 4: 962, 5: 160, 6: 34, 7: 7, 8: 2, 10: 1}
Top-2 class pairs: shell_inspect|think 978, navigate|shell_inspect 510, navigate|run_tests 215, run_tests|shell_inspect 177, search|shell_inspect 150, run_python|search 106, run_tests|search 94, navigate|search 93, navigate|think 86, run_python|run_tests 76
- create_repro - search [top2]: +0.0pp [+0.0, +0.0] (nodes 1, tasks 1)
- create_repro - search [any]: +15.6pp [+0.0, +33.3] (nodes 2, tasks 2)
- navigate - search [top2]: +0.0pp [-2.2, +2.3] (nodes 93, tasks 93)
- navigate - search [any]: -0.4pp [-2.6, +1.8] (nodes 109, tasks 109)
- search - shell_inspect [top2]: +2.2pp [+0.1, +4.6] (nodes 150, tasks 149)
- search - shell_inspect [any]: +2.1pp [+0.2, +4.2] (nodes 174, tasks 173)
- navigate - shell_inspect [top2]: +0.5pp [-0.7, +1.8] (nodes 510, tasks 496)
- navigate - shell_inspect [any]: +0.3pp [-0.9, +1.6] (nodes 535, tasks 521)
- think - shell_inspect [top2]: -0.1pp [-0.9, +0.7] (nodes 978, tasks 955)
- think - shell_inspect [any]: -0.1pp [-1.0, +0.7] (nodes 986, tasks 963)
- think - navigate [top2]: +0.7pp [-1.7, +3.1] (nodes 86, tasks 85)
- think - navigate [any]: +0.6pp [-1.7, +2.8] (nodes 95, tasks 94)
- run_python - search [top2]: -0.3pp [-3.5, +2.9] (nodes 106, tasks 103)
- run_python - search [any]: -0.5pp [-3.5, +2.5] (nodes 117, tasks 114)

### Llama-3.1-70B SWE-agent (same class-grouped method): history key = `ao`

Decision nodes: 2549 over 1863 tasks; by depth: {0: 1490, 1: 134, 2: 331, 3: 437, 4: 80, 5: 56, 6: 11, 7: 7, 8: 1, 9: 2}
Top-2 class pairs: search|shell_inspect 907, navigate|search 474, create_repro|search 394, edit|navigate 139, create_repro|other 135, edit|search 92, create_other|create_repro 76, other|search 71, create_other|search 45, navigate|shell_inspect 40
- create_repro - search [top2]: -4.4pp [-6.2, -2.8] (nodes 394, tasks 390)
- create_repro - search [any]: -4.5pp [-6.0, -3.0] (nodes 517, tasks 510)
- create_repro - navigate [top2]: +0.4pp [+0.0, +1.1] (nodes 8, tasks 8)
- create_repro - navigate [any]: -9.7pp [-15.6, -4.3] (nodes 66, tasks 66)
- create_repro - shell_inspect [top2]: -4.3pp [-10.8, +0.1] (nodes 26, tasks 26)
- create_repro - shell_inspect [any]: -3.7pp [-5.8, -1.6] (nodes 229, tasks 229)
- navigate - search [top2]: -0.3pp [-2.0, +1.5] (nodes 474, tasks 401)
- navigate - search [any]: +0.1pp [-1.5, +1.6] (nodes 621, tasks 519)
- search - shell_inspect [top2]: +0.6pp [-0.3, +1.5] (nodes 907, tasks 817)
- search - shell_inspect [any]: +0.7pp [-0.1, +1.5] (nodes 1205, tasks 1084)
- navigate - shell_inspect [top2]: -2.2pp [-7.1, +1.5] (nodes 40, tasks 35)
- navigate - shell_inspect [any]: +1.9pp [-0.7, +4.5] (nodes 221, tasks 211)
- run_python - search [top2]: -23.6pp [-38.9, +0.0] (nodes 3, tasks 3)
- run_python - search [any]: -13.8pp [-29.2, +2.1] (nodes 14, tasks 14)
- edit - search [top2]: -1.4pp [-5.8, +2.9] (nodes 92, tasks 85)
- edit - search [any]: -2.4pp [-5.9, +1.1] (nodes 138, tasks 122)

## R1 (primary): create_repro - search < 0 on OpenHands
Using action+observation nodes (exact-history n < 30 -> underpowered; secondary definition reported, as pre-registered): +0.0pp [+0.0, +0.0] (nodes 1, tasks 1); one-sided p = 1.0000
- R3 [ao] effect of create_repro (vs search) on iterlimit: +0.167 [+0.167, +0.167] (nodes 1)
- R3 [ao] effect of create_repro (vs search) on n_steps: +4.000 [+4.000, +4.000] (nodes 1)

## R4 held-out calibration and R5 naive dashboard ranking
- oh/exact: held-out slope -0.19 (SE 0.89, rows 11732); joint effects vs search: ; Spearman(NE, naive) = nan; omitted (rare, or present in every run): ['think', 'shell_inspect', 'navigate', 'other']
- oh/ao: held-out slope 0.07 (SE 0.30, rows 28714); joint effects vs search: run_tests -1.0pp (naive within-task 'ever' +9.2pp), run_python -2.1pp (naive within-task 'ever' +0.7pp), other +2.4pp (naive within-task 'ever' +0.5pp); Spearman(NE, naive) = -0.50; omitted (rare, or present in every run): ['shell_inspect', 'think', 'navigate', 'create_repro']
- ll/ao: held-out slope 0.90 (SE 0.12, rows 57637); joint effects vs search: create_repro -4.3pp (naive within-task 'ever' +1.0pp), shell_inspect -0.6pp (naive within-task 'ever' -0.8pp), navigate +0.2pp (naive within-task 'ever' +7.1pp), other -1.9pp (naive within-task 'ever' +6.0pp), edit -2.2pp (naive within-task 'ever' +3.9pp), create_other -4.1pp (naive within-task 'ever' -3.2pp), run_python -4.0pp (naive within-task 'ever' -1.4pp); Spearman(NE, naive) = 0.61; omitted (rare, or present in every run): ['run_tests', 'submit']

## R2 sign agreement (every top-2 class pair with >= 30 nodes in both agents; ao history keys)
- navigate - search: Llama -0.3pp [-2.1, +1.5] (nodes 474, tasks 401) | OpenHands +0.0pp [-2.1, +2.5] (nodes 93, tasks 93)
- navigate - shell_inspect: Llama -2.2pp [-7.1, +1.5] (nodes 40, tasks 35) | OpenHands +0.5pp [-0.7, +1.8] (nodes 510, tasks 496)
- search - shell_inspect: Llama +0.6pp [-0.3, +1.4] (nodes 907, tasks 817) | OpenHands +2.2pp [+0.0, +4.5] (nodes 150, tasks 149)
Same sign: 1/3

## Exploratory: all OpenHands top-2 class pairs with >= 30 nodes (ao)
- shell_inspect - think: +0.1pp [-0.7, +0.9] (nodes 978, tasks 955)
- navigate - shell_inspect: +0.5pp [-0.7, +1.7] (nodes 510, tasks 496)
- navigate - run_tests: +0.8pp [-1.4, +3.2] (nodes 215, tasks 213)
- run_tests - shell_inspect: -0.6pp [-2.5, +1.2] (nodes 177, tasks 174)
- search - shell_inspect: +2.2pp [+0.1, +4.6] (nodes 150, tasks 149)
- run_python - search: -0.3pp [-3.6, +2.8] (nodes 106, tasks 103)
- run_tests - search: -0.5pp [-3.9, +2.8] (nodes 94, tasks 94)
- navigate - search: +0.0pp [-2.1, +2.4] (nodes 93, tasks 93)
- navigate - think: -0.7pp [-3.2, +1.7] (nodes 86, tasks 85)
- run_python - run_tests: -2.9pp [-6.4, +0.2] (nodes 76, tasks 76)
- run_python - shell_inspect: -3.8pp [-7.8, -0.7] (nodes 55, tasks 55)
- Llama ao: at create_repro|search nodes, share of sibling runs choosing create_repro = 0.52
- OpenHands exact: at think|shell_inspect nodes, share of sibling runs choosing think = 0.53
