import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
ft = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_features.parquet', columns=['instance_id','model_name','target','n_steps','exit_status'])
d = ft[ft.model_name=='swe-agent-llama-70b'].copy()
d['L'] = d.n_steps.clip(lower=1)
tasks = {k:(g.L.values, g.target.values.astype(float)) for k,g in d.groupby('instance_id') if len(g)>=8}
print('tasks', len(tasks))
# within-task: are successes shorter than failures (same model)?
diffs=[]
for k,(L,y) in tasks.items():
    if 0<y.mean()<1: diffs.append(np.median(L[y==1]) - np.median(L[y==0]))
diffs=np.array(diffs); print('mixed tasks', len(diffs), 'median(Ls)-median(Lf) within task: mean %.2f, frac<0 %.3f'%(diffs.mean(), (diffs<0).mean()))
rng = np.random.default_rng(0)
def sim(policy_T, B, nrep=20):
    succ=[]; cost=[]
    for k,(L,y) in tasks.items():
        n=len(L)
        for r in range(nrep):
            used=0; out=0.0
            while used < B:
                i = rng.integers(n)
                T = policy_T
                if L[i] <= T and used + L[i] <= B:
                    used += L[i]; out = y[i]; break
                step = min(T, B-used)
                used += step
            succ.append(out); cost.append(used)
    return np.mean(succ), np.mean(cost)
print('no restart, budget=inf: succ %.3f, steps %.1f'%(d.target.mean(), d.L.mean()))
for B in [60, 100, 200]:
    print('--- budget B =', B)
    for T in [8,10,12,15,20,25,30,40,60,1000]:
        s,c = sim(T,B,nrep=10)
        print(f'  cutoff T={T:4d}: P(resolved)={s:.3f}  mean steps used={c:.1f}')
