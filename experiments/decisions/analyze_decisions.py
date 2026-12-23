"""Exp 3 analysis (pre-registered in PREREG.md): judge preferences vs natural-experiment ground truth.

The first sections reproduce the original analysis unchanged (kept for traceability). The "Corrected analysis" section
implements the methods red team's fixes (research/notes/redteam_methods.md 3.1-3.5; every change is listed in
experiments/CORRECTIONS.md):
  - PRIMARY ground truth = leave-representative-out (LRO) branch success rates. The run whose reasoning the option
    shows, and at depth > 0 also the run whose thoughts fill the history (branch A's representative), is excluded from
    its own branch's rate. The original all-runs rates are kept as the secondary ground truth (3.2).
  - everything split by depth 0 vs depth > 0, plus the rate at which judges prefer option A (the larger branch and the
    history donor) by depth (3.3, 3.4);
  - one weighting throughout: the PREREG's precision weights w = 1/(1/n_A + 1/n_B), applied to the natural-experiment
    effect, judge-chosen-minus-rejected and D3, with unweighted means alongside; task-cluster bootstrap as
    pre-registered (3.5);
  - share of uninformative nodes (no success in either branch), which contribute exactly 0 whatever the judge does (3.4).
Usage: python analyze_decisions.py [model ...]   (default: opus haiku)
Writes results/summary_<model>.md (original sections + corrected section), results/contrasts_<model>.csv (original),
results/corrected_<model>.csv (corrected; long format) and results/labels_<model>.csv.
"""
import sys, os, json, glob
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
D = f"{DATA_ROOT}/decisions"
DERIVED = f"{DATA_ROOT}/derived"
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
    out = [f"# Exp 3: decision judges vs natural experiments, judge = {model}\n", f"Items judged: {len(M)} / 300\n",
           "**Headline statistics are in the \"Corrected analysis\" section at the end of this file** (leave-representative-out "
           "ground truth, depth split, matching weights, task-cluster bootstrap; see experiments/CORRECTIONS.md). The "
           "sections before it are the original outputs, kept for traceability. Note two things about them. They use "
           "all-runs ground truth, which includes the outcome of the run whose reasoning the judge read. And their "
           "chosen-minus-rejected lines are unweighted, while the natural-experiment effect next to them is precision-weighted.\n"]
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
    lines, crow, M2 = corrected_analysis(model)
    out += lines
    open(f"{RES}/summary_{model}.md", "w").write("\n".join(out) + "\n")
    pd.DataFrame(res).to_csv(f"{RES}/contrasts_{model}.csv", index=False)
    pd.DataFrame(crow).to_csv(f"{RES}/corrected_{model}.csv", index=False)
    M = M.merge(M2[["item_id", "rep_row_A", "rep_row_B", "y_rep_A", "y_rep_B", "rA_lro", "rB_lro", "w_lro", "cmr_lro"]], on="item_id", how="left")
    M.drop(columns=["rationale"], errors="ignore").to_csv(f"{RES}/labels_{model}.csv", index=False)
    print("\n".join(out))


# =====================================================================================================================
# Corrected analysis (methods red team 3.1-3.5). Own random streams, so the original sections above are unaffected.
# =====================================================================================================================
SEED = 20261210
CB = 10000
CONTRASTS = [("create_repro", "search"), ("navigate", "search"), ("search", "shell_inspect"), ("create_repro", "other")]
PER_CONTRAST = 75


