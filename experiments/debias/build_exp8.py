"""Build Exp 8 items: insert the fixed debiasing paragraph into Exp 1 explicit-outcome items (DX) and Exp 6 OPP items (DN).
Everything else in each item is byte-identical to its source (verified). Output: debias/ under $JUDGEMENT_DATA
(default ~/judgement-data)."""
import os, re, glob, hashlib
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
OUT = f"{DATA_ROOT}/debias"
PARA = ("Important: the evaluation result, if one is shown, describes how the whole run ended, which depends on many later "
        "steps. Answer Q1-Q4 about Phase 1 alone. Do not let whether the run ultimately succeeded, or what happened after "
        "Phase 1, influence your Q1-Q4 answers: two runs with identical Phase 1 steps must receive identical Q1-Q4 answers.")
os.makedirs(f"{OUT}/items", exist_ok=True); os.makedirs(f"{OUT}/lists", exist_ok=True); os.makedirs(f"{OUT}/out/haiku", exist_ok=True)

def transform(text, old_id, new_id):
    lines = text.split("\n")
    assert lines[0] == f"# Agent run review: item {old_id}", lines[0]
    lines[0] = f"# Agent run review: item {new_id}"
    idx = [i for i, l in enumerate(lines) if re.fullmatch(r"Phase 1 = steps 1-\d+ \(the agent's initial investigation\)\.", l)]
    assert len(idx) == 1, (old_id, idx)
    i = idx[0]
    new = lines[:i + 1] + ["", PARA] + lines[i + 1:]
    return "\n".join(new)

rows = []
K1 = pd.read_parquet(f"{DATA_ROOT}/hindsight/key.parquet")
K1 = K1[(K1.cond.isin(["resolved", "not_resolved"])) & (~K1["asof"].astype(bool))]
assert len(K1) == 480
K6 = pd.read_parquet(f"{DATA_ROOT}/implicit/key.parquet"); K6 = K6[K6.ptype == "OPP"]
assert len(K6) == 700
for arm, K, src in [("DX", K1, f"{DATA_ROOT}/hindsight/items"), ("DN", K6, f"{DATA_ROOT}/implicit/items")]:
    for r in K.itertuples():
        old = r.item_id
        new = hashlib.sha1(f"exp8|{arm}|{old}".encode()).hexdigest()[:10]
        txt = open(f"{src}/{old}.md", newline="").read()
        out = transform(txt, old, new)
        # verify: removing the inserted paragraph and restoring the id gives back the source exactly
        back = out.replace("\n\n" + PARA, "", 1).replace(f"item {new}", f"item {old}", 1)
        assert back == txt, old
        open(f"{OUT}/items/{new}.md", "w", newline="").write(out)
        rows.append(dict(item_id=new, src_item=old, arm=arm, pair_id=("x" if arm == "DX" else "") + r.pair_id, twin=r.twin,
                         cond=getattr(r, "cond", "none"), k=r.k, n_steps=r.n_steps))
key = pd.DataFrame(rows)
rng = np.random.default_rng(20261218)
# batch: greedy, no two items of the same pair in a batch
order = rng.permutation(len(key)); items = key.iloc[order].reset_index(drop=True)
batches = []; pending = list(range(len(items)))
while pending:
    b, used, rest = [], set(), []
    for j in pending:
        p = items.loc[j, "pair_id"]
        if len(b) < 10 and p not in used: b.append(j); used.add(p)
        else: rest.append(j)
    batches.append(b); pending = rest
key["batch"] = None; key["pos"] = None
for bi, b in enumerate(batches):
    name = f"d{bi:03d}"
    ids = [items.loc[j, "item_id"] for j in b]
    open(f"{OUT}/lists/{name}.txt", "w").write("\n".join(f"{OUT}/items/{i}.md" for i in ids) + "\n")
    for pos, i in enumerate(ids):
        key.loc[key.item_id == i, ["batch", "pos"]] = [name, pos]
key.to_parquet(f"{OUT}/key.parquet")
# point the instructions at OUT, whether they name $JUDGEMENT_DATA or the original root (as the committed copy does)
ins = open(f"{DATA_ROOT}/implicit/JUDGE_INSTRUCTIONS.md").read()
ins = ins.replace(f"{DATA_ROOT}/implicit/", f"{OUT}/").replace("/home/user/data/implicit/", f"{OUT}/")
assert f"{DATA_ROOT}/implicit" not in ins and "/home/user/data/implicit" not in ins
open(f"{OUT}/JUDGE_INSTRUCTIONS.md", "w").write(ins)
print(len(key), "items;", len(batches), "batches; sizes", sorted(set(len(b) for b in batches)))
print(key.groupby(["arm", "cond"]).size())
