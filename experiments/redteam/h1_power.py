"""Power target for the implicit channel (H1) of Exp 1, as the methods red team computed it. research/notes/
redteam_methods.md 1.1: "The pair-difference SD for q1 is 0.85, so detecting +0.108 at 80% power needs about 480
pairs". REPORT.md §3.3 cites it as "the red team's power target of about 480" pairs.

Data: the Haiku judge's Exp 1 labels on full-trajectory items with no outcome statement, loaded and coded by
experiments/hindsight/analyze.py. Per pair: Phase-1 quality (q1) of the resolved twin minus that of the failed twin.
Pairs needed for a two-sided paired test at alpha = 0.05 with 80% power to detect the observed mean difference:
n = ((z_0.975 + z_0.80) * SD / mean)^2, the normal approximation. The exact paired t-test answer is printed as a check.

Usage: python -I experiments/redteam/h1_power.py   (writes results/h1_power.md)
"""
import os
import sys

from scipy import stats
from statsmodels.stats.power import TTestPower

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hindsight"))
import analyze as exp1  # noqa: E402  (experiments/hindsight/analyze.py)

ALPHA, POWER = 0.05, 0.80
OUT = os.path.join(HERE, "results", "h1_power.md")


def main():
    M, _ = exp1.load("haiku")
    M["cond_twin"] = M.twin + "_" + M.cond
    d = exp1.pair_contrast(M[~M["asof"].astype(bool)], "q1_quality", "H1_implicit").dropna()
    mean, sd = d.mean(), d.std()
    n_z = ((stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(POWER)) * sd / mean) ** 2
    n_t = TTestPower().solve_power(effect_size=mean / sd, alpha=ALPHA, power=POWER, alternative="two-sided")
    lines = [f"- Pairs: {len(d)}. H1 q1 (S - F, no outcome stated): mean {mean:+.3f}, pair-difference SD {sd:.3f}.",
             f"- Pairs needed to detect the mean at 80% power, two-sided alpha 0.05 (normal approximation): {n_z:.1f}.",
             f"- Check, exact paired t-test: {n_t:.1f}."]
    print("\n".join(lines))
    with open(OUT, "w") as fh:
        fh.write("# Power target for the Exp 1 implicit channel (H1)\n\n"
                 "Written by experiments/redteam/h1_power.py. REPORT.md §3.3 cites \"the red team's power target of "
                 "about 480\" pairs (research/notes/redteam_methods.md 1.1).\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