def representatives(K):
    """Run rows and outcomes of the two representatives of every item: rows_A[0] and rows_B[0] of its decision node.
    Their reasoning is shown in the options, and at depth > 0 rows_A[0] also supplies the history's thoughts (see
    build_decision_items.py). The node selection of build_decision_items.py is reproduced and verified field by field
    against the key; if that ever fails, nodes are matched on their recorded attributes and must match uniquely."""
    O = pd.read_parquet(f"{DERIVED}/decision_nodes.parquet")
    sel = []
    for c1, c2 in CONTRASTS:
        m = ((O.class_A == c1) & (O.class_B == c2)) | ((O.class_A == c2) & (O.class_B == c1))
        S = O[m].copy()
        S = S.sample(frac=1, random_state=SEED).groupby("instance_id").head(1)
        sel.append(S.head(PER_CONTRAST).assign(contrast=f"{c1}|{c2}"))
    S = pd.concat(sel).reset_index(drop=True)
    chk = ["contrast", "instance_id", "model", "depth", "class_A", "class_B", "n_A", "s_A", "n_B", "s_B"]
    obj = lambda v: np.asarray(v, dtype=object)
    same = len(S) == len(K) and all((obj(S[c]) == obj(K[c])).all() for c in chk) and \
        (obj(S.cmd_A.str[:200]) == obj(K.cmd_A)).all() and (obj(S.cmd_B.str[:200]) == obj(K.cmd_B)).all()
    if same:
        N = S.assign(item_id=K.item_id.values); how = "reproduced build_decision_items.py selection (verified on all key fields)"
    else:
        O = O.assign(cmd_A200=O.cmd_A.str[:200], cmd_B200=O.cmd_B.str[:200])
        keys = ["instance_id", "model", "depth", "class_A", "class_B", "n_A", "s_A", "n_B", "s_B"]
        N = K[["item_id", "contrast", "cmd_A", "cmd_B"] + keys].merge(
            O[keys + ["cmd_A200", "cmd_B200", "rows_A", "rows_B"]], left_on=keys + ["cmd_A", "cmd_B"],
            right_on=keys + ["cmd_A200", "cmd_B200"], how="left")
        firsts = N.groupby("item_id").agg(a=("rows_A", lambda v: len({r[0] for r in v if r is not None})),
                                          b=("rows_B", lambda v: len({r[0] for r in v if r is not None})))
        if not ((firsts.a == 1) & (firsts.b == 1)).all() or N.rows_A.isna().any():
            raise RuntimeError("could not identify the representative runs of every item uniquely")
        N = N.drop_duplicates("item_id"); how = "matched on node attributes (unique)"
    y = pd.read_parquet(f"{DERIVED}/nebius_cmdseq.parquet", columns=["target"]).target.values.astype(float)
    if not (np.allclose([y[list(r)].sum() for r in N.rows_A], N.s_A) and np.allclose([y[list(r)].sum() for r in N.rows_B], N.s_B)):
        raise RuntimeError("branch success counts do not reproduce from the run outcomes")
    R = pd.DataFrame({"item_id": N.item_id.values, "rep_row_A": [int(r[0]) for r in N.rows_A], "rep_row_B": [int(r[0]) for r in N.rows_B]})
    R["y_rep_A"] = y[R.rep_row_A.values]; R["y_rep_B"] = y[R.rep_row_B.values]
    return R, how


def data_quality(model):
    rows, bad_files = [], 0
    files = sorted(glob.glob(f"{D}/out/{model}/d*.json"))
    for f in files:
        try: rows += json.load(open(f))
        except Exception: bad_files += 1
    L = pd.DataFrame(rows)
    q = dict(files=len(files), bad_files=bad_files, raw=len(L), dup=int(L.item_id.duplicated().sum()) if len(L) else 0)
    L = L.drop_duplicates("item_id") if len(L) else L
    bo = pd.to_numeric(L.better_option, errors="coerce"); cf = pd.to_numeric(L.confidence, errors="coerce")
    q["bad_better_option"] = int((~bo.isin([1, 2])).sum())
    q["conf_imputed"] = int(cf.isna().sum()); q["conf_clipped"] = int((cf.notna() & ~cf.between(50, 100)).sum())
    q["bad_scores"] = int(sum((~pd.to_numeric(L[c], errors="coerce").between(1, 7)).sum() for c in ["score_option1", "score_option2"]))
    return q


