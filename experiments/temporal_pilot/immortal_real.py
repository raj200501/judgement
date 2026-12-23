import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
ft = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_features.parquet')
d = ft[ft.model_name=='swe-agent-llama-70b'].reset_index(drop=True)
d['y'] = d.target.astype(float); cnt = d.groupby('instance_id').size(); d = d[d.instance_id.map(cnt)>=4].reset_index(drop=True)
S = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_step_feats.parquet'); S = S[S.model=='swe-agent-llama-70b']; S = S[S.instance_id.map(cnt).fillna(0)>=4]
def fe(y, b, g):
    yd = y - y.groupby(g).transform('mean'); bd = b - b.groupby(g).transform('mean'); den = (bd**2).sum()
    beta = (bd*yd).sum()/den; res = yd - beta*bd
    se = np.sqrt(((bd*res).groupby(g).sum()**2).sum())/den
    return beta, se
def fe2(y, b, g, w=None):  # FE within strata g (task x landmark), cluster by task
    return fe(y,b,g)
beh = {  # name: (ever-exhibited from traj features, landmark exposure from step feats)
 'n_search>=6':      (lambda x: x.n_search>=6,          lambda s: s.n_search>=6),
 'no_matches>=3':    (lambda x: x.n_no_matches>=3,      lambda s: s.n_nomatch>=3),
 'traceback>=3':     (lambda x: x.n_traceback_obs>=3,   lambda s: s.n_tb>=3),
 'syntax_err>=1':    (lambda x: x.n_syntax_err_edits>=1,lambda s: s.n_synerr>=1),
 'edits>=3':         (lambda x: x.n_edits>=3,           lambda s: s.n_edit>=3),
 'created_repro':    (lambda x: x.created_repro,        lambda s: s.created_repro==1),
 'ran_tests':        (lambda x: x.ran_tests,            lambda s: s.n_test>=1),
 'loop(rep>=3)':     (lambda x: x.max_consecutive_repeat>=3, lambda s: s.max_rep>=3),
 'claimed_fixed':    (lambda x: x.claimed_fixed,        lambda s: s.claimed==1),
 'python_runs>=3':   (lambda x: x.n_python_runs>=3,     lambda s: s.n_pyrun>=3),
}
rows=[]
for nm,(fe_ever, fe_lm) in beh.items():
    b = fe_ever(d).astype(float); be, se_e = fe(d.y, b, d.instance_id)
    nv = d.y[b==1].mean()-d.y[b==0].mean()
    out = dict(behavior=nm, prev_ever=b.mean(), naive=nv*100, within_ever=be*100, z_ever=be/se_e)
    # stacked landmarks t in {10,15,20}: strata = task x landmark, cluster by task
    L = S[S.t.isin([10,15,20])].copy(); L['b'] = fe_lm(L).astype(float); L['g'] = L.instance_id + '#' + L.t.astype(str)
    yd = L.y - L.groupby('g').y.transform('mean'); bd = L.b - L.groupby('g').b.transform('mean'); den=(bd**2).sum()
    beta=(bd*yd).sum()/den; res=yd-beta*bd; se=np.sqrt(((bd*res).groupby(L.instance_id).sum()**2).sum())/den
    out.update(landmark_within=beta*100, z_lm=beta/se)
    rows.append(out)
R = pd.DataFrame(rows); print(R.round(2).to_string(index=False))
