"""Staggered canary: arm A = 70B, arm B = 8B (shared tasks). Sessions arrive 1/min per arm, 1 step/min.
At calendar time tau, compare naive success among COMPLETED sessions vs true eventual success."""
import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
ft = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_features.parquet', columns=['instance_id','model_name','target','n_steps','verified_after_last_edit'])
ft['L'] = ft.n_steps.clip(lower=1); ft['y'] = ft.target.astype(float)
shared = set(ft[ft.model_name=='swe-agent-llama-8b'].instance_id)
pools = {}
for arm, sel in [('70B', ft.model_name=='swe-agent-llama-70b'), ('8B', ft.model_name=='swe-agent-llama-8b'),
                 ('70B-verifies', (ft.model_name=='swe-agent-llama-70b') & ft.verified_after_last_edit),
                 ('70B-noverify', (ft.model_name=='swe-agent-llama-70b') & ~ft.verified_after_last_edit)]:
    d = ft[sel & ft.instance_id.isin(shared)]
    pools[arm] = {k:(g.L.values, g.y.values) for k,g in d.groupby('instance_id')}
common = set.intersection(*[set(p) for p in pools.values()]); common = sorted(common)
print('tasks in all pools', len(common))
def truth(arm): return np.mean([pools[arm][k][1].mean() for k in common]), np.mean([pools[arm][k][0].mean() for k in common])
for arm in pools: print(arm, 'true eventual success %.3f, mean steps %.1f' % truth(arm))
rng = np.random.default_rng(0)
def stream(arm, n, rng):
    ks = rng.choice(len(common), n); L = np.empty(n); y = np.empty(n)
    for j,k in enumerate(ks):
        Ls, ys = pools[arm][common[k]]; i = rng.integers(len(Ls)); L[j]=Ls[i]; y[j]=ys[i]
    arr = np.sort(rng.uniform(0, n, n))  # ~1 arrival/min
    return arr, L, y
for A, B in [('70B','8B'), ('70B-noverify','70B-verifies')]:
    tA, tB = truth(A)[0], truth(B)[0]
    print(f'\n{A} vs {B}: true diff (B-A) = {tB-tA:+.3f}')
    res = {tau: [] for tau in [30, 60, 120, 240, 480]}
    for rep in range(300):
        aA, LA, yA = stream(A, 600, rng); aB, LB, yB = stream(B, 600, rng)
        for tau in res:
            cA = (aA + LA <= tau) & (aA <= tau); cB = (aB + LB <= tau) & (aB <= tau)
            stA = (aA <= tau).sum(); stB = (aB <= tau).sum()
            if cA.sum() < 5 or cB.sum() < 5: continue
            res[tau].append((yB[cB].mean() - yA[cA].mean(), cA.sum()/stA, cB.sum()/stB, yA[cA].mean(), yB[cB].mean()))
    for tau, v in res.items():
        v = np.array(v)
        print(f'  t={tau:4d} min: naive completed-only diff = {v[:,0].mean():+.3f} (bias {v[:,0].mean()-(tB-tA):+.3f}); frac completed A={v[:,1].mean():.2f} B={v[:,2].mean():.2f}; succ among completed A={v[:,3].mean():.3f} (true {tA:.3f}) B={v[:,4].mean():.3f} (true {tB:.3f})')
