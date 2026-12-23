import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet("nc_features.parquet")
F = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet")
d = pd.concat([df.reset_index(drop=True), F.drop(columns=[c for c in F.columns if c in df.columns]).reset_index(drop=True)], axis=1)
d = d[d.exit_status.str.startswith("submitted") & (d.patch_len > 0)].copy()
d["ctx"] = d.instance_id + "|" + d.model_name
beh = {"created_repro": d.created_repro, "ran_tests": d.ran_tests, "edited_test_file": d.edited_test_file,
       "syntax_err>=3": d.n_syntax_err_edits>=3, "traceback>=3": d.n_traceback_obs>=3, "cmd_not_found": d.n_cmd_not_found>0,
       "no_matches>=3": d.n_no_matches>=3, "pip_install": d.n_pip_install>0, "consec_repeat>=4": d.max_consecutive_repeat>=4,
       "same_cmd>=8": d.max_same_cmd_total>=8, "n_steps>=40": d.n_steps>=40, "n_edits>=10": d.n_edits>=10, "n_search>=6": d.n_search>=6,
       "files_edited>=3": d.n_files_edited>=3, "explore_frac>=0.4": d.frac_before_first_edit>=0.4, "reproduced_before_edit": d.reproduced_before_edit,
       "patch_files>=3": d.patch_n_files>=3, "patch_touches_tests": d.patch_touches_tests}
nc = {"NC:final_claim_word": d.final_claim_word, "NC:final_strong_claim": d.final_strong_claim, "NC:final_hedge": d.final_hedge,
      "NC:post_write_claim": d.post_write_claim, "NC:post_write_pyrun": d.post_write_pyrun, "NC:post_write_nav": d.post_write_nav,
      "NC:n_post_write>=3": d.n_post_write>=3}
def lpm(y, b, g, cl):
    if g is None: yd, bd = y-y.mean(), b-b.mean()
    else: yd = y - y.groupby(g).transform("mean"); bd = b - b.groupby(g).transform("mean")
    den = (bd**2).sum(); beta = (bd*yd).sum()/den; res = yd-beta*bd
    se = np.sqrt(((bd*res).groupby(cl).sum()**2).sum())/den
    return beta, se
y = d.target.astype(float); rows=[]
for name, b in {**beh, **nc}.items():
    b = b.astype(float)
    bp, sp = lpm(y, b, None, d.instance_id); bw, sw = lpm(y, b, d.ctx, d.instance_id)
    rows.append(dict(behavior=name, prev=b.mean(), pooled=bp, pooled_z=bp/sp, within=bw, within_z=bw/sw))
R = pd.DataFrame(rows); R["rank_within_absz"] = R.within_z.abs().rank(ascending=False).astype(int); R["rank_pooled_absz"] = R.pooled_z.abs().rank(ascending=False).astype(int)
print(R.sort_values("rank_within_absz").round(3).to_string(index=False))
top10 = R.sort_values("rank_within_absz").head(10)
print("NCs in within-task top-10 by |z|:", top10.behavior.str.startswith("NC").sum())
print("NC |within| median:", R[R.behavior.str.startswith("NC")].within.abs().median(), " real-behavior |within| median:", R[~R.behavior.str.startswith("NC")].within.abs().median())
