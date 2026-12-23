import pandas as pd, numpy as np
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
ft = pd.read_parquet(f'{DATA_ROOT}/derived/nebius_features.parquet')
d = ft[ft.model_name=='swe-agent-llama-70b'].reset_index(drop=True)
d['y'] = d.target.astype(float); d['L'] = d.n_steps.clip(lower=1)
cnt = d.groupby('instance_id').size(); d = d[d.instance_id.map(cnt)>=4].reset_index(drop=True)
def fe(y, b, g):
    yd = y - y.groupby(g).transform('mean'); bd = b - b.groupby(g).transform('mean'); den = (bd**2).sum()
    beta = (bd*yd).sum()/den; res = yd - beta*bd
    se = np.sqrt(((bd*res).groupby(g).sum()**2).sum())/den
    return beta, se
def naive(y,b,g):
    beta = y[b==1].mean()-y[b==0].mean()
    # cluster-robust se for difference in means via LPM
    X = b - b.mean(); res = (y - y.mean()) - beta*X
    se = np.sqrt(((X*res).groupby(g).sum()**2).sum())/(X**2).sum()
    return beta, se
rng = np.random.default_rng(0)
print('PLACEBO: per-step i.i.d. Bernoulli(p) judge false-positive; session label = any flag')
for p in [0.005, 0.01, 0.02, 0.05]:
    first_flag = rng.geometric(p, size=len(d))  # step index of first false flag
    sess = (first_flag <= d.L).astype(float)
    b1,s1 = naive(d.y, sess, d.instance_id); b2,s2 = fe(d.y, sess, d.instance_id)
    # landmark at t=10: among runs alive at 10 (L>10), exposure = flagged in first 10 steps
    out=[]
    for t in [10,20]:
        m = d.L > t
        ex = (first_flag[m.values] <= t).astype(float)
        b3,s3 = fe(d.y[m], pd.Series(ex, index=d.index[m]), d.instance_id[m])
        out.append(f'landmark@{t} within {b3*100:+.2f}pp (z {b3/s3:+.1f})')
    print(f' p={p}: prevalence {sess.mean():.2f} | naive {b1*100:+.2f}pp (z {b1/s1:+.1f}) | within-task {b2*100:+.2f}pp (z {b2/s2:+.1f}) | ' + ' | '.join(out))
