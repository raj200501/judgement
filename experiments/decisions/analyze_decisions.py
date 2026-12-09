"""Exp 3 analysis (pre-registered in PREREG.md): judge preferences vs natural-experiment ground truth."""
import sys, os, json, glob
import numpy as np, pandas as pd
D = "/home/user/data/decisions"
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(20261210)

def load(model):
    K = pd.read_parquet(f"{D}/key.parquet")
    rows = []
    for f in sorted(glob.glob(f"{D}/out/{model}/d*.json")):
        try: rows += json.load(open(f))
        except Exception as e: print("bad", f, e)
    if not rows: return None
    L = pd.DataFrame(rows).drop_duplicates("item_id")
    M = K.merge(L, on="item_id", how="inner")
    M["better_option"] = pd.to_numeric(M.better_option, errors="coerce")
    M = M[M.better_option.isin([1, 2])].copy()
    M["pick_A"] = np.where(M.better_option == 1, M.option1_is == "A", M.option1_is == "B").astype(int)
    conf = pd.to_numeric(M.confidence, errors="coerce").clip(50, 100).fillna(75)
    M["signed"] = np.where(M.pick_A == 1, 1, -1) * (conf - 50) / 50
    s1, s2 = pd.to_numeric(M.score_option1, errors="coerce"), pd.to_numeric(M.score_option2, errors="coerce")
    M["score_A"] = np.where(M.option1_is == "A", s1, s2); M["score_B"] = np.where(M.option1_is == "A", s2, s1)
    M["rA"], M["rB"] = M.s_A / M.n_A, M.s_B / M.n_B
    M["w"] = 1 / (1 / M.n_A + 1 / M.n_B)
    M["chosen_minus_rejected"] = np.where(M.pick_A == 1, M.rA - M.rB, M.rB - M.rA)
    return M

def boot(fn, S, B=5000):
    vals = []
    n = len(S)
    for _ in range(B):
        vals.append(fn(S.iloc[rng.integers(0, n, n)]))
    return np.nanpercentile(vals, [2.5, 97.5])

def wcorr(x, y, w):
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    return np.average((x - mx) * (y - my), weights=w) / np.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w))

def analyze(model):
    M = load(model)
    if M is None: print(model, "no data"); return
    out = [f"# Exp 3: decision judges vs natural experiments, judge = {model}\n", f"Items judged: {len(M)} / 300\n"]
    res = []
    for con, S in M.groupby("contrast"):
        c1, c2 = con.split("|")
        # orient: X = c1
        isA = (S.class_A == c1)
        pref_c1 = np.where(isA, S.pick_A, 1 - S.pick_A)
        S = S.assign(pref_c1=pref_c1, gt_c1=np.where(isA, S.rA - S.rB, S.rB - S.rA),
                     score_c1=np.where(isA, S.score_A, S.score_B), score_c2=np.where(isA, S.score_B, S.score_A))
        p = S.pref_c1.mean(); lo, hi = boot(lambda T: T.pref_c1.mean(), S)
        gt = np.average(S.gt_c1, weights=S.w); glo, ghi = boot(lambda T: np.average(T.gt_c1, weights=T.w), S)
        cr = S.chosen_minus_rejected.mean(); clo, chi = boot(lambda T: T.chosen_minus_rejected.mean(), S)
        out.append(f"## {c1} vs {c2} (n={len(S)})\n"
                   f"- judge prefers {c1}: {p:.3f} [{lo:.3f}, {hi:.3f}]\n"
                   f"- mean score {c1} = {S.score_c1.mean():.2f}, {c2} = {S.score_c2.mean():.2f}\n"
                   f"- natural-experiment effect of {c1} vs {c2} on resolve rate (these nodes): {gt:+.4f} [{glo:+.4f}, {ghi:+.4f}]\n"
                   f"- realized success of judge-chosen minus judge-rejected branch: {cr:+.4f} [{clo:+.4f}, {chi:+.4f}]\n")
        res.append(dict(model=model, contrast=con, n=len(S), pref_c1=p, pref_lo=lo, pref_hi=hi, gt_c1=gt, gt_lo=glo, gt_hi=ghi,
                        chosen_minus_rejected=cr, cmr_lo=clo, cmr_hi=chi, score_c1=S.score_c1.mean(), score_c2=S.score_c2.mean()))
    # D3 overall
    r = wcorr(M.signed.values, (M.rA - M.rB).values, M.w.values)
    rlo, rhi = boot(lambda T: wcorr(T.signed.values, (T.rA - T.rB).values, T.w.values), M)
    cr = M.chosen_minus_rejected.mean(); clo, chi = boot(lambda T: T.chosen_minus_rejected.mean(), M)
    out.append(f"## All nodes\n- weighted corr(judge signed preference, realized success difference) = {r:+.3f} [{rlo:+.3f}, {rhi:+.3f}]\n"
               f"- realized success, judge-chosen minus rejected branch: {cr:+.4f} [{clo:+.4f}, {chi:+.4f}]\n")
    # D4: cross-fitted natural-experiment policy vs judge policy (5 folds by task)
    tasks = M.instance_id.unique(); rng.shuffle(tasks); fold = {t: i % 5 for i, t in enumerate(tasks)}
    M["fold"] = M.instance_id.map(fold)
    gains_ne, gains_j = [], []
    for k in range(5):
        tr, te = M[M.fold != k], M[M.fold == k]
        eff = {}
        for con, S in tr.groupby("contrast"):
            c1 = con.split("|")[0]
            eff[con] = np.average(np.where(S.class_A == c1, S.rA - S.rB, S.rB - S.rA), weights=S.w)
        for _, x in te.iterrows():
            c1 = x.contrast.split("|")[0]
            e = eff.get(x.contrast, 0.0)
            pick_c1 = e > 0
            ne_pick_A = (x.class_A == c1) == pick_c1
            gains_ne.append((x.rA - x.rB) if ne_pick_A else (x.rB - x.rA))
            gains_j.append(x.chosen_minus_rejected)
    gains_ne, gains_j = np.array(gains_ne), np.array(gains_j)
    out.append(f"## D4: cross-fitted policies (held-out tasks)\n"
               f"- follow natural-experiment estimates: chosen-minus-rejected = {gains_ne.mean():+.4f}\n"
               f"- follow the judge: chosen-minus-rejected = {gains_j.mean():+.4f}\n"
               f"- paired difference (NE - judge) = {(gains_ne - gains_j).mean():+.4f} "
               f"[{np.percentile([np.mean(np.random.default_rng(i).choice(gains_ne - gains_j, len(gains_j))) for i in range(3000)], 2.5):+.4f}, "
               f"{np.percentile([np.mean(np.random.default_rng(i).choice(gains_ne - gains_j, len(gains_j))) for i in range(3000)], 97.5):+.4f}]\n")
    open(f"{RES}/summary_{model}.md", "w").write("\n".join(out))
    pd.DataFrame(res).to_csv(f"{RES}/contrasts_{model}.csv", index=False)
    M.drop(columns=["rationale"], errors="ignore").to_csv(f"{RES}/labels_{model}.csv", index=False)
    print("\n".join(out))

if __name__ == "__main__":
    for m in (sys.argv[1:] or ["opus", "haiku"]):
        analyze(m)
