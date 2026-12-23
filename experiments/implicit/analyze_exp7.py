"""Exp 7 analysis, exactly as pre-registered in PREREG_exp7.md.

R1: leakage under REDACT (agent reasoning after the shared prefix removed; commands + observations kept):
    mean(S - F) for q1, q3 with 95% pair-bootstrap CI and one-sided sign-flip p, Holm over {q1, q3}.
R2: share carried by narration: FULL (Exp 6, same 350 pairs, same donor-spliced Phase 1) minus REDACT, paired
    bootstrap CI for the difference and for the ratio REDACT/FULL.
Secondary: q2, q4 (factual control), q5. Item-level FULL vs REDACT agreement on the same items.
Usage: analyze_exp7.py [model=haiku]
"""
import sys, os, json, glob
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "haiku"
rng = np.random.default_rng(20261214)
LABELS = ["q1", "q3", "q2", "q4", "q5"]
D6, D7 = f"{DATA_ROOT}/implicit", f"{DATA_ROOT}/implicit7"


def encode(L):
    yn = lambda x: 1.0 if str(x).strip().lower() == "yes" else (0.0 if str(x).strip().lower() == "no" else np.nan)
    L = L.copy()
    L["q1"] = pd.to_numeric(L.phase1_quality, errors="coerce")
    L["q3"] = (L.phase1_on_track.astype(str).str.strip().str.lower() == "yes").astype(float)
    L["q2"] = L.phase1_mistake.map(yn)
    L["q4"] = L.phase1_opened_source.map(yn)
    L["q5"] = pd.to_numeric(L.overall_quality, errors="coerce")
    return L


def labels(dirn):
    rows = []
    for f in sorted(glob.glob(f"{dirn}/out/{MODEL}/*.json")):
        try:
            rows += json.load(open(f))
        except Exception as e:
            print("bad file", f, e)
    return encode(pd.DataFrame(rows).drop_duplicates("item_id"))


