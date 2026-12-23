"""Within-(config, task) associations of code-detectable behaviors with resolve, per configuration (5 runs/task).
Tests whether the 'right hill' differs by model."""
import pandas as pd, numpy as np, re, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
df = pd.read_parquet(f"{DATA_ROOT}/derived/rebench_actions.parquet")
df = df[df.n_tool_calls > 0]
REPRO = re.compile(r"(cat\s*>+\s*\S*(repro|reproduce|test_issue|debug|check_|verify)\S*|(create|write)[^\n]{0,80}(repro|reproduce|test_issue)|python3?\s+\S*(repro|reproduce|test_issue|debug)\S*\.py)", re.I)
TEST = re.compile(r"(pytest|python3?\s+-m\s+(pytest|unittest)|\btox\b|manage\.py\s+test|runtests)", re.I)
def feats(acts):
    txt = [a.split("::",1)[1] if "::" in a else a for a in acts]
    tools = [a.split("::",1)[0] for a in acts]
    edits = [i for i,(t,x) in enumerate(zip(tools, txt)) if t.lower() in ("edit","replace","write","create","edit_terminal") or re.search(r"sed\s+-i|apply_patch|>\s*\S+\.py", x)]
    first_edit = edits[0] if edits else len(acts)
    rep = [i for i,x in enumerate(txt) if REPRO.search(x)]
    tst = [i for i,x in enumerate(txt) if TEST.search(x)]
    return dict(repro=len(rep) > 0, repro_before_edit=any(i < first_edit for i in rep), ran_tests=len(tst) > 0,
                tests_before_edit=any(i < first_edit for i in tst), many_calls=len(acts) >= 60, git_diff=any("git diff" in x for x in txt),
                explore_frac=(first_edit/len(acts)) >= 0.5)
F = pd.DataFrame([feats(a) for a in df.acts], index=df.index)
df = pd.concat([df, F], axis=1)
def fe(y, b, g, cl):
    yd = y - y.groupby(g).transform("mean"); bd = b - b.groupby(g).transform("mean"); den = (bd**2).sum()
    if den < 3: return np.nan, np.nan
    beta = (bd*yd).sum()/den; r = yd - beta*bd; se = np.sqrt(((bd*r).groupby(cl).sum()**2).sum())/den
    return beta, se
out = []
for cfg, g in df.groupby("config"):
    r = {"config": cfg, "resolve": g.y.mean()}
    for b in ["repro_before_edit","ran_tests","tests_before_edit","many_calls","explore_frac","git_diff"]:
        bb = g[b].astype(float); beta, se = fe(g.y.astype(float), bb, g.instance_id, g.instance_id)
        r[b+"_prev"] = bb.mean(); r[b] = beta; r[b+"_z"] = beta/se if se and se > 0 else np.nan
    out.append(r)
O = pd.DataFrame(out).sort_values("resolve")
pd.set_option("display.width", 250)
cols = ["config","resolve"] + [c for b in ["repro_before_edit","ran_tests","many_calls","explore_frac"] for c in (b+"_prev", b, b+"_z")]
print(O[cols].round(3).to_string(index=False))
O.to_csv(os.path.join(HERE, "rebench_behaviors_by_model.csv"), index=False)
