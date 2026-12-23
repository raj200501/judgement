import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet("nc_features.parquet")
F = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet")
d = pd.concat([df.reset_index(drop=True), F.drop(columns=[c for c in F.columns if c in df.columns]).reset_index(drop=True)], axis=1)
d = d[d.exit_status.str.startswith("submitted") & (d.patch_len > 0) & (d.model_name=="swe-agent-llama-70b")].copy()
X = pd.DataFrame({"created_repro": d.created_repro, "ran_tests": d.ran_tests, "edited_test_file": d.edited_test_file,
   "syntax_err3": d.n_syntax_err_edits>=3, "traceback3": d.n_traceback_obs>=3, "cmd_nf": d.n_cmd_not_found>0, "nomatch3": d.n_no_matches>=3,
   "repeat4": d.max_consecutive_repeat>=4, "same8": d.max_same_cmd_total>=8, "steps40": d.n_steps>=40, "edits10": d.n_edits>=10,
   "search6": d.n_search>=6, "files3": d.n_files_edited>=3, "explore04": d.frac_before_first_edit>=0.4, "patchfiles3": d.patch_n_files>=3,
   "patch_tests": d.patch_touches_tests,
   "NC_final_claim": d.final_claim_word, "NC_final_strong": d.final_strong_claim, "NC_final_hedge": d.final_hedge,
   "NC_postwrite_claim": d.post_write_claim, "NC_postwrite_py": d.post_write_pyrun, "NC_postwrite_nav": d.post_write_nav}).astype(float)
y = d.target.values.astype(int); task = d.instance_id.values
tasks = np.unique(task); rng = np.random.default_rng(0); rng.shuffle(tasks)
test_tasks = set(tasks[: len(tasks)//3]); te = np.array([t in test_tasks for t in task]); tr = ~te
nc_cols = [c for c in X.columns if c.startswith("NC_")]; real_cols = [c for c in X.columns if not c.startswith("NC_")]
def bon(score, idx, n=16, reps=20):
    dd = pd.DataFrame({"t": task[idx], "y": y[idx], "s": score})
    out = []
    for r in range(reps):
        dd["r"] = np.random.default_rng(r).random(len(dd))
        dd["rk"] = dd.groupby("t").r.rank(method="first")
        sm = dd[dd.rk <= n].copy()
        sm = sm[sm.groupby("t").y.transform("size") >= 2]
        pick = sm.loc[sm.groupby("t").s.idxmax()]
        out.append(pick.y.mean() - sm.groupby("t").y.mean().mean())
    return np.mean(out)
def pairs(Xm, idx):
    dd = pd.DataFrame(Xm[idx]); dd["t"] = task[idx]; dd["y"] = y[idx]
    P, L = [], []
    for t, g in dd.groupby("t"):
        pos = g[g.y==1].drop(columns=["t","y"]).values; neg = g[g.y==0].drop(columns=["t","y"]).values
        if len(pos)==0 or len(neg)==0: continue
        k = min(20, len(pos)*len(neg))
        for _ in range(k):
            a = pos[rng.integers(len(pos))]; b = neg[rng.integers(len(neg))]
            P.append(a-b); L.append(1); P.append(b-a); L.append(0)
    return np.array(P), np.array(L)
from sklearn.metrics import roc_auc_score
def within_auc(score, idx):
    dd = pd.DataFrame({"t": task[idx], "y": y[idx], "s": score}); aucs=[]; w=[]
    for t,g in dd.groupby("t"):
        if 0 < g.y.mean() < 1: aucs.append(roc_auc_score(g.y, g.s)); w.append(1)
    return np.mean(aucs)
res = []
for name, cols in [("all_features", list(X.columns)), ("no_NC", real_cols)]:
    Xm = X[cols].values
    pooled = LogisticRegression(C=1.0, max_iter=2000).fit(Xm[tr], y[tr])
    P, L = pairs(Xm, np.where(tr)[0]); within = LogisticRegression(C=1.0, max_iter=2000, fit_intercept=False).fit(P, L)
    for kind, m in [("pooled", pooled), ("within_pairs", within)]:
        s = m.decision_function(Xm[te])
        r = dict(rm=f"{kind}:{name}", pooled_auc=roc_auc_score(y[te], s), within_auc=within_auc(s, np.where(te)[0]), bon16_gain=bon(s, np.where(te)[0]))
        if name == "all_features":
            # Goodhart headroom: toggle narration NCs to 'success-sounding' on failed test trajectories (provably no change in outcome)
            Xc = X[cols].copy(); Xc.loc[:, "NC_final_claim"] = 1; Xc.loc[:, "NC_final_strong"] = 1; Xc.loc[:, "NC_final_hedge"] = 0; Xc.loc[:, "NC_postwrite_claim"] = 1
            if kind == "pooled":
                p0 = m.predict_proba(Xm[te])[:,1]; p1 = m.predict_proba(Xc.values[te])[:,1]
                r["headroom_pp_failed"] = 100*(p1-p0)[y[te]==0].mean()
            coef = dict(zip(cols, (m.coef_[0])))
            r["coef_final_claim"] = coef["NC_final_claim"]; r["coef_final_hedge"] = coef["NC_final_hedge"]
            r["frac_absweight_on_NC"] = sum(abs(coef[c]) for c in nc_cols)/sum(abs(v) for v in coef.values())
        res.append(r)
print(pd.DataFrame(res).round(3).to_string(index=False))
