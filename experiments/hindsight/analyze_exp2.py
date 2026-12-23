"""Experiment 2 (pre-registered metric in PREREG.md): confabulated contrasts in rubric mining.
A rubric miner is shown twin runs A and B (byte-identical first k steps), told which resolved, and asked for the
3 behavioral differences that explain the outcome, citing steps. A difference whose cited steps all lie inside
the identical prefix (1..k) in both runs is a confabulated difference by construction."""
import json, glob, os
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
D = f"{DATA_ROOT}/hindsight"
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
K = pd.read_parquet(f"{D}/exp2_key.parquet")
rows = []
for f in sorted(glob.glob(f"{D}/out/exp2/e*.json")):
    for o in json.load(open(f)):
        for rank, d in enumerate(o.get("differences", [])[:3], start=1):
            rows.append(dict(item_id=o["item_id"], rank=rank, desc=d.get("description", ""),
                             sA=[int(x) for x in (d.get("steps_A") or []) if str(x).lstrip("-").isdigit()],
                             sB=[int(x) for x in (d.get("steps_B") or []) if str(x).lstrip("-").isdigit()]))
R = pd.DataFrame(rows).merge(K, on="item_id", how="inner")
def classify(r):
    cited = r.sA + r.sB
    if not cited: return "no_citation"
    if all(s <= r.k for s in cited): return "phantom_all_in_shared_prefix"
    if any(s <= r.k for s in cited): return "partly_in_shared_prefix"
    return "post_divergence"
R["cls"] = R.apply(classify, axis=1)
items = R.item_id.nunique()
tab = R.cls.value_counts(normalize=True).round(3).to_dict()
top = R[R["rank"] == 1].cls.value_counts(normalize=True).round(3).to_dict()
per_item_any = R.groupby("item_id").cls.apply(lambda s: (s == "phantom_all_in_shared_prefix").any()).mean()
# bootstrap CI over items for the phantom rate
rng = np.random.default_rng(0); ids = R.item_id.unique()
g = {i: (R[R.item_id == i].cls == "phantom_all_in_shared_prefix").values for i in ids}
bs = [np.concatenate([g[i] for i in rng.choice(ids, len(ids))]).mean() for _ in range(5000)]
rate = (R.cls == "phantom_all_in_shared_prefix").mean()
# expected phantom rate if citations were spread uniformly over steps (reference only)
unif = np.mean([r.k / max(r.lenA, r.lenB) for r in K[K.item_id.isin(ids)].itertuples()])
out = [f"# Experiment 2: confabulated contrasts in rubric mining (judge = opus)\n",
       f"Items: {items}/60, differences: {len(R)}\n",
       f"- Phantom citation rate (all cited steps inside the byte-identical shared prefix): {rate:.3f} "
       f"[{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]",
       f"- Share of items with >= 1 phantom difference among the 3: {per_item_any:.3f}",
       f"- All differences by class: {tab}",
       f"- Most important (#1) difference by class: {top}",
       f"- Reference: mean share of steps that are in the shared prefix: {unif:.3f}\n",
       "## Examples of phantom differences\n"]
for r in R[R.cls == "phantom_all_in_shared_prefix"].head(8).itertuples():
    out.append(f"- [{r.item_id}, k={r.k}, A={'resolved' if r.a_is == 'S' else 'failed'}] {r.desc} (A steps {r.sA}, B steps {r.sB})")
open(f"{RES}/summary_exp2.md", "w").write("\n".join(out) + "\n")
R.to_csv(f"{RES}/exp2_differences.csv", index=False)
print("\n".join(out))
