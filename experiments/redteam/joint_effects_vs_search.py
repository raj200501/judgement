"""Joint node-FE effects of the next-action class relative to search, at the Llama SWE-agent branch nodes (8B, 70B and
405B pooled). This is the red team's estimate in research/notes/redteam_methods.md P.2, cited in REPORT.md §5.2:
"Pooled over Llama 8B, 70B and 405B: -4.3 pp, z = -8.3" for create_repro.

One regression of the outcome on all class dummies with node fixed effects, on all 210,384 node rows (the pilot's
nodes, see nodes.py), with search as the reference class. Standard errors are CR0, clustered by context (task x model).
The per-class contrasts (each class against its siblings, as in pilot §8) are printed for comparison.

Usage: python -I experiments/redteam/joint_effects_vs_search.py   (writes results/joint_effects_vs_search.md)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from nodes import load_runs, node_rows  # noqa: E402
from hindsight_audit.natural_experiments import joint_effects  # noqa: E402

REF = "search"
OUT = os.path.join(HERE, "results", "joint_effects_vs_search.md")


def main():
    per_class, R = node_rows(load_runs())
    others = [c for c in R.cls.value_counts().index if c != REF]
    X = np.column_stack([(R.cls == c).astype(float).values for c in others])
    X = X - pd.DataFrame(X).groupby(R.node.values).transform("mean").values
    y = (R.y - R.groupby("node").y.transform("mean")).values
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    U = pd.DataFrame(X * (y - X @ b)[:, None]).groupby(pd.factorize(R.group)[0]).sum().values
    se = np.sqrt(np.diag(XtX_inv @ (U.T @ U) @ XtX_inv))
    # search is the most frequent class, so hindsight_audit's joint_effects (reference = most frequent) gives the same b
    je = joint_effects(R)
    assert je[REF] == 0.0 and np.allclose(b, [je[c] for c in others], atol=1e-12)
    t = pd.DataFrame(dict(cls=others, effect_pp=100 * b, se_pp=100 * se, z=b / se,
                          n_rows=[int((R.cls == c).sum()) for c in others])).sort_values("effect_pp")
    lines = [f"Node rows {len(R):,} (search {int((R.cls == REF).sum()):,}), nodes {R.node.nunique():,}, "
             f"contexts {R.group.nunique():,}.", "",
             "| Class | Effect vs search (pp) | SE (pp) | z | Node rows |", "|---|---|---|---|---|"]
    lines += [f"| {r.cls} | {r.effect_pp:+.2f} | {r.se_pp:.2f} | {r.z:+.2f} | {r.n_rows:,} |" for r in t.itertuples()]
    lines += ["", "Per-class contrasts (class vs its siblings at the same node), for comparison:", ""]
    pc = per_class.set_index("action_class")
    lines += [f"- {c}: {100 * pc.effect[c]:+.2f} pp, z {pc.z[c]:+.1f}" for c in ("create_repro", "search", "navigate")]
    print("\n".join(lines))
    with open(OUT, "w") as fh:
        fh.write("# Joint node-FE class effects relative to search (Llama 8B, 70B and 405B pooled)\n\n"
                 "Written by experiments/redteam/joint_effects_vs_search.py. REPORT.md §5.2 cites the create_repro row "
                 "(-4.3 pp, z = -8.3); research/notes/redteam_methods.md P.2 has the table.\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
