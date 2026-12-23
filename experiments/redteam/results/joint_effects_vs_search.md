# Joint node-FE class effects relative to search (Llama 8B, 70B and 405B pooled)

Written by experiments/redteam/joint_effects_vs_search.py. REPORT.md §5.2 cites the create_repro row (-4.3 pp, z = -8.3); research/notes/redteam_methods.md P.2 has the table.

Node rows 210,384 (search 58,559), nodes 29,622, contexts 4,077.

| Class | Effect vs search (pp) | SE (pp) | z | Node rows |
|---|---|---|---|---|
| create_repro | -4.27 | 0.51 | -8.32 | 34,744 |
| create_other | -3.92 | 0.63 | -6.26 | 2,833 |
| run_python | -3.33 | 1.10 | -3.05 | 4,277 |
| submit | -3.25 | 0.85 | -3.81 | 738 |
| other | -2.23 | 0.59 | -3.80 | 7,195 |
| edit | -1.16 | 0.61 | -1.92 | 54,727 |
| shell_inspect | -0.65 | 0.28 | -2.30 | 17,096 |
| run_tests | +0.20 | 1.43 | +0.14 | 288 |
| navigate | +0.24 | 0.38 | +0.63 | 29,927 |

Per-class contrasts (class vs its siblings at the same node), for comparison:

- create_repro: -3.24 pp, z -7.1
- search: +1.23 pp, z +5.2
- navigate: +0.81 pp, z +2.2
