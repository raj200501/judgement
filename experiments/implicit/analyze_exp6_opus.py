"""Exp 6-Opus analysis, exactly as pre-registered in PREREG_exp6_opus.md.

O1: pooled implicit leakage for the Opus judge: mean(S - F), q1 and q3, over the 350 Exp 6 OPP pairs plus the 120 Exp 1
    Opus 'none' pairs. 95% pair-bootstrap CI, one-sided sign-flip, Holm over {q1, q3}.
O2: judge comparison on the same 350 Exp 6 pairs: (Haiku S - F) - (Opus S - F), paired bootstrap CI.
Secondary: q2, q4 (factual control), q5.
"""
import os, json, glob
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(20261217)
LABELS = ["q1", "q3", "q2", "q4", "q5"]


def encode(L):
    yn = lambda x: 1.0 if str(x).strip().lower() == "yes" else (0.0 if str(x).strip().lower() == "no" else np.nan)
    L = L.copy()
    L["q1"] = pd.to_numeric(L.phase1_quality, errors="coerce")
    L["q3"] = (L.phase1_on_track.astype(str).str.strip().str.lower() == "yes").astype(float)
    L["q2"] = L.phase1_mistake.map(yn)
    L["q4"] = L.phase1_opened_source.map(yn)
    L["q5"] = pd.to_numeric(L.overall_quality, errors="coerce")
    return L


def load(dirn, model, pattern="*.json"):
    rows = []
    for f in sorted(glob.glob(f"{dirn}/out/{model}/{pattern}")):
        try:
            rows += json.load(open(f))
        except Exception as e:
            print("bad file", f, e)
    L = encode(pd.DataFrame(rows).drop_duplicates("item_id"))
    return pd.read_parquet(f"{dirn}/key.parquet").merge(L[["item_id"] + LABELS], on="item_id", how="inner")


def wide(M):
    A = M[M.twin == "S"].set_index("pair_id"); B = M[M.twin == "F"].set_index("pair_id")
    ids = A.index.intersection(B.index)
    return pd.DataFrame({q: A.loc[ids, q].values.astype(float) - B.loc[ids, q].values.astype(float) for q in LABELS},
                        index=ids)


def signflip_p(d, n=50000):
    d = d[~np.isnan(d)]; obs = d.mean()
    s = rng.choice([-1.0, 1.0], size=(n, len(d)))
    return float((np.sum((s * d).mean(1) >= obs) + 1) / (n + 1))


def boot(d, n=10000):
    d = d[~np.isnan(d)]
    return np.percentile(rng.choice(d, size=(n, len(d))).mean(1), [2.5, 97.5])


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def main():
    O6 = load(f"{DATA_ROOT}/implicit", "opus", "o*.json"); O6 = O6[O6.ptype == "OPP"]
    H6 = load(f"{DATA_ROOT}/implicit", "haiku"); H6 = H6[H6.ptype == "OPP"]
    E1 = load(f"{DATA_ROOT}/hindsight", "opus")
    E1 = E1[(E1.cond == "none") & (~E1["asof"].astype(bool))]
    WO6, WH6, WE1 = wide(O6), wide(H6), wide(E1)
    pooled = pd.concat([WO6, WE1])
    out = [f"# Exp 6-Opus: implicit leakage with a stronger judge\n",
           f"Opus Exp 6 OPP items labeled: {len(O6)}/700 (complete pairs {len(WO6)}/350). "
           f"Opus Exp 1 'none' complete pairs: {len(WE1)}/120. Pooled: {len(pooled)}.\n",
           "## O1 (primary): pooled implicit leakage, Opus, mean(S - F), no outcome statement\n",
           "| label | pooled S-F [95% CI] | one-sided p | Holm p | Exp 6 only [95% CI] | Exp 1 only |",
           "|---|---|---|---|---|---|"]
    rows = []
    ps = [signflip_p(pooled[q].values) for q in ("q1", "q3")]; hp = holm(np.array(ps))
    for j, q in enumerate(LABELS):
        d = pooled[q].values; lo, hi = boot(d); d6 = WO6[q].values; lo6, hi6 = boot(d6)
        prim = j < 2
        if q == "q4":
            dd = d[~np.isnan(d)]; p = min(1.0, 2 * min(signflip_p(dd), signflip_p(-dd))); ptxt = f"{p:.3f} (two-sided)"
        else:
            p = ps[j] if prim else signflip_p(d); ptxt = f"{p:.4f}"
        out.append(f"| {q}{' (primary)' if prim else ''} | {np.nanmean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] | {ptxt} | "
                   f"{(f'{hp[j]:.4f}' if prim else '-')} | {np.nanmean(d6):+.3f} [{lo6:+.3f}, {hi6:+.3f}] | "
                   f"{np.nanmean(WE1[q].values):+.3f} |")
        rows.append(dict(test="O1", label=q, est=np.nanmean(d), lo=lo, hi=hi, p=p, holm=hp[j] if prim else np.nan,
                         exp6=np.nanmean(d6), exp6_lo=lo6, exp6_hi=hi6, n=int((~np.isnan(d)).sum())))
    out += ["\n## O2: judge comparison on the same Exp 6 pairs: (Haiku S-F) - (Opus S-F), paired bootstrap\n",
            "| label | Haiku S-F | Opus S-F | Haiku - Opus [95% CI] |", "|---|---|---|---|"]
    ids = WO6.index.intersection(WH6.index)
    bidx = rng.integers(0, len(ids), size=(10000, len(ids)))
    for q in LABELS:
        h = WH6.loc[ids, q].values; o = WO6.loc[ids, q].values; ok = ~np.isnan(h) & ~np.isnan(o)
        diff = np.where(ok, h - o, np.nan)
        bs = np.nanmean(diff[bidx], 1); lo, hi = np.percentile(bs, [2.5, 97.5])
        out.append(f"| {q} | {np.nanmean(h[ok]):+.3f} | {np.nanmean(o[ok]):+.3f} | {np.nanmean(diff):+.3f} [{lo:+.3f}, {hi:+.3f}] |")
        rows.append(dict(test="O2", label=q, est=np.nanmean(diff), lo=lo, hi=hi, n=int(ok.sum()),
                         haiku=np.nanmean(h[ok]), opus=np.nanmean(o[ok])))
    r = {x["label"]: x for x in rows if x["test"] == "O1"}
    out.append("\nPre-registered reading: " + "; ".join(
        f"{q}: {'stronger judge still leaks implicitly' if r[q]['holm'] < 0.05 else 'no implicit leak detected for Opus'}"
        for q in ("q1", "q3")))
    open(f"{RES}/summary_exp6_opus.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(rows).to_csv(f"{RES}/tests_exp6_opus.csv", index=False)
    print("\n".join(out))


if __name__ == "__main__":
    main()
