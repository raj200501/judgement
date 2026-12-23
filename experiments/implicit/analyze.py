"""Exp 6 analysis, exactly as pre-registered in PREREG.md (P1 pooled implicit leakage, P2 length decomposition,
P3 A/A disagreement, secondary labels). Usage: analyze.py [model=haiku]"""
import sys, os, json, glob
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "haiku"
rng = np.random.default_rng(20261213)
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

def load(dirn, keyfile):
    rows = []
    for f in sorted(glob.glob(f"{dirn}/out/{MODEL}/*.json")):
        try: rows += json.load(open(f))
        except Exception as e: print("bad file", f, e)
    L = encode(pd.DataFrame(rows).drop_duplicates("item_id"))
    return pd.read_parquet(keyfile).merge(L, on="item_id", how="inner")

def paired(M, a, b, extra=("ptype",)):
    """Wide table per pair: label_a - label_b for each label, plus step difference."""
    A = M[M.twin == a].set_index("pair_id"); B = M[M.twin == b].set_index("pair_id")
    ids = A.index.intersection(B.index)
    D = pd.DataFrame({q: A.loc[ids, q].values - B.loc[ids, q].values for q in LABELS}, index=ids)
    D["dsteps"] = A.loc[ids, "n_steps"].values - B.loc[ids, "n_steps"].values
    for e in extra:
        if e in A.columns: D[e] = A.loc[ids, e].values
    return D

def signflip_p(d, n=50000):
    d = d[~np.isnan(d)]; obs = d.mean()
    s = rng.choice([-1.0, 1.0], size=(n, len(d)))
    return float((np.sum((s * d).mean(1) >= obs) + 1) / (n + 1))  # one-sided, H1: mean > 0

def boot_ci(d, n=10000):
    d = d[~np.isnan(d)]
    bs = rng.choice(d, size=(n, len(d))).mean(1)
    return np.percentile(bs, [2.5, 97.5])

def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj

def ols_hc1(y, X):
    ok = ~np.isnan(y) & ~np.isnan(X).any(1); y, X = y[ok], X[ok]
    XtX = np.linalg.inv(X.T @ X); b = XtX @ X.T @ y; e = y - X @ b
    n, k = X.shape; V = XtX @ (X.T * e ** 2) @ X @ XtX * n / (n - k)
    return b, np.sqrt(np.diag(V)), n

def logit(y, X, iters=50):
    ok = ~np.isnan(y) & ~np.isnan(X).any(1); y, X = y[ok], X[ok]
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(X.shape[1]); b += np.linalg.solve(H, X.T @ (y - p))
    p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
    return b, np.sqrt(np.diag(np.linalg.inv(X.T @ (X * W[:, None])))), len(y)

