"""Can production-feasible adjustments (no task replicates) recover within-task behavior effects?
- scenario buckets: KMeans clusters of TF-IDF(issue text) (no instance identity)
- prognostic score: cross-fitted P(success | issue text) from instances in other folds
Simulate production: ONE random attempt per instance (repeat over several draws)."""
import pandas as pd, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
import statsmodels.api as sm
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
rng = np.random.default_rng(0)
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet")
df["y"] = df.target.astype(float)
R = pd.read_csv(os.path.join(HERE, "confounding_pilot_results.csv")).set_index("behavior")
Bdef = {
 "exit_context": lambda d: d.exit_status.str.contains("exit_context"),
 "same_cmd_total>=8": lambda d: d.max_same_cmd_total >= 8,
 "n_steps>=40": lambda d: d.n_steps >= 40,
 "consec_repeat>=4": lambda d: d.max_consecutive_repeat >= 4,
 "n_edits>=10": lambda d: d.n_edits >= 10,
 "n_search>=6": lambda d: d.n_search >= 6,
 "syntax_err_edits>=3": lambda d: d.n_syntax_err_edits >= 3,
 "no_matches>=3": lambda d: d.n_no_matches >= 3,
 "cmd_not_found>0": lambda d: d.n_cmd_not_found > 0,
 "patch_files>=3": lambda d: d.patch_n_files >= 3,
 "traceback_obs>=3": lambda d: d.n_traceback_obs >= 3,
 "patch_touches_tests": lambda d: d.patch_touches_tests,
 "files_edited>=3": lambda d: d.n_files_edited >= 3,
 "explore_frac>=0.4": lambda d: d.frac_before_first_edit >= 0.4,
 "created_repro": lambda d: d.created_repro,
 "ran_tests": lambda d: d.ran_tests,
 "edited_test_file": lambda d: d.edited_test_file,
 "verified_after_last_edit": lambda d: d.verified_after_last_edit,
 "claimed_fixed": lambda d: d.claimed_fixed,
 "rm_used": lambda d: d.n_rm > 0,
 "submitted": lambda d: d.submitted,
}
inst = df.groupby("instance_id").agg(issue=("issue_text","first"), sr=("y","mean")).reset_index()
X = TfidfVectorizer(max_features=50000, ngram_range=(1,2), sublinear_tf=True, min_df=2).fit_transform(inst.issue)
Z = TruncatedSVD(128, random_state=0).fit_transform(X)
for k in (50, 200):
    inst[f"bucket{k}"] = KMeans(k, n_init=3, random_state=0).fit_predict(Z)
# cross-fitted prognostic score: predict instance success (mean over attempts > 0) from text, out-of-fold
inst["prog"] = np.nan
folds = np.arange(len(inst)) % 5; rng.shuffle(folds)
for f in range(5):
    tr, te = folds != f, folds == f
    clf = LogisticRegression(C=1.0, max_iter=2000).fit(Z[tr], (inst.sr[tr] > 0).astype(int))
    inst.loc[te, "prog"] = clf.predict_proba(Z[te])[:,1]
from sklearn.metrics import roc_auc_score
HERE = os.path.dirname(os.path.abspath(__file__))
print("prognostic AUC (any success):", round(roc_auc_score(inst.sr > 0, inst.prog),3))
df = df.merge(inst[["instance_id","bucket50","bucket200","prog"]], on="instance_id")

def fe_beta(y, b, g):
    yd = y - y.groupby(g).transform("mean"); bd = b - b.groupby(g).transform("mean")
    den = (bd**2).sum(); return (bd*yd).sum()/den if den > 0 else np.nan

res = {name: {"naive": [], "b50": [], "b200": [], "prog": [], "prog_b200": []} for name in Bdef}
for draw in range(20):
    one = df.groupby("instance_id", group_keys=False).apply(lambda x: x.sample(1, random_state=int(rng.integers(1e9))))
    for name, fn in Bdef.items():
        b = fn(one).astype(float); y = one.y
        res[name]["naive"].append(b[y.index].pipe(lambda bb: y[bb==1].mean() - y[bb==0].mean()))
        res[name]["b50"].append(fe_beta(y, b, one.bucket50))
        res[name]["b200"].append(fe_beta(y, b, one.bucket200))
        Xp = sm.add_constant(np.column_stack([b, one.prog, one.prog**2]))
        res[name]["prog"].append(sm.OLS(y.values, Xp).fit().params[1])
        # prognostic + bucket FE
        yd = y - y.groupby(one.bucket200).transform("mean")
        M = np.column_stack([b, one.prog]); Md = M - pd.DataFrame(M, index=one.index).groupby(one.bucket200.values).transform("mean").values
        res[name]["prog_b200"].append(np.linalg.lstsq(Md, yd.values, rcond=None)[0][0])
rows = []
for name in Bdef:
    r = {k: np.nanmean(v) for k, v in res[name].items()}
    r["behavior"] = name; r["within_task_gold"] = R.loc[name, "within_inst"]; r["naive_all"] = R.loc[name, "naive"]
    rows.append(r)
T = pd.DataFrame(rows).set_index("behavior")
cols = ["naive","b50","b200","prog","prog_b200"]
pd.set_option("display.width", 250)
print(T[["naive_all","within_task_gold"]+cols].round(3).to_string())
gold = T.within_task_gold
for c in cols:
    err = (T[c]-gold); print(f"{c:10s} MAE vs within-task gold: {err.abs().mean():.4f}   mean |est|/|gold| ratio: {(T[c].abs()/gold.abs()).median():.2f}  spearman: {T[c].corr(gold, method='spearman'):.3f}")
T.to_csv(os.path.join(HERE, "bucket_adjust_results.csv"))
