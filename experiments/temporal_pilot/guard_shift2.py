import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
S = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_step_feats.parquet').reset_index(drop=True)
newtraj = (S.t <= S.t.shift(1, fill_value=10**9)) | (S.instance_id != S.instance_id.shift(1)) | (S.n_steps != S.n_steps.shift(1))
S['tid'] = newtraj.cumsum()
feats = ['t','issue_chars','chars','n_edit','n_search','n_nav','n_create','n_run','n_other','n_tb','n_synerr','n_nomatch','n_test','n_pyrun',
         'created_repro','claimed','max_rep','cur_rep','max_same','distinct_frac','first_edit','since_last_edit','verified_after_edit','r5_edit','r5_err','r5_nav','r5_obslen']
S['last_a_code'] = S.last_a.map({k:i for i,k in enumerate(sorted(S.last_a.unique()))}); feats.append('last_a_code')
m70 = (S.model=='swe-agent-llama-70b').values
tasks = np.array(sorted(S[m70].instance_id.unique())); rng = np.random.default_rng(0); rng.shuffle(tasks)
n = len(tasks); tr_t, cal_t, te_t = set(tasks[:n//2]), set(tasks[n//2:int(.7*n)]), set(tasks[int(.7*n):])
TR = S[m70 & S.instance_id.isin(tr_t).values]
TR = TR.sample(min(len(TR), 150000), random_state=0)
clf = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.1, max_leaf_nodes=31, random_state=0).fit(TR[feats], TR.y)
S['p'] = clf.predict_proba(S[feats])[:,1]
T = S.groupby('tid').agg(y=('y','first'), L=('n_steps','first'), inst=('instance_id','first'), model=('model','first'), minp=('p','min'))
def kill_times(rows, tau):
    r = rows[rows.p < tau]; return r.groupby('tid').t.min()
def summarize(name, tids, tau):
    info = T.loc[tids].copy(); kt = kill_times(S[S.tid.isin(tids)], tau); info['kill_t'] = kt.reindex(info.index)
    killed = info.kill_t.notna(); succ = info.y==1
    fk = (killed & succ).sum()/max(succ.sum(),1)
    saved = (info.L - info.kill_t).where(killed, 0).clip(lower=0).sum()/info.L.sum()
    print(f'{name:20s} n={len(info):6d} base_succ={info.y.mean():.3f} kill_rate={killed.mean():.3f} FALSE-KILL={fk:.3f} | observed succ among non-killed={info.y[~killed].mean():.3f} '
          f'| true succ after kills (no restart)={(succ&~killed).mean():.3f} | compute saved={saved:.3f}')
    return info
cal_ids = T.index[(T.model=='swe-agent-llama-70b') & T.inst.isin(cal_t)]
tau = np.quantile(T.loc[cal_ids][T.loc[cal_ids].y==1].minp, 0.05)
print('tau (5% false-kill on 70B calibration successes):', round(tau,4))
summarize('70B calibration', cal_ids, tau)
te = summarize('70B held-out tasks', T.index[(T.model=='swe-agent-llama-70b') & T.inst.isin(te_t)], tau)
summarize('8B fleet (shift)', T.index[T.model=='swe-agent-llama-8b'], tau)
summarize('405B fleet (shift)', T.index[T.model=='swe-agent-llama-405b'], tau)
# shared-task comparison 8B vs 70B (same tasks)
sh8 = set(T[T.model=='swe-agent-llama-8b'].inst)
summarize('70B on 8B tasks', T.index[(T.model=='swe-agent-llama-70b') & T.inst.isin(sh8) & T.inst.isin(te_t|cal_t)], tau)
summarize('8B on same tasks', T.index[(T.model=='swe-agent-llama-8b') & T.inst.isin(te_t|cal_t)], tau)
# difficulty-conditional false kill (70B held-out): task success-rate terciles
rate = T[T.model=='swe-agent-llama-70b'].groupby('inst').y.mean()
te['task_rate'] = te.inst.map(rate)
te['bin'] = pd.qcut(te.task_rate.rank(method='first'), 3, labels=['hard','mid','easy'])
for b, d in te.groupby('bin', observed=True):
    s = d.y==1; k = d.kill_t.notna()
    print(f'   70B held-out {b:4s} tasks: successes={s.sum():5d}  false-kill={(k&s).sum()/max(s.sum(),1):.3f}  kill_rate={k.mean():.3f}')
