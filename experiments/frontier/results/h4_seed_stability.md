# Exp 9 H4 (Haiku): seed stability of the lower bound

Written by experiments/frontier/h4_seed_stability.py. REPORT.md §3.5 and RESULTS.md (H4) cite the number of seeds with the lower bound above 0: 123 of 200 (61.5%; the audit that first ran this check printed the share to two decimals, as 0.61).

- Runs 228, pairs 114. Precision T 0.556 (27 flagged), A 0.387 (31 flagged), T - A +0.168.
- Lower 2.5% bound of T - A over 200 seeds (2000 pair-bootstrap draws each): min -0.0099, median +0.0037, max +0.0172.
- Lower bound above 0 for 123 of 200 seeds (61.5%); exactly 0 for 51 (25.5%); below 0 for 26 (13.0%).