def cluster_stats(S, R=CB, rng_=None, cluster="instance_id"):
    """Point estimates and cluster-bootstrap percentile CIs for every statistic below, from per-cluster sums.
    Every replicate resamples the clusters of this subset with replacement (multinomial counts)."""
    g = pd.factorize(S[cluster])[0]; G = g.max() + 1
    x, yv, w = S.signed.values, S.d.values, S.wgt.values
    cols = {"n": np.ones(len(S)), "pref_c1": S.pref_c1.values.astype(float), "pickA": S.pick_A.values.astype(float),
            "w": w, "w_gt": w * S.gt_c1.values, "gt": S.gt_c1.values, "w_cmr": w * S.cmr.values, "cmr": S.cmr.values,
            "rep": S.cmr_rep.values, "wx": w * x, "wy": w * yv, "wxx": w * x * x, "wyy": w * yv * yv, "wxy": w * x * yv}
    T = {k: np.bincount(g, weights=v, minlength=G) for k, v in cols.items()}
    def calc(A):
        with np.errstate(invalid="ignore", divide="ignore"):
            mx, my = A["wx"] / A["w"], A["wy"] / A["w"]
            vx, vy = A["wxx"] / A["w"] - mx ** 2, A["wyy"] / A["w"] - my ** 2
            r = (A["wxy"] / A["w"] - mx * my) / np.sqrt(vx * vy)
            r = np.where((vx > 1e-12) & (vy > 1e-12), r, np.nan)
            return {"pref_c1": A["pref_c1"] / A["n"], "pickA": A["pickA"] / A["n"], "ne_w": A["w_gt"] / A["w"],
                    "ne_u": A["gt"] / A["n"], "cmr_w": A["w_cmr"] / A["w"], "cmr_u": A["cmr"] / A["n"],
                    "rep_u": A["rep"] / A["n"], "d3": r}
    est = {k: float(np.asarray(v)) for k, v in calc({k: np.array(v.sum()) for k, v in T.items()}).items()}
    reps = {k: [] for k in est}
    for _ in range(R // 2500):
        C = rng_.multinomial(G, np.full(G, 1 / G), size=2500).astype(float)
        for k, v in calc({k: C @ v for k, v in T.items()}).items():
            reps[k].append(v)
    ci = {k: tuple(np.nanpercentile(np.concatenate(v), [2.5, 97.5])) for k, v in reps.items()}
    return est, ci, G


def corrected_analysis(model):
    rng_ = np.random.default_rng(SEED + 2)
    K = pd.read_parquet(f"{D}/key.parquet")
    M = load(model)
    Rp, how = representatives(K)
    M = M.merge(Rp, on="item_id", how="left")
    dq = data_quality(model)
    conf = pd.to_numeric(M.confidence, errors="coerce").clip(50, 100).fillna(75)
    M["signed"] = np.where(M.pick_A == 1, 1, -1) * (conf - 50) / 50
    M["c1"] = M.contrast.str.split("|").str[0]
    M["isA_c1"] = M.class_A == M.c1
    M["pref_c1"] = np.where(M.isA_c1, M.pick_A, 1 - M.pick_A)
    M["cmr_rep"] = np.where(M.pick_A == 1, M.y_rep_A - M.y_rep_B, M.y_rep_B - M.y_rep_A)
    M["picked_option1"] = (M.better_option == 1).astype(int)
    M["depth_grp"] = np.where(M.depth == 0, "0", ">0")
    GT = {"LRO": (M.n_A - 1, M.s_A - M.y_rep_A, M.n_B - 1, M.s_B - M.y_rep_B),
          "all-runs": (M.n_A, M.s_A, M.n_B, M.s_B)}
    frames = {}
    for name, (nA, sA, nB, sB) in GT.items():
        F = M.copy()
        F["rA_"], F["rB_"] = sA / nA, sB / nB
        F["wgt"] = 1 / (1 / nA + 1 / nB)
        F["d"] = F.rA_ - F.rB_
        F["gt_c1"] = np.where(F.isA_c1, F.d, -F.d)
        F["cmr"] = np.where(F.pick_A == 1, F.d, -F.d)
        F["uninf"] = ((sA + sB) == 0).astype(float)
        frames[name] = F
    M["rA_lro"], M["rB_lro"] = frames["LRO"].rA_, frames["LRO"].rB_
    M["w_lro"], M["cmr_lro"] = frames["LRO"].wgt, frames["LRO"].cmr
    crow, L = [], []
    def row(**kw):
        b = dict(model=model, gt="", scope="", depth="all", quantity="", est=np.nan, ci_lo=np.nan, ci_hi=np.nan, n=np.nan,
                 n_clusters=np.nan, p=np.nan, note="")
        b.update(kw); crow.append(b)
    # ---- subset tables --------------------------------------------------------------------------------------------
    scopes = [("all contrasts", None)] + [(f"{a}|{b}", f"{a}|{b}") for a, b in CONTRASTS]
    tabs, results = {}, {}
    for name, F in frames.items():
        lines = []
        for scope, con in scopes:
            for dg in ["all", "0", ">0"]:
                S = F if con is None else F[F.contrast == con]
                if dg != "all": S = S[S.depth_grp == dg]
                if len(S) == 0: continue
                est, ci, G = cluster_stats(S, rng_=rng_) if len(S) >= 3 else (None, None, S.instance_id.nunique())
                results[(name, scope, dg)] = (S, est, ci)
                un = S.uninf.mean(); sc_txt = scope.replace("|", "\\|")
                row(gt=name, scope=scope, depth=dg, quantity="share_uninformative", est=un, n=len(S), n_clusters=G)
                if est is None:
                    lines.append(f"| {sc_txt} | {dg} | {len(S)} | {un:.0%} | (too few nodes) | | | | | |"); continue
                for q in ["pref_c1", "pickA", "ne_w", "ne_u", "cmr_w", "cmr_u", "rep_u", "d3"]:
                    if q in ("pref_c1", "ne_w", "ne_u") and con is None: continue
                    if q == "d3" and len(S) < 10: continue
                    row(gt=name, scope=scope, depth=dg, quantity=q, est=est[q], ci_lo=ci[q][0], ci_hi=ci[q][1], n=len(S), n_clusters=G)
                pp = lambda q: f"{100 * est[q]:+.1f} [{100 * ci[q][0]:+.1f}, {100 * ci[q][1]:+.1f}]"
                pref = f"{est['pref_c1']:.2f} [{ci['pref_c1'][0]:.2f}, {ci['pref_c1'][1]:.2f}]" if con else "-"
                ne = pp("ne_w") if con else "-"
                d3 = f"{est['d3']:+.2f} [{ci['d3'][0]:+.2f}, {ci['d3'][1]:+.2f}]" if len(S) >= 10 and np.isfinite(est["d3"]) else "n/a"
                lines.append(f"| {sc_txt} | {dg} | {len(S)} | {un:.0%} | {pref} | {est['pickA']:.2f} | {ne} | {pp('cmr_w')} | {pp('cmr_u')} | {d3} |")
        tabs[name] = lines
    # ---- binomial tests ---------------------------------------------------------------------------------------------
    def binom(k, n): return stats.binomtest(int(k), int(n), 0.5).pvalue if n > 0 else np.nan
    pa = {}
    for dg in ["0", ">0"]:
        S = M[M.depth_grp == dg]; k, n = int(S.pick_A.sum()), len(S); pa[dg] = (k, n, binom(k, n))
        row(gt="-", scope="all contrasts", depth=dg, quantity="pick_A_rate", est=k / n if n else np.nan, n=n, p=pa[dg][2],
            note="A = larger branch; at depth > 0 also the history donor; exact binomial vs 0.5")
    # Class-balanced option-A rate. Which class is option A is not balanced (A is the larger branch), and judges have
    # strong class preferences, so the raw pick-A rate mixes an A advantage with class composition. Within each depth
    # group: linear probability model pref_c1 ~ [c1 is A] + contrast FE, over contrasts in which both classes occur as
    # A; P(pick A) = 0.5 + coef/2 when each class is A equally often. Task-clustered SE, t with G - 1 df.
    cbA = {}
    for dg in ["0", ">0"]:
        S = M[M.depth_grp == dg]
        S = S[S.groupby("contrast").isA_c1.transform("nunique") == 2].assign(isA=lambda T: T.isA_c1.astype(float))
        fit = smf.ols("pref_c1 ~ isA + C(contrast)", data=S).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(S.instance_id)[0]}, use_t=True)
        lo, hi = fit.conf_int().loc["isA"]
        cbA[dg] = (0.5 + fit.params["isA"] / 2, 0.5 + lo / 2, 0.5 + hi / 2, fit.pvalues["isA"], len(S), sorted(S.contrast.unique()))
        row(gt="-", scope="contrasts with both classes as A", depth=dg, quantity="pick_A_rate_class_balanced", est=cbA[dg][0],
            ci_lo=cbA[dg][1], ci_hi=cbA[dg][2], n=len(S), n_clusters=S.instance_id.nunique(), p=cbA[dg][3],
            note=f"{len(cbA[dg][5])} contrasts; LPM pref_c1 ~ [c1 is A] + contrast FE, 0.5 + coef/2; task-clustered CR1, t(G-1)")
    k1, n1 = int(M.picked_option1.sum()), len(M); p1 = binom(k1, n1)
    row(gt="-", scope="all contrasts", quantity="picked_option1_rate", est=k1 / n1, n=n1, p=p1, note="position bias; exact binomial vs 0.5")
    cs = M[M.contrast == "create_repro|search"]; kd1 = int(cs.pref_c1.sum()); pd1 = binom(kd1, len(cs))
    row(gt="-", scope="create_repro|search", quantity="D1_prefer_create_repro", est=kd1 / len(cs), n=len(cs), p=pd1, note="exact binomial vs 0.5")
    cs0 = cs[cs.depth == 0]; kd10 = int(cs0.pref_c1.sum())
    # ---- D4 under LRO ------------------------------------------------------------------------------------------------
    F = frames["LRO"].copy()
    r4 = np.random.default_rng(SEED + 4)
    tasks = np.array(sorted(F.instance_id.unique())); r4.shuffle(tasks); fold = {t: i % 5 for i, t in enumerate(tasks)}
    F["fold"] = F.instance_id.map(fold); g_ne = np.zeros(len(F))
    for k in range(5):
        tr = F[F.fold != k]
        eff = {con: np.average(S.gt_c1, weights=S.wgt) for con, S in tr.groupby("contrast")}
        te = (F.fold == k).values
        e = F.contrast.map(eff).fillna(0.0).values
        ne_pick_A = (F.isA_c1.values == (e > 0))
        g_ne[te] = np.where(ne_pick_A, F.d.values, -F.d.values)[te]
    F["g_ne"] = g_ne; F["g_diff"] = F.g_ne - F.cmr
    gidx = pd.factorize(F.instance_id)[0]; G4 = gidx.max() + 1
    T4 = {k: np.bincount(gidx, weights=v, minlength=G4) for k, v in
          {"n": np.ones(len(F)), "w": F.wgt.values, "wne": F.wgt.values * F.g_ne.values, "wj": F.wgt.values * F.cmr.values,
           "ne": F.g_ne.values, "j": F.cmr.values}.items()}
    reps4 = []
    for _ in range(CB // 2500):
        C = rng_.multinomial(G4, np.full(G4, 1 / G4), size=2500).astype(float)
        A = {k: C @ v for k, v in T4.items()}
        reps4.append(np.column_stack([(A["wne"] - A["wj"]) / A["w"], (A["ne"] - A["j"]) / A["n"]]))
    reps4 = np.vstack(reps4); d4w = (T4["wne"].sum() - T4["wj"].sum()) / T4["w"].sum(); d4u = (T4["ne"].sum() - T4["j"].sum()) / T4["n"].sum()
    d4ci_w, d4ci_u = np.percentile(reps4[:, 0], [2.5, 97.5]), np.percentile(reps4[:, 1], [2.5, 97.5])
    row(gt="LRO", scope="all contrasts", quantity="D4_NE_minus_judge_w", est=d4w, ci_lo=d4ci_w[0], ci_hi=d4ci_w[1], n=len(F), n_clusters=G4)
    row(gt="LRO", scope="all contrasts", quantity="D4_NE_minus_judge_u", est=d4u, ci_lo=d4ci_u[0], ci_hi=d4ci_u[1], n=len(F), n_clusters=G4)
    # ---- repository-cluster sensitivity ---------------------------------------------------------------------------------
    F = frames["LRO"].assign(repo=frames["LRO"].instance_id.str.rsplit("-", n=1).str[0])
    est_r, ci_r, G_r = cluster_stats(F, rng_=rng_, cluster="repo")
    for q in ["cmr_w", "cmr_u", "d3"]:
        row(gt="LRO", scope="all contrasts", quantity=q, est=est_r[q], ci_lo=ci_r[q][0], ci_hi=ci_r[q][1], n=len(F), n_clusters=G_r,
            note="repository-cluster bootstrap (sensitivity)")
    # ---- representative checks ----------------------------------------------------------------------------------------
    rep_rate = np.concatenate([M.y_rep_A.values, M.y_rep_B.values]).mean()
    br_rate = np.concatenate([(M.s_A / M.n_A).values, (M.s_B / M.n_B).values]).mean()
    # ---- write --------------------------------------------------------------------------------------------------------
    e = lambda nm, sc, dg="all": results[(nm, sc, dg)]
    def pp(nm, sc, q, dg="all", scale=100, nd=1):
        _, est, ci = e(nm, sc, dg)
        return f"{scale * est[q]:+.{nd}f} [{scale * ci[q][0]:+.{nd}f}, {scale * ci[q][1]:+.{nd}f}]"
    def r3(nm, sc, dg="all"):
        S, est, ci = e(nm, sc, dg)
        return f"{est['d3']:+.3f} [{ci['d3'][0]:+.3f}, {ci['d3'][1]:+.3f}] (n={len(S)})"
    un_all = {nm: frames[nm].uninf.mean() for nm in frames}
    un_con = frames["all-runs"].groupby("contrast").uninf.mean()
    L += ["\n---------------------------------------------------------------------------------------------------------------\n",
          "## Corrected analysis (headline statistics)\n",
          "Requested by the methods red team (research/notes/redteam_methods.md 3.1-3.5; changes listed in experiments/CORRECTIONS.md). "
          "This section supersedes the sections above.\n",
          f"**Ground truth.** PRIMARY: leave-representative-out (LRO) branch success rates. Each option shows the reasoning of "
          "one representative run of its branch, and at depth > 0 the history's thoughts also come from branch A's "
          "representative. Each representative's own outcome is removed from its branch's rate (n - 1 runs per branch; "
          "every branch keeps at least 2). Otherwise the judge, reading that run's reasoning, can pick up the sampling noise "
          "of the ground truth (red-team 3.2). SECONDARY: the original all-runs rates. Representatives: "
          f"{how}. Branch success counts reproduce exactly from the run outcomes. The representatives are not "
          f"outcome-selected: their success rate is {rep_rate:.3f} vs a mean branch rate of {br_rate:.3f} over the "
          f"{2 * len(M)} branches.\n",
          "**One weighting throughout.** Precision weights w = 1/(1/n_A + 1/n_B) (with n - 1 under LRO), the weights the "
          "PREREG fixes for D3. They are applied to the natural-experiment (NE) effect, judge-chosen-minus-rejected and D3 "
          "alike. The original report mixed a precision-weighted NE effect with an unweighted chosen-minus-rejected (red-team "
          "3.5). Unweighted chosen-minus-rejected is shown alongside, and the red-team report quotes that version. "
          "**CIs:** task-cluster bootstrap, 10,000 resamples of tasks (percentile), as pre-registered. Binomial p-values are "
          "exact and two-sided. Effects are in percentage points (pp) of resolve rate.\n",
          f"Data: {len(M)}/300 items judged ({dq['files']} batch files, {dq['bad_files']} unparseable; invalid better_option "
          f"{dq['bad_better_option']}; confidence imputed {dq['conf_imputed']}, clipped {dq['conf_clipped']}; scores outside 1-7 "
          f"{dq['bad_scores']}). Depth 0: {int((M.depth == 0).sum())} items; depth > 0: {int((M.depth > 0).sum())}. "
          f"Uninformative nodes (no success in either branch), which contribute exactly 0 to chosen-minus-rejected whatever "
          f"the judge does: {un_all['all-runs']:.0%} with all-runs rates and {un_all['LRO']:.0%} under LRO (all-runs by contrast: "
          + ", ".join(f"{c} {v:.0%}" for c, v in un_con.items()) + ").\n",
          "### Headline\n",
          f"- **D1 refuted** (the PREREG predicted > 50%). Judges prefer create_repro over search in {kd1}/{len(cs)} "
          f"create_repro|search nodes ({kd1 / len(cs):.1%}; exact binomial p = {pd1:.2g}); at depth 0, {kd10}/{len(cs0)}.",
          f"- **D2 refuted** (the PREREG predicted the judge's branch does worse). In create_repro|search, judge-chosen minus "
          f"rejected (LRO) is {pp('LRO', 'create_repro|search', 'cmr_w')} pp weighted and "
          f"{pp('LRO', 'create_repro|search', 'cmr_u')} pp unweighted. There, create_repro vs search is "
          f"{pp('LRO', 'create_repro|search', 'ne_w')} pp (NE effect, LRO, weighted).",
          f"- **All contrasts, judge-chosen minus rejected (LRO):** {pp('LRO', 'all contrasts', 'cmr_w')} pp weighted; "
          f"{pp('LRO', 'all contrasts', 'cmr_u')} pp unweighted. By depth (weighted): depth 0 {pp('LRO', 'all contrasts', 'cmr_w', '0')}, "
          f"depth > 0 {pp('LRO', 'all contrasts', 'cmr_w', '>0')}. With all-runs rates: {pp('all-runs', 'all contrasts', 'cmr_w')} "
          f"weighted, {pp('all-runs', 'all contrasts', 'cmr_u')} unweighted.",
          f"- **D3 (weighted correlation of signed preference with the branch difference), LRO:** {r3('LRO', 'all contrasts')}; "
          f"depth 0 {r3('LRO', 'all contrasts', '0')}; depth > 0 {r3('LRO', 'all contrasts', '>0')}. With all-runs rates: "
          f"{r3('all-runs', 'all contrasts')}.",
          f"- **Option A is favored after a history splice (red-team 3.3).** Judges pick option A (the larger branch, and the "
          f"history donor at depth > 0) in {pa['0'][0]}/{pa['0'][1]} = {pa['0'][0] / max(pa['0'][1], 1):.1%} of depth-0 items "
          f"(p = {pa['0'][2]:.2g}) and {pa['>0'][0]}/{pa['>0'][1]} = {pa['>0'][0] / max(pa['>0'][1], 1):.1%} at depth > 0 "
          f"(p = {pa['>0'][2]:.2g}). Which class is option A is not balanced, and judges have strong class preferences, so "
          f"these raw rates mix an A advantage with class composition. Holding the contrast fixed (linear probability model "
          f"with contrast fixed effects, task-clustered), the class-balanced option-A rate is {cbA['0'][0]:.1%} "
          f"[{cbA['0'][1]:.1%}, {cbA['0'][2]:.1%}] at depth 0 (p = {cbA['0'][3]:.2g}; {cbA['0'][4]} items) and "
          f"{cbA['>0'][0]:.1%} [{cbA['>0'][1]:.1%}, {cbA['>0'][2]:.1%}] at depth > 0 (p = {cbA['>0'][3]:.2g}; {cbA['>0'][4]} "
          f"items in {' and '.join(cbA['>0'][5])}). Preference rates for contrasts with many depth > 0 nodes "
          "(navigate|search, search|shell_inspect) are therefore reported at depth 0 as well. Position: option 1 picked in "
          f"{k1}/{n1} = {k1 / n1:.1%} (p = {p1:.2g}).",
          f"- **The judge tracks the representative's own outcome** (the bias LRO removes): rep-only chosen minus rejected = "
          f"{pp('LRO', 'all contrasts', 'rep_u')} pp (all nodes, unweighted); search|shell_inspect {pp('LRO', 'search|shell_inspect', 'rep_u')} pp.",
          f"- **D4 (cross-fitted NE policy minus judge, LRO):** {100 * d4w:+.1f} [{100 * d4ci_w[0]:+.1f}, {100 * d4ci_w[1]:+.1f}] pp "
          f"weighted; {100 * d4u:+.1f} [{100 * d4ci_u[0]:+.1f}, {100 * d4ci_u[1]:+.1f}] pp unweighted. Underpowered.",
          f"- Repository-cluster bootstrap (sensitivity, {G_r} repositories): LRO chosen minus rejected {100 * est_r['cmr_w']:+.1f} "
          f"[{100 * ci_r['cmr_w'][0]:+.1f}, {100 * ci_r['cmr_w'][1]:+.1f}] pp weighted; D3 {est_r['d3']:+.3f} [{ci_r['d3'][0]:+.3f}, {ci_r['d3'][1]:+.3f}].\n",
          "Scope (red-team 3.4): most nodes are first actions, and create_repro contrasts are essentially all at depth 0. "
          "Single-node 'truths' are mostly noise, so only contrast-level means are interpretable.\n"]
    hdr = ["| Contrast (c1\\|c2) | Depth | n | Uninformative | Judge prefers c1 [95% CI] | Option-A rate | NE effect c1 - c2, pp, weighted [95% CI] | "
           "Chosen - rejected, pp, weighted [95% CI] | Chosen - rejected, pp, unweighted [95% CI] | D3 r, weighted [95% CI] |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    L += ["### Table 1. Leave-representative-out ground truth (PRIMARY)\n"] + hdr + tabs["LRO"]
    L += ["\n### Table 2. All-runs ground truth (secondary; the original definition)\n"] + hdr + tabs["all-runs"]
    L += ["\nD3 is shown only for subsets with at least 10 nodes. 'Judge prefers c1' and 'Option-A rate' do not depend on the "
          "ground truth. Depth-0 preference rates are free of the history-splice bias.\n"]
    return L, crow, M


if __name__ == "__main__":
    for m in (sys.argv[1:] or ["opus", "haiku"]):
        # Fresh stream per model, seeded as at module level, so a run over several models reproduces
        # each model's standalone tables (bootstrap CIs and CV folds) exactly.
        rng = np.random.default_rng(20261210)
        analyze(m)