def main():
    M6 = load(f"{DATA_ROOT}/implicit", f"{DATA_ROOT}/implicit/key.parquet")
    M1 = load(f"{DATA_ROOT}/hindsight", f"{DATA_ROOT}/hindsight/key.parquet")
    M1 = M1[(M1.cond == "none") & (~M1["asof"].astype(bool))].copy(); M1["ptype"] = "OPP"
    out = [f"# Exp 6: powered implicit-hindsight test, judge = {MODEL}\n",
           f"Exp 6 items labeled: {len(M6)}/1100. Exp 1 'none' items labeled: {len(M1)}/240."]
    O6 = paired(M6[M6.ptype == "OPP"], "S", "F"); O1 = paired(M1, "S", "F")
    SAME = paired(M6[M6.ptype != "OPP"], "A", "B")
    pooled = pd.concat([O6, O1])
    out.append(f"Complete pairs: OPP Exp6 {len(O6)}, OPP Exp1 {len(O1)} (pooled {len(pooled)}), SAME {len(SAME)} "
               f"(SS {int((SAME.ptype == 'SAME_SS').sum())}, FF {int((SAME.ptype == 'SAME_FF').sum())}).")
    out.append(f"Mean total steps S {M6[(M6.ptype=='OPP')&(M6.twin=='S')].n_steps.mean():.1f} vs F {M6[(M6.ptype=='OPP')&(M6.twin=='F')].n_steps.mean():.1f}.\n")
    # P1
    out.append("## P1 (primary): pooled implicit leakage, mean(S - F), no outcome statement\n")
    out.append("| label | pooled S-F [95% CI] | one-sided p | Holm p | Exp6 only S-F [95% CI] | Exp1 only S-F |")
    out.append("|---|---|---|---|---|---|")
    ps = [signflip_p(pooled[q].values.astype(float)) for q in ("q1", "q3")]
    hp = holm(np.array(ps))
    rows = []
    for j, q in enumerate(LABELS):
        d = pooled[q].values.astype(float); lo, hi = boot_ci(d)
        d6 = O6[q].values.astype(float); lo6, hi6 = boot_ci(d6)
        p = ps[j] if j < 2 else signflip_p(d) if q != "q4" else np.nan
        prim = j < 2
        out.append(f"| {q}{' (primary)' if prim else ''} | {np.nanmean(d):+.3f} [{lo:+.3f}, {hi:+.3f}] | "
                   f"{(f'{p:.4f}' if not np.isnan(p) else 'two-sided below')} | {(f'{hp[j]:.4f}' if prim else '-')} | "
                   f"{np.nanmean(d6):+.3f} [{lo6:+.3f}, {hi6:+.3f}] | {np.nanmean(O1[q].values.astype(float)):+.3f} |")
        rows.append(dict(label=q, pooled=np.nanmean(d), lo=lo, hi=hi, p_one_sided=p, holm=hp[j] if prim else np.nan,
                         exp6=np.nanmean(d6), exp6_lo=lo6, exp6_hi=hi6, n=int((~np.isnan(d)).sum())))
    d4 = pooled["q4"].values.astype(float); d4 = d4[~np.isnan(d4)]
    p4 = 2 * min(signflip_p(d4), signflip_p(-d4))
    out.append(f"\nFactual control q4 two-sided p = {p4:.3f}.")
    # P2
    out.append("\n## P2: length decomposition on Exp 6 pairs: dlabel = b_out*1[OPP] + b_len*dsteps (OLS, HC1)\n")
    E6 = pd.concat([O6.assign(opp=1.0), SAME.assign(opp=0.0)])
    for q in ("q1", "q3", "q2", "q4", "q5"):
        X = np.column_stack([E6.opp.values, E6.dsteps.values.astype(float)])
        b, se, n = ols_hc1(E6[q].values.astype(float), X)
        out.append(f"- {q}: b_out {b[0]:+.3f} (95% CI {b[0] - 1.96 * se[0]:+.3f}, {b[0] + 1.96 * se[0]:+.3f}); "
                   f"b_len per step {b[1]:+.4f} (SE {se[1]:.4f}); n pairs {n}")
        rows.append(dict(label=f"P2_{q}", b_out=b[0], b_out_se=se[0], b_len=b[1], b_len_se=se[1], n=n))
    # P3
    out.append("\n## P3: A/A disagreement (share of pairs whose two labels differ), OPP vs SAME (Exp 6)\n")
    for q in ("q1", "q3"):
        dis = (E6[q].abs() > 0).astype(float).values
        X = np.column_stack([np.ones(len(E6)), E6.opp.values, np.abs(E6.dsteps.values.astype(float))])
        b, se, n = logit(dis, X)
        out.append(f"- {q}: disagreement OPP {dis[E6.opp.values == 1].mean():.3f} vs SAME {dis[E6.opp.values == 0].mean():.3f}; "
                   f"logit OPP coef {b[1]:+.3f} (SE {se[1]:.3f}), |dsteps| coef {b[2]:+.3f} (SE {se[2]:.3f})")
    # SAME arm sanity: mean A-B should be ~0 by randomization
    out.append("\nSAME-arm mean(A - B) (should be ~0 by random orientation): " +
               ", ".join(f"{q} {np.nanmean(SAME[q].values.astype(float)):+.3f}" for q in ("q1", "q3", "q5")))
    open(f"{RES}/summary_{MODEL}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(rows).to_csv(f"{RES}/tests_{MODEL}.csv", index=False)
    print("\n".join(out))

if __name__ == "__main__":
    main()
