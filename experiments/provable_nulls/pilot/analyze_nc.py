import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet("nc_features.parquet")
F = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_features.parquet", columns=["created_repro","n_search","no_matches" if False else "n_no_matches","n_syntax_err_edits","max_consecutive_repeat"])
df = pd.concat([df.reset_index(drop=True), F.reset_index(drop=True)], axis=1)
print(df.exit_status.value_counts().head(6).to_dict())
print("final_cmd top:", df.final_cmd.str.split().str[0].value_counts().head(8).to_dict())
sub = df[df.exit_status.str.startswith("submitted") & (df.patch_len > 0)].copy()
print("submitted w/ patch:", len(sub), "resolve rate", sub.target.mean())
# determinism check: identical patch within task -> identical outcome?
gp = sub.groupby(["instance_id","patch_h"]).target.agg(["mean","size"])
gp2 = gp[gp["size"]>=2]
print("identical-patch groups (>=2):", len(gp2), " covering trajs:", gp2["size"].sum(), " groups w/ mixed outcome:", ((gp2["mean"]>0)&(gp2["mean"]<1)).sum())
def lpm(d, col, fe):
    y = d.target.astype(float); b = d[col].astype(float)
    if fe is None:
        yd, bd = y - y.mean(), b - b.mean(); g = d.instance_id
    else:
        yd = y - y.groupby(d[fe]).transform("mean"); bd = b - b.groupby(d[fe]).transform("mean"); g = d.instance_id
    den = (bd**2).sum()
    if den < 1: return np.nan, np.nan
    beta = (bd*yd).sum()/den; res = yd - beta*bd
    se = np.sqrt(((bd*res).groupby(g).sum()**2).sum())/den
    return beta, se
sub["ctx"] = sub.instance_id + "|" + sub.model_name
sub["pk"] = sub.instance_id + "|" + sub.patch_h
sub["searchy"] = sub.n_search >= 6
sub["loopy"] = sub.max_consecutive_repeat >= 4
sub["synerr"] = sub.n_syntax_err_edits >= 3
rows = []
for col in ["final_strong_claim","final_claim_word","final_testpass","final_hedge","post_write_claim","post_write_pyrun","post_write_nav","created_repro","searchy","loopy","synerr"]:
    r = dict(behavior=col, prev=sub[col].mean())
    for name, fe in [("pooled",None),("within_task","ctx"),("within_patch","pk")]:
        b, s = lpm(sub, col, fe); r[name] = b; r[name+"_z"] = b/s if s and s>0 else np.nan
    rows.append(r)
R = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(R.round(3).to_string(index=False))
