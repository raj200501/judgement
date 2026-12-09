import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
exec(open(__file__.replace('guard_value.py','guard_shift2.py')).read().split("def kill_times")[0])  # reuse model + T
def kill_times(rows, tau):
    r = rows[rows.p < tau]; return r.groupby('tid').t.min()
ft = T.copy()
# sibling (fresh restart) success rate per (model, task), leave-one-out
grp = ft.groupby(['model','inst']).y
ft['sum'] = grp.transform('sum'); ft['cnt'] = grp.transform('count')
ft['p_restart'] = (ft['sum'] - ft.y) / (ft.cnt - 1).where(ft.cnt > 1)
cal_ids = T.index[(T.model=='swe-agent-llama-70b') & T.inst.isin(cal_t)]
for q in [0.02, 0.05, 0.10]:
    tau = np.quantile(T.loc[cal_ids][T.loc[cal_ids].y==1].minp, q)
    for name, ids in [('70B held-out', T.index[(T.model=='swe-agent-llama-70b') & T.inst.isin(te_t)]),
                      ('8B fleet', T.index[T.model=='swe-agent-llama-8b'])]:
        kt = kill_times(S[S.tid.isin(ids)], tau).reindex(ids)
        d = ft.loc[ids].assign(kill_t=kt); f = d[d.kill_t.notna() & d.p_restart.notna()]
        cont = f.y.mean(); rest = f.p_restart.mean()
        # extra steps: restart costs a fresh run (mean length of siblings) vs remaining steps of current run
        print(f'target false-kill {q:.2f} | {name:12s}: flagged={len(f):6d}  P(succ|continue)={cont:.3f}  P(succ|fresh restart)={rest:.3f}  value of restart={rest-cont:+.3f}  (flagged on tasks w/ any sibling success: {(f.p_restart>0).mean():.2f})')
