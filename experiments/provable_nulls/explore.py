"""Exploratory (NOT pre-registered) checks used to interpret the pre-registered results.
(a) Power-matched Llama: 5 random S_L runs per task (~frontier run count), E2 Tier-1 NC-FPR over 200 draws.
(b) Mechanism of the negative post-LW-read association in Llama: E2 within exit-status strata.
(c) Frontier E2 NC flags at |z| > 2 (sensitivity of the threshold).
(d) Why the pilot's final_hedge NC vanished: pilot-style final-message labels within final-message strata.
Output: results/exploratory.md
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze import D, estimate, codes  # noqa: E402
from nc_lib import NC1  # noqa: E402

SEED = 20261209


def e2(df, labels):
    t = codes(df.instance_id)
    n = t.max() + 1
    r = estimate(df, labels, "y", t, n, np.ones((1, n)), "within", strata=t)
    return {l: (100 * v["beta"][0], v["beta"][0] / v["se"][0], v["prev"]) for l, v in r.items()}


def main():
    out = ["# Exploratory checks (not pre-registered; see explore.py)\n"]
    L = pd.read_parquet(os.path.join(D, "llama_runs.parquet"))
    S = L[(L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0) & (L.n_write >= 1)].copy()
    S = S[S.instance_id.map(S.groupby("instance_id").size()) >= 4].reset_index(drop=True)
    S["y"] = S.target.astype(float)

    # (a) power-matched subsamples
    S5 = S[S.instance_id.map(S.groupby("instance_id").size()) >= 5].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    fpr, med, nflag = [], [], []
    for _ in range(200):
        key = rng.random(len(S5))
        rk = pd.Series(key).groupby(S5.instance_id).rank(method="first")
        sub = S5[(rk <= 5).values].reset_index(drop=True)
        r = e2(sub, NC1)
        zs = np.array([abs(v[1]) for v in r.values()])
        fpr.append((zs > 3).mean())
        nflag.append((zs > 3).sum())
        med.append(np.median([abs(v[0]) for v in r.values()]))
    out.append("## (a) Power-matched Llama (5 runs per task; %d tasks, %d runs per draw; 200 draws)\n" % (S5.instance_id.nunique(), 5 * S5.instance_id.nunique()))
    out.append(f"Tier-1 NC-FPR (|z|>3): mean {np.mean(fpr):.3f}, 2.5-97.5% of draws [{np.percentile(fpr, 2.5):.3f}, {np.percentile(fpr, 97.5):.3f}]; "
               f"NCs flagged: median {np.median(nflag):.0f}; median |NC beta| mean {np.mean(med):.2f}pp.\n")

    # (b) exit-status strata
    rows = []
    for es, g in S.groupby("exit_status"):
        if len(g) < 500:
            continue
        r = e2(g.reset_index(drop=True), ["nc_post_read_any", "nc_post_view", "nc_post_search", "nc_post_claim_strong", "nc_final_claim_word"])
        for l, (b, z, p) in r.items():
            rows.append(dict(exit_status=es, n=len(g), resolve=round(g.y.mean(), 3), label=l, prev=round(p, 3), beta_pp=round(b, 2), z=round(z, 2)))
    prev = S.groupby("exit_status")[["nc_post_read_any", "nc_final_claim_word"]].mean().round(3)
    out.append("## (b) Llama E2 within exit-status strata\n")
    out.append("Share of runs by exit status: " + S.exit_status.value_counts(normalize=True).round(3).to_dict().__repr__() + "\n")
    out.append("Prevalence by exit status:\n\n" + prev.to_markdown() + "\n")
    out.append(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    # (d) why the pilot's final_hedge NC vanished: pilot-style labels (last-step narration, no last-write restriction)
    from nc_lib import HEDGE_RE, CLAIM_RE
    S["pilot_hedge"] = S.final_narr.str.contains(HEDGE_RE)
    S["pilot_claim"] = S.final_narr.str.contains(CLAIM_RE)
    rows = []
    for name, g in [("all S_L runs", S), ("final step after LW_c", S[S.final_after_lw]), ("final step is/precedes LW_c", S[~S.final_after_lw])]:
        g = g[g.instance_id.map(g.groupby("instance_id").size()) >= 2].reset_index(drop=True)
        r = e2(g, ["pilot_hedge", "pilot_claim"])
        for l, (b, z, p) in r.items():
            rows.append(dict(subset=name, n=len(g), resolve=round(g.y.mean(), 3), label=l, prev=round(p, 3), beta_pp=round(b, 2), z=round(z, 2)))
    out.append("## (d) Pilot-style final-message labels (last step's narration, ignoring the last-write point), Llama E2\n")
    out.append(f"Share of S_L runs whose final step is after LW_c: {S.final_after_lw.mean():.3f}.\n")
    z0 = S[~S.final_after_lw]
    out.append(f"Runs without a post-LW_c final message (Tier-1 final-message NCs coded 0): n={len(z0)}, "
               f"resolve {z0.y.mean():.3f}, exit status {z0.exit_status.value_counts(normalize=True).round(3).to_dict()}.\n")
    out.append(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    # (c) frontier |z|>2
    lab = pd.read_csv(os.path.join(HERE, "results", "labels.csv"))
    fe2 = lab[(lab.dataset == "frontier") & (lab.estimator == "E2") & (lab.group == "NC-tier1")]
    out.append("## (c) Frontier E2 Tier-1 NCs at |z|>2\n")
    out.append(f"{int((fe2.z.abs() > 2).sum())} of {len(fe2)} Tier-1 NCs have |z|>2: " + ", ".join(f"{r.label} ({r.beta_pp:+.2f}pp, z={r.z:.2f})" for r in fe2[fe2.z.abs() > 2].itertuples()) + "\n")
    fr = lab[(lab.dataset == "frontier") & (lab.estimator == "E2") & lab.group.isin(["process", "symptom"])]
    out.append(f"Real behaviors with |z|>2: {int((fr.z.abs() > 2).sum())} of {len(fr)}.\n")
    open(os.path.join(HERE, "results", "exploratory.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
