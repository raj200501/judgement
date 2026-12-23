import pandas as pd, numpy as np
from scipy import stats
import os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet")
df["y"] = df.target.astype(float)
B = {
 "created_repro": df.created_repro,
 "ran_tests": df.ran_tests,
 "edited_test_file": df.edited_test_file,
 "verified_after_last_edit": df.verified_after_last_edit,
 "submitted": df.submitted,
 "submit_after_traceback": df.submit_after_traceback,
 "claimed_fixed": df.claimed_fixed,
 "claimed_fixed_unverified": df.claimed_fixed_unverified,
 "patch_touches_tests": df.patch_touches_tests,
 "syntax_err_edits>=3": df.n_syntax_err_edits >= 3,
 "traceback_obs>=3": df.n_traceback_obs >= 3,
 "cmd_not_found>0": df.n_cmd_not_found > 0,
 "no_matches>=3": df.n_no_matches >= 3,
 "pip_install>0": df.n_pip_install > 0,
 "python_c>0": df.n_python_c > 0,
 "consec_repeat>=4": df.max_consecutive_repeat >= 4,
 "same_cmd_total>=8": df.max_same_cmd_total >= 8,
 "n_steps>=40": df.n_steps >= 40,
 "n_edits>=10": df.n_edits >= 10,
 "n_search>=6": df.n_search >= 6,
 "files_edited>=3": df.n_files_edited >= 3,
 "patch_files>=3": df.patch_n_files >= 3,
 "explore_frac>=0.4": df.frac_before_first_edit >= 0.4,
 "rm_used": df.n_rm > 0,
 "exit_context": df.exit_status.str.contains("exit_context"),
}
def demean(x, g):
    return x - x.groupby(g).transform("mean")
rows = []
g_inst = df.instance_id
g_im = df.instance_id + "||" + df.model_name
for name, b in B.items():
    b = b.astype(float)
    p1, p0 = df.y[b==1].mean(), df.y[b==0].mean()
    naive = p1 - p0
    # within-instance LPM via demeaning (FE)
    for gname, g in (("inst", g_inst), ("inst_model", g_im)):
        yd, bd = demean(df.y, g), demean(b, g)
        denom = (bd**2).sum()
        beta = (bd*yd).sum()/denom if denom > 0 else np.nan
        # cluster-robust SE by instance
        resid = yd - beta*bd
        sc = (bd*resid).groupby(g_inst).sum()
        se = np.sqrt((sc**2).sum())/denom if denom>0 else np.nan
        if gname == "inst": fe, fe_se = beta, se
        else: fe2, fe2_se = beta, se
    # naive SE cluster by instance too
    bd0 = b - b.mean(); yd0 = df.y - df.y.mean(); d0 = (bd0**2).sum()
    beta0 = (bd0*yd0).sum()/d0; r0 = yd0 - beta0*bd0
    se0 = np.sqrt(((bd0*r0).groupby(g_inst).sum()**2).sum())/d0
    rows.append(dict(behavior=name, prev=b.mean(), p_succ_if_B=p1, p_succ_if_notB=p0, naive=naive, naive_se=se0,
                     within_inst=fe, wi_se=fe_se, within_inst_model=fe2, wim_se=fe2_se))
R = pd.DataFrame(rows)
R["naive_z"] = R.naive/R.naive_se; R["wi_z"] = R.within_inst/R.wi_se
R["sign_flip"] = np.sign(R.naive) != np.sign(R.within_inst)
R["sig_flip"] = R.sign_flip & (R.naive_z.abs()>2) & (R.wi_z.abs()>2)
R["ratio"] = R.within_inst/R.naive
pd.set_option("display.width", 250)
print(R.sort_values("naive").round(3).to_string(index=False))
print("\nsign flips:", R.sign_flip.sum(), "significant both & flipped:", R.sig_flip.sum())
print("naive-significant but within-instance n.s.:", ((R.naive_z.abs()>2)&(R.wi_z.abs()<=2)).sum())
# rank correlation
print("Spearman naive vs within:", stats.spearmanr(R.naive, R.within_inst))
R.to_csv(os.path.join(HERE, "confounding_pilot_results.csv"), index=False)
