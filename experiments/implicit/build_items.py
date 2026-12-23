"""Exp 6 item builder (see PREREG.md): OPP twins (350) + SAME twins (100 S/S + 100 F/F), Exp 1 'none' rendering."""
import sys, os, json, hashlib, random
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hindsight"))
from load_rows import load_rows
from build_items import steps_of, get_issue, render_item

SEED = 20261213
OUT = f"{DATA_ROOT}/implicit"
BATCH = 10
rng = random.Random(SEED); np_rng = np.random.default_rng(SEED)
new_id = lambda: hashlib.sha1(str(rng.random()).encode()).hexdigest()[:10]

def one_per_task(Q):
    Q = Q.copy(); Q["r"] = np_rng.random(len(Q))
    return Q.sort_values(["instance_id", "k_shared", "r"], ascending=[True, False, True]).groupby("instance_id").head(1)

def main():
    for d in ("items", "lists", "out/haiku", "out/opus"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
    used = set(pd.read_parquet(f"{DATA_ROOT}/hindsight/key.parquet").instance_id)
    T = pd.read_parquet(f"{DATA_ROOT}/derived/twin_pairs.parquet")
    O = one_per_task(T[(T.k_shared >= 4) & (T.len_success <= 40) & (T.len_fail <= 40) & ~T.instance_id.isin(used)])
    O = O.sort_values("instance_id").reset_index(drop=True)
    P = pd.read_parquet(f"{DATA_ROOT}/derived/same_twins.parquet")
    P = P[(P.k_shared >= 4) & (P.len_a <= 40) & (P.len_b <= 40) & ~P.instance_id.isin(used | set(O.instance_id))]
    SS = one_per_task(P[P.y == 1]).sample(100, random_state=SEED)
    FF = one_per_task(P[P.y == 0])
    FF = FF[~FF.instance_id.isin(set(SS.instance_id))].sample(100, random_state=SEED)
    pairs = []
    for r in O.itertuples():
        pairs.append(dict(ptype="OPP", instance_id=r.instance_id, model=r.model, k=int(r.k_shared), rows={"S": r.row_success, "F": r.row_fail}))
    for tag, D in (("SAME_SS", SS), ("SAME_FF", FF)):
        for r in D.itertuples():
            a, b = (r.row_a, r.row_b) if rng.random() < 0.5 else (r.row_b, r.row_a)
            pairs.append(dict(ptype=tag, instance_id=r.instance_id, model=r.model, k=int(r.k_shared), rows={"A": a, "B": b}))
    raw = load_rows([row for p in pairs for row in p["rows"].values()])
    key = []
    for n, p in enumerate(pairs):
        pid = f"q{n:03d}"; k = p["k"]
        st = {t: steps_of(raw[row]["trajectory"]) for t, row in p["rows"].items()}
        tw = list(st)
        for j in range(k): assert st[tw[0]][j][1] == st[tw[1]][j][1], (pid, j)
        issue = get_issue(raw[p["rows"][tw[0]]]["trajectory"]); assert issue == get_issue(raw[p["rows"][tw[1]]]["trajectory"])
        if p["ptype"] == "OPP":
            assert raw[p["rows"]["S"]]["target"] and not raw[p["rows"]["F"]]["target"]
        else:
            assert bool(raw[p["rows"]["A"]]["target"]) == bool(raw[p["rows"]["B"]]["target"]) == (p["ptype"] == "SAME_SS")
        donor = rng.choice(tw); prefix = st[donor][:k]
        for t in tw:
            steps = prefix + st[t][k:]
            iid = new_id()
            open(f"{OUT}/items/{iid}.md", "w").write(render_item(iid, issue, steps, k, "none", False))
            key.append(dict(item_id=iid, pair_id=pid, ptype=p["ptype"], twin=t, k=k, n_steps=len(steps),
                            resolved=bool(raw[p["rows"][t]]["target"]), instance_id=p["instance_id"], agent_model=p["model"],
                            donor=donor))
    K = pd.DataFrame(key)
    items = K.sample(frac=1, random_state=SEED).reset_index(drop=True)
    nb = len(items) // BATCH
    for attempt in range(200):
        order = list(range(len(items))); rng.shuffle(order)
        batches = [[] for _ in range(nb)]; seen = [set() for _ in range(nb)]; ok = True
        for i in order:
            pid = items.pair_id[i]
            cand = [b for b in range(nb) if len(batches[b]) < BATCH and pid not in seen[b]]
            if not cand: ok = False; break
            b = rng.choice(cand); batches[b].append(i); seen[b].add(pid)
        if ok: break
    assert ok
    for b, idx in enumerate(batches):
        bid = f"i{b:03d}"
        for pos, i in enumerate(idx):
            items.loc[i, "batch"] = bid; items.loc[i, "pos"] = pos
        open(f"{OUT}/lists/{bid}.txt", "w").write("\n".join(f"{OUT}/items/{items.item_id[i]}.md" for i in idx) + "\n")
    items.to_parquet(f"{OUT}/key.parquet")
    # point the instructions at OUT, whether they name $JUDGEMENT_DATA or the original root (as the committed copy does)
    instr = open(f"{DATA_ROOT}/hindsight/JUDGE_INSTRUCTIONS.md").read()
    instr = instr.replace(f"{DATA_ROOT}/hindsight/", f"{OUT}/").replace("/home/user/data/hindsight/", f"{OUT}/")
    open(f"{OUT}/JUDGE_INSTRUCTIONS.md", "w").write(instr)
    print("pairs:", pd.Series([p["ptype"] for p in pairs]).value_counts().to_dict(), "items:", len(K), "batches:", nb)
    print("k:", K.groupby("pair_id").k.first().describe().round(1).to_dict())
    print("steps by arm/twin:", K.groupby(["ptype", "twin"]).n_steps.mean().round(1).to_dict())

if __name__ == "__main__":
    main()