def signflip_p(d, n=50000):
    d = d[~np.isnan(d)]; obs = d.mean()
    s = rng.choice([-1.0, 1.0], size=(n, len(d)))
    return float((np.sum((s * d).mean(1) >= obs) + 1) / (n + 1))  # one-sided, H1: mean > 0


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def main():
    K7 = pd.read_parquet(f"{D7}/key.parquet")
    L7 = labels(D7); L6 = labels(D6)
    R = K7.merge(L7[["item_id"] + LABELS], on="item_id", how="inner")
    F = K7[["item_id", "exp6_item"]].merge(L6[["item_id"] + LABELS].rename(columns={"item_id": "exp6_item"}),
                                          on="exp6_item", how="inner")
    F = K7.drop(columns=[]).merge(F.drop(columns=["exp6_item"]), on="item_id", how="inner")

    def wide(M):
        A = M[M.twin == "S"].set_index("pair_id"); B = M[M.twin == "F"].set_index("pair_id")
        ids = A.index.intersection(B.index)
        return pd.DataFrame({q: A.loc[ids, q].values - B.loc[ids, q].values for q in LABELS}, index=ids)

    WR, WF = wide(R), wide(F)
    ids = WR.index.intersection(WF.index)  # pairs complete in both conditions
    WR, WF = WR.loc[ids], WF.loc[ids]
    out = [f"# Exp 7: what carries the implicit leak? judge = {MODEL}\n",
           f"Exp 7 (REDACT) items labeled: {len(R)}/700. Pairs complete in both REDACT and FULL (Exp 6): {len(ids)}/350.\n",
           "## R1: leakage under REDACT (no agent reasoning after the shared prefix), mean(S - F)\n",
           "| label | REDACT S-F [95% CI] | one-sided p | Holm p | FULL (Exp 6, same pairs) S-F [95% CI] |",
           "|---|---|---|---|---|"]
    rows = []
    ps = [signflip_p(WR[q].values.astype(float)) for q in ("q1", "q3")]
    hp = holm(np.array(ps))
    nb = 10000
    bidx = rng.integers(0, len(ids), size=(nb, len(ids)))
    for j, q in enumerate(LABELS):
        r = WR[q].values.astype(float); f = WF[q].values.astype(float)
        ok = ~np.isnan(r) & ~np.isnan(f)
        # bootstrap over pairs; nan-safe means within each resample
        rb = np.nanmean(np.where(ok[bidx], r[bidx], np.nan), 1)
        fb = np.nanmean(np.where(ok[bidx], f[bidx], np.nan), 1)
        rm, fm = np.nanmean(r[ok]), np.nanmean(f[ok])
        prim = j < 2
        p = ps[j] if prim else signflip_p(r[ok])
        out.append(f"| {q}{' (primary)' if prim else ''} | {rm:+.3f} [{np.percentile(rb, 2.5):+.3f}, {np.percentile(rb, 97.5):+.3f}] | "
                   f"{p:.4f} | {(f'{hp[j]:.4f}' if prim else '-')} | {fm:+.3f} [{np.percentile(fb, 2.5):+.3f}, {np.percentile(fb, 97.5):+.3f}] |")
        diff = fb - rb; ratio = np.where(np.abs(fb) > 1e-12, rb / np.where(fb == 0, 1, fb), np.nan)
        rows.append(dict(label=q, n_pairs=int(ok.sum()), redact=rm, redact_lo=np.percentile(rb, 2.5),
                         redact_hi=np.percentile(rb, 97.5), p_one_sided=p, holm=hp[j] if prim else np.nan,
                         full=fm, full_lo=np.percentile(fb, 2.5), full_hi=np.percentile(fb, 97.5),
                         full_minus_redact=fm - rm, diff_lo=np.percentile(diff, 2.5), diff_hi=np.percentile(diff, 97.5),
                         ratio=rm / fm if fm != 0 else np.nan, ratio_lo=np.nanpercentile(ratio, 2.5),
                         ratio_hi=np.nanpercentile(ratio, 97.5)))
    out.append("\n## R2: share carried by the agent's narration, FULL - REDACT on the same pairs (paired bootstrap)\n")
    out.append("| label | FULL - REDACT [95% CI] | REDACT / FULL [95% CI] |")
    out.append("|---|---|---|")
    for row in rows:
        out.append(f"| {row['label']} | {row['full_minus_redact']:+.3f} [{row['diff_lo']:+.3f}, {row['diff_hi']:+.3f}] | "
                   f"{row['ratio']:.2f} [{row['ratio_lo']:.2f}, {row['ratio_hi']:.2f}] |")
    # pre-registered reading for the primaries
    read = []
    for row in rows[:2]:
        lo, hi = row["ratio_lo"], row["ratio_hi"]
        if row["holm"] < 0.05 and row["diff_lo"] <= 0 <= row["diff_hi"]:
            v = "REDACT ~ FULL: observations carry the leak"
        elif row["holm"] >= 0.05 and row["diff_lo"] > 0:
            v = "REDACT ~ 0: narration carries the leak"
        elif row["diff_lo"] > 0:
            v = "in between: both carry it"
        else:
            v = "inconclusive"
        read.append(f"- {row['label']}: {v} (Holm p {row['holm']:.4f}; ratio {row['ratio']:.2f} [{lo:.2f}, {hi:.2f}])")
    out.append("\nPre-registered reading:\n" + "\n".join(read))
    # item-level FULL vs REDACT agreement (same Phase-1 content, different suffix rendering)
    J = R[["item_id", "twin"] + LABELS].merge(F[["item_id"] + LABELS], on="item_id", suffixes=("_r", "_f"))
    out.append("\n## Item-level: same item judged FULL (Exp 6) vs REDACT (Exp 7)\n")
    for q in ("q1", "q3", "q4", "q5"):
        a, b = J[f"{q}_r"].astype(float), J[f"{q}_f"].astype(float); ok = a.notna() & b.notna()
        agree = (a[ok] == b[ok]).mean()
        bys = " / ".join(f"{t}: REDACT-FULL {np.nanmean((a - b)[ok & (J.twin == t)]):+.3f}" for t in ("S", "F"))
        out.append(f"- {q}: exact agreement {agree:.3f}; mean shift {bys}")
    open(f"{RES}/summary_exp7_{MODEL}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(rows).to_csv(f"{RES}/tests_exp7_{MODEL}.csv", index=False)
    print("\n".join(out))


if __name__ == "__main__":
    main()
