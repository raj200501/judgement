"""Main analysis for the provable-nulls experiment (PREREG.md sections 5-9).

Inputs (from extract_llama.py / extract_frontier.py), under $JUDGEMENT_DATA (default ~/judgement-data):
  derived/provable_nulls/{llama_runs,llama_landmarks,frontier_runs}.parquet
  derived/nebius_features.parquet (canonical real behaviors, row-aligned with llama_runs)
Outputs: results/*.csv and results/summary.md
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from nc_lib import NC1, NC2, boot_weights, cluster_stats, demean, ols_from_stats  # noqa: E402

D = f"{DATA_ROOT}/derived/provable_nulls"
RES = os.path.join(HERE, "results")
B = 1000
SEED = 20261209
PREV_LO, PREV_HI = 0.02, 0.98
ZTH = 3.0

LLAMA_REAL = {  # pilot rank_nc.py thresholds; (definition on nebius_features, group)
    "created_repro": (lambda d: d.created_repro, "process"), "ran_tests": (lambda d: d.ran_tests, "process"),
    "edited_test_file": (lambda d: d.edited_test_file, "process"), "pip_install": (lambda d: d.n_pip_install > 0, "process"),
    "n_edits>=10": (lambda d: d.n_edits >= 10, "process"), "n_search>=6": (lambda d: d.n_search >= 6, "process"),
    "files_edited>=3": (lambda d: d.n_files_edited >= 3, "process"), "explore_frac>=0.4": (lambda d: d.frac_before_first_edit >= 0.4, "process"),
    "reproduced_before_edit": (lambda d: d.reproduced_before_edit, "process"), "patch_files>=3": (lambda d: d.patch_n_files >= 3, "process"),
    "patch_touches_tests": (lambda d: d.patch_touches_tests, "process"),
    "syntax_err>=3": (lambda d: d.n_syntax_err_edits >= 3, "symptom"), "traceback>=3": (lambda d: d.n_traceback_obs >= 3, "symptom"),
    "cmd_not_found": (lambda d: d.n_cmd_not_found > 0, "symptom"), "no_matches>=3": (lambda d: d.n_no_matches >= 3, "symptom"),
    "consec_repeat>=4": (lambda d: d.max_consecutive_repeat >= 4, "symptom"), "same_cmd>=8": (lambda d: d.max_same_cmd_total >= 8, "symptom"),
    "n_steps>=40": (lambda d: d.n_steps >= 40, "symptom"),
}
FRONTIER_REAL = {"re_ran_tests": "process", "re_created_repro": "process", "re_edited_test_file": "process", "re_n_writes_ge5": "process",
                 "re_n_search_ge10": "process", "re_pip_install": "process", "re_web_used": "process", "patch_files>=3": "process",
                 "patch_touches_tests": "process", "re_traceback_ge3": "symptom", "long_run": "symptom"}
STATE = ["s_n_writes", "s_any_write", "s_since_write", "s_n_tb", "s_n_synerr", "s_r5_err", "s_n_exec"]


def codes(s):
    return pd.factorize(s, sort=True)[0]


def estimate(df, labels, ycol, cl, n_cl, W, mode, strata=None, fe=None, covars=None):
    """mode 'dummies': Z=[onehot(fe), b] on raw y.  mode 'within': demean y,b(,covars) within strata.
    Returns {label: dict(beta, se, prev)} with (B+1,) arrays; labels failing the prevalence rule -> skipped."""
    out = {}
    y = df[ycol].to_numpy(float)
    if mode == "within":
        g = strata
        yd = demean(y, g)
        Xd = np.column_stack([demean(df[c].to_numpy(float), g) for c in covars]) if covars else None
    else:
        K = fe.max() + 1
        F = np.zeros((len(df), K))
        F[np.arange(len(df)), fe] = 1.0
    for lab in labels:
        b = df[lab].to_numpy(float)
        prev = b.mean()
        if not (PREV_LO <= prev <= PREV_HI):
            continue
        if mode == "within":
            bd = demean(b, g)
            if (bd ** 2).sum() < 1e-9:
                continue
            Z = bd[:, None] if Xd is None else np.column_stack([bd, Xd])
            ZZ, Zy = cluster_stats(yd, Z, cl, n_cl)
            beta, se = ols_from_stats(ZZ, Zy, W, 0)
        else:
            Z = np.column_stack([F, b])
            ZZ, Zy = cluster_stats(y, Z, cl, n_cl)
            beta, se = ols_from_stats(ZZ, Zy, W, Z.shape[1] - 1)
        out[lab] = dict(beta=beta, se=se, prev=prev)
    return out


def summarize(res, nc, process, symptom, ztop=10):
    """Metrics per bootstrap draw. Returns dict metric -> (B+1,) array."""
    labs = list(res)
    if not labs:
        return {}
    Z = np.column_stack([np.nan_to_num(res[l]["beta"] / np.where(res[l]["se"] > 0, res[l]["se"], np.nan)) for l in labs])
    Bt = np.column_stack([res[l]["beta"] for l in labs])
    isnc = np.array([l in nc for l in labs])
    isp = np.array([l in process for l in labs])
    iss = np.array([l in symptom for l in labs])
    pool = isnc | isp | iss
    m = {}
    flag = np.abs(Z) > ZTH
    if isnc.any():
        m["nc_fpr"] = flag[:, isnc].mean(1)
        m["n_nc_flagged"] = flag[:, isnc].sum(1).astype(float)
        m["n_nc"] = np.full(Z.shape[0], float(isnc.sum()))
        nflag = flag[:, pool].sum(1)
        m["fdp_flagged"] = np.where(nflag > 0, flag[:, isnc].sum(1) / np.maximum(nflag, 1), np.nan)
        m["med_abs_nc_pp"] = 100 * np.median(np.abs(Bt[:, isnc]), 1)
    if isp.any():
        m["med_abs_process_pp"] = 100 * np.median(np.abs(Bt[:, isp]), 1)
    if iss.any():
        m["med_abs_symptom_pp"] = 100 * np.median(np.abs(Bt[:, iss]), 1)
    if isnc.any() and isp.any():
        m["diff_med_nc_minus_process_pp"] = m["med_abs_nc_pp"] - m["med_abs_process_pp"]
    if pool.sum() >= ztop and isnc.any():
        idx = np.where(pool)[0]
        topz = np.argsort(-np.abs(Z[:, idx]), axis=1)[:, :ztop]
        m["top10_nc_by_z"] = isnc[idx][topz].sum(1).astype(float)
        topb = np.argsort(-np.abs(Bt[:, idx]), axis=1)[:, :ztop]
        m["top10_nc_by_beta"] = isnc[idx][topb].sum(1).astype(float)
        m["n_pool"] = np.full(Z.shape[0], float(pool.sum()))
    return m


def ci(v):
    v = np.asarray(v, float)
    bs = v[1:][~np.isnan(v[1:])]
    if len(bs) == 0:
        return (v[0], np.nan, np.nan)
    return (v[0], np.percentile(bs, 2.5), np.percentile(bs, 97.5))


def label_table(res, dataset, est, group_of):
    rows = []
    labs = list(res)
    z0 = {l: res[l]["beta"][0] / res[l]["se"][0] if res[l]["se"][0] > 0 else np.nan for l in labs}
    order = sorted(labs, key=lambda l: -abs(np.nan_to_num(z0[l])))
    for rk, l in enumerate(order, 1):
        bb = res[l]["beta"]
        lo, hi = np.percentile(bb[1:], [2.5, 97.5])
        rows.append(dict(dataset=dataset, estimator=est, label=l, group=group_of(l), prev=round(res[l]["prev"], 4),
                         beta_pp=100 * bb[0], se_pp=100 * res[l]["se"][0], z=z0[l], boot_lo_pp=100 * lo, boot_hi_pp=100 * hi,
                         rank_absz=rk, flagged=abs(z0[l]) > ZTH))
    return rows


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def identity(df, ycol, label):
    g = df.groupby(["instance_id", "patch_md5"])[ycol].agg(["size", "sum"])
    g = g[g["size"] >= 2]
    n_groups = len(g)
    uniform = ((g["sum"] == 0) | (g["sum"] == g["size"])).sum()
    pairs = (g["size"] * (g["size"] - 1) / 2).sum()
    agree = ((g["sum"] * (g["sum"] - 1) / 2) + ((g["size"] - g["sum"]) * (g["size"] - g["sum"] - 1) / 2)).sum()
    lo, hi = wilson(uniform, n_groups)
    return dict(sample=label, n_runs=len(df), n_groups_ge2=n_groups, runs_in_groups=int(g["size"].sum()),
                n_groups_succ=int((g["sum"] > 0).sum()), n_mixed=int(n_groups - uniform), share_uniform=uniform / max(n_groups, 1),
                wilson_lo=lo, wilson_hi=hi, pair_agreement=agree / max(pairs, 1), n_pairs=int(pairs))


def fmt(t, d=1):
    v, lo, hi = t
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{v:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def main():
    os.makedirs(RES, exist_ok=True)
    pre = hashlib.sha256(open(os.path.join(HERE, "PREREG.md"), "rb").read()).hexdigest()
    print("PREREG sha256:", pre)
    out_md = [f"# Provable nulls: analysis output (auto-generated by analyze.py)\n\nPREREG.md sha256 at run time: `{pre}`; B={B}, seed={SEED}, |z|>{ZTH}.\n"]
    metric_rows, label_rows = [], []

    # ------------------------------------------------------------------ Llama
    L = pd.read_parquet(os.path.join(D, "llama_runs.parquet"))
    F = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet")
    assert len(L) == len(F) and (L.instance_id.values == F.instance_id.values).all() and (L.model_name.values == F.model_name.values).all()
    for nm, (fn, grp) in LLAMA_REAL.items():
        L[nm] = fn(F).astype(bool).values
    # re-derivation agreement (full-run versions)
    agree = []
    for nm in LLAMA_REAL:
        if "re_" + nm in L.columns:
            agree.append(dict(label=nm, agreement=(L["re_" + nm] == L[nm]).mean()))
    pd.DataFrame(agree).to_csv(os.path.join(RES, "llama_rederivation_agreement.csv"), index=False)

    # identity checks (A1)
    idrows = []
    sub_all = L[L.exit_status.str.startswith("submitted") & (L.patch_len > 0)]
    idrows.append(identity(sub_all, "target", "llama: all models, submitted, non-empty patch"))
    idrows.append(identity(sub_all[sub_all.model_name == "swe-agent-llama-70b"], "target", "llama: 70B, submitted, non-empty patch"))
    idrows.append(identity(L[L.patch_len > 0], "target", "llama: all models, any exit status, non-empty patch (robustness)"))

    S = L[(L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0) & (L.n_write >= 1)].copy()
    n_before = int(((L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0)).sum())
    cnt = S.groupby("instance_id").size()
    S = S[S.instance_id.map(cnt) >= 4].reset_index(drop=True)
    S["y"] = S.target.astype(float)
    tasks = np.array(sorted(S.instance_id.unique()))
    tix = {t: i for i, t in enumerate(tasks)}
    n_cl = len(tasks)
    cl = S.instance_id.map(tix).to_numpy()
    W = boot_weights(n_cl, B, SEED)
    real_l = list(LLAMA_REAL)
    proc_l = [k for k, v in LLAMA_REAL.items() if v[1] == "process"]
    symp_l = [k for k, v in LLAMA_REAL.items() if v[1] == "symptom"]
    gof = lambda l: "NC-tier1" if l in NC1 else ("NC-tier2" if l in NC2 else ("process" if l in proc_l else ("symptom" if l in symp_l else "exploratory")))
    desc = dict(n_70b_submitted_patch=n_before, n_after_write_filter=int(((L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0) & (L.n_write >= 1)).sum()),
                n_runs=len(S), n_tasks=n_cl, resolve_rate=S.y.mean(), n_mixed_tasks=int(((S.groupby("instance_id").y.mean() > 0) & (S.groupby("instance_id").y.mean() < 1)).sum()))
    print("Llama sample:", desc)
    out_md.append(f"## Llama (swe-agent-llama-70b)\n\nSample: {desc}\n")

    llama_res = {}
    zero_fe = np.zeros(len(S), int)
    for tier, ncs in [("tier1", NC1), ("tier2", NC2)]:
        labs = ncs + real_l
        llama_res[("E1", tier)] = estimate(S, labs, "y", cl, n_cl, W, "dummies", fe=zero_fe)
        llama_res[("E2", tier)] = estimate(S, labs, "y", cl, n_cl, W, "within", strata=cl)
    # exploratory: ran-tests decomposition
    expl = estimate(S, ["x_test_any", "x_test_pre_lwe", "nc2_post_test"], "y", cl, n_cl, W, "within", strata=cl)
    # landmarks
    LM = pd.read_parquet(os.path.join(D, "llama_landmarks.parquet"))
    rid_keep = L.index[(L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0) & (L.n_write >= 1)]
    LM = LM[LM.rid.isin(rid_keep)].copy()
    LM["instance_id"] = L.instance_id.values[LM.rid.values]
    LM["y"] = L.target.values[LM.rid.values].astype(float)
    LM = LM[LM.instance_id.isin(tix)].reset_index(drop=True)
    lcl = LM.instance_id.map(tix).to_numpy()
    lstr = codes(LM.instance_id + "#" + LM.t.astype(str))
    for c in STATE:
        LM[c] = LM[c].astype(float)
    desc_lm = dict(n_rows=len(LM), n_runs=LM.rid.nunique(), rows_by_t=LM.groupby("t").size().to_dict())
    out_md.append(f"Landmark rows (E3/E4): {desc_lm}\n")
    for tier, ncs in [("tier1", NC1), ("tier2", NC2)]:
        labs = ncs + [l for l in real_l if l in LM.columns]
        llama_res[("E3", tier)] = estimate(LM, labs, "y", lcl, n_cl, W, "within", strata=lstr)
        llama_res[("E4", tier)] = estimate(LM, labs, "y", lcl, n_cl, W, "within", strata=lstr, covars=STATE)

    for (est, tier), res in llama_res.items():
        nc = NC1 if tier == "tier1" else NC2
        m = summarize(res, nc, proc_l, symp_l)
        for k, v in m.items():
            p, lo, hi = ci(v)
            metric_rows.append(dict(dataset="llama70b", estimator=est, nc_tier=tier, metric=k, value=p, lo=lo, hi=hi))
        label_rows += [r for r in label_table(res, "llama70b", est, gof) if tier == "tier1" or r["group"] == "NC-tier2"]
    for l, r in expl.items():
        label_rows.append(dict(dataset="llama70b", estimator="E2", label="EXPL:" + l, group="exploratory", prev=r["prev"], beta_pp=100 * r["beta"][0],
                               se_pp=100 * r["se"][0], z=r["beta"][0] / r["se"][0], boot_lo_pp=100 * np.percentile(r["beta"][1:], 2.5),
                               boot_hi_pp=100 * np.percentile(r["beta"][1:], 97.5), rank_absz=np.nan, flagged=abs(r["beta"][0] / r["se"][0]) > ZTH))

    # ------------------------------------------------------------------ Frontier
    FR = pd.read_parquet(os.path.join(D, "frontier_runs.parquet"))
    idrows.append(identity(FR[FR.patch_len > 0], "y", "frontier: all configs, non-empty patch"))
    two_run = FR.groupby("config").apply(lambda g: g.groupby("instance_id").size().max()).loc[lambda s: s <= 2].index.tolist()
    SF = FR[~FR.config.isin(two_run) & (FR.patch_len > 0) & (FR.n_write >= 1)].copy()
    SF["cell"] = SF.config + "|" + SF.instance_id
    cc = SF.groupby("cell").size()
    SF = SF[SF.cell.map(cc) >= 4].reset_index(drop=True)
    SF["patch_files>=3"] = SF.patch_n_files >= 3
    q75 = SF.groupby("config").n_actions.transform(lambda s: s.quantile(0.75))
    SF["long_run"] = SF.n_actions >= q75
    SF["y"] = SF.y.astype(float)
    ftasks = np.array(sorted(SF.instance_id.unique()))
    ftix = {t: i for i, t in enumerate(ftasks)}
    fcl = SF.instance_id.map(ftix).to_numpy()
    fn_cl = len(ftasks)
    FW = boot_weights(fn_cl, B, SEED)
    fproc = [k for k, v in FRONTIER_REAL.items() if v == "process"]
    fsymp = [k for k, v in FRONTIER_REAL.items() if v == "symptom"]
    fgof = lambda l: "NC-tier1" if l in NC1 else ("NC-tier2" if l in NC2 else ("process" if l in fproc else ("symptom" if l in fsymp else "exploratory")))
    fdesc = dict(excluded_two_run_configs=two_run, n_configs=SF.config.nunique(), n_runs=len(SF), n_tasks=fn_cl, n_cells=SF.cell.nunique(),
                 resolve_rate=round(SF.y.mean(), 4), by_scaffold=SF.scaffold.value_counts().to_dict())
    print("Frontier sample:", fdesc)
    out_md.append(f"## Frontier (SWE-rebench leaderboard)\n\nSample: {fdesc}\n")
    fres = {}
    cfe = codes(SF.config)
    cstr = codes(SF.cell)
    for tier, ncs in [("tier1", NC1), ("tier2", NC2)]:
        labs = ncs + list(FRONTIER_REAL)
        fres[("E1", tier)] = estimate(SF, labs, "y", fcl, fn_cl, FW, "dummies", fe=cfe)
        fres[("E2", tier)] = estimate(SF, labs, "y", fcl, fn_cl, FW, "within", strata=cstr)
    fexpl = estimate(SF, ["x_test_any", "x_test_pre_lwe", "nc2_post_test"], "y", fcl, fn_cl, FW, "within", strata=cstr)
    for (est, tier), res in fres.items():
        nc = NC1 if tier == "tier1" else NC2
        m = summarize(res, nc, fproc, fsymp)
        for k, v in m.items():
            p, lo, hi = ci(v)
            metric_rows.append(dict(dataset="frontier", estimator=est, nc_tier=tier, metric=k, value=p, lo=lo, hi=hi))
        label_rows += [r for r in label_table(res, "frontier", est, fgof) if tier == "tier1" or r["group"] == "NC-tier2"]
    for l, r in fexpl.items():
        label_rows.append(dict(dataset="frontier", estimator="E2", label="EXPL:" + l, group="exploratory", prev=r["prev"], beta_pp=100 * r["beta"][0],
                               se_pp=100 * r["se"][0], z=r["beta"][0] / r["se"][0], boot_lo_pp=100 * np.percentile(r["beta"][1:], 2.5),
                               boot_hi_pp=100 * np.percentile(r["beta"][1:], 97.5), rank_absz=np.nan, flagged=abs(r["beta"][0] / r["se"][0]) > ZTH))
    # exploratory: per-scaffold E2 for Tier-1 NCs (no bootstrap)
    per_sc = []
    for sc, g in SF.groupby("scaffold"):
        g = g.reset_index(drop=True)
        gt = np.array(sorted(g.instance_id.unique()))
        gix = {t: i for i, t in enumerate(gt)}
        gcl = g.instance_id.map(gix).to_numpy()
        r = estimate(g, NC1, "y", gcl, len(gt), np.ones((1, len(gt))), "within", strata=codes(g.cell))
        for l, v in r.items():
            per_sc.append(dict(scaffold=sc, n_runs=len(g), n_configs=g.config.nunique(), label=l, prev=v["prev"], beta_pp=100 * v["beta"][0],
                               z=v["beta"][0] / v["se"][0]))
    pd.DataFrame(per_sc).to_csv(os.path.join(RES, "frontier_per_scaffold_E2.csv"), index=False)

    # ------------------------------------------------------------------ write
    M = pd.DataFrame(metric_rows)
    LB = pd.DataFrame(label_rows)
    ID = pd.DataFrame(idrows)
    M.to_csv(os.path.join(RES, "metrics.csv"), index=False)
    LB.to_csv(os.path.join(RES, "labels.csv"), index=False)
    ID.to_csv(os.path.join(RES, "identity.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    out_md.append("## Identity check (A1)\n\n" + ID.round(4).to_markdown(index=False) + "\n")
    for ds in ["llama70b", "frontier"]:
        for tier in ["tier1", "tier2"]:
            sub = M[(M.dataset == ds) & (M.nc_tier == tier)]
            if sub.empty:
                continue
            piv = {}
            for est, g in sub.groupby("estimator"):
                piv[est] = {r.metric: fmt((r.value, r.lo, r.hi), 3 if r.metric in ("nc_fpr", "fdp_flagged") else 2) for r in g.itertuples()}
            out_md.append(f"## Metrics: {ds}, NC {tier}\n\n" + pd.DataFrame(piv).to_markdown() + "\n")
    for ds in ["llama70b", "frontier"]:
        for est in sorted(LB[LB.dataset == ds].estimator.unique()):
            sub = LB[(LB.dataset == ds) & (LB.estimator == est)].sort_values(["group", "rank_absz"])
            out_md.append(f"## Labels: {ds} {est}\n\n" + sub[["label", "group", "prev", "beta_pp", "se_pp", "z", "boot_lo_pp", "boot_hi_pp", "rank_absz", "flagged"]].round(3).to_markdown(index=False) + "\n")
    ag = pd.read_csv(os.path.join(RES, "llama_rederivation_agreement.csv"))
    out_md.append("## Llama real-behavior re-derivation agreement with nebius_features.parquet\n\n" + ag.round(4).to_markdown(index=False) + "\n")
    open(os.path.join(RES, "summary.md"), "w").write("\n".join(out_md))
    print(M[M.nc_tier == "tier1"].round(3).to_string(index=False))
    print(ID.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
