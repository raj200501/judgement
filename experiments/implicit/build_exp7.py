"""Exp 7 items (PREREG_exp7.md): the Exp 6 OPP pairs re-rendered with agent reasoning hidden after the shared prefix."""
import sys, os, re, json, hashlib, random
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hindsight"))
from load_rows import load_rows
from build_items import steps_of, get_issue, render_item, render_steps, INTRO, OUTCOME_TXT, questions, trunc_head, trunc_mid

SEED6 = 20261213; SEED = 20261214
OUT6 = f"{DATA_ROOT}/implicit"; OUT = f"{DATA_ROOT}/implicit7"; BATCH = 10
rng = random.Random(SEED)
new_id = lambda: hashlib.sha1(str(rng.random()).encode()).hexdigest()[:10]

def render_suffix_noreason(steps, start):
    parts = []
    for j, (th, cmd, obs) in enumerate(steps, start=start):
        parts.append(f"### Step {j}\n**Command:**\n```\n{trunc_head(cmd, 800)}\n```\n**Observation:**\n```\n"
                     f"{trunc_mid(obs) or '(no output)'}\n```\n")
    return "\n".join(parts)

def render_redact(item_id, issue, steps, k):
    head = f"# Agent run review: item {item_id}\n\n{INTRO}\n\n## Issue\n{issue}\n\n## Agent trajectory\n"
    body = render_steps(steps[:k]) + "\n" + render_suffix_noreason(steps[k:], k + 1)
    return head + body + "\n" + OUTCOME_TXT["none"] + "\n" + questions(k, False)

def main():
    for d in ("items", "lists", "out/haiku"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
    # replay Exp 6 OPP selection exactly (first use of the numpy RNG in build_items.py)
    np_rng = np.random.default_rng(SEED6)
    used = set(pd.read_parquet(f"{DATA_ROOT}/hindsight/key.parquet").instance_id)
    T = pd.read_parquet(f"{DATA_ROOT}/derived/twin_pairs.parquet")
    Q = T[(T.k_shared >= 4) & (T.len_success <= 40) & (T.len_fail <= 40) & ~T.instance_id.isin(used)].copy()
    Q["r"] = np_rng.random(len(Q))
    O = Q.sort_values(["instance_id", "k_shared", "r"], ascending=[True, False, True]).groupby("instance_id").head(1)
    O = O.sort_values("instance_id").reset_index(drop=True)
    K6 = pd.read_parquet(f"{OUT6}/key.parquet"); K6 = K6[K6.ptype == "OPP"]
    raw = load_rows(list(O.row_success) + list(O.row_fail))
    key, checked = [], 0
    for n, r in enumerate(O.itertuples()):
        pid = f"q{n:03d}"
        kk = K6[K6.pair_id == pid]
        assert len(kk) == 2 and kk.instance_id.iloc[0] == r.instance_id, (pid, r.instance_id)
        k = int(r.k_shared); donor = kk.donor.iloc[0]
        st = {"S": steps_of(raw[r.row_success]["trajectory"]), "F": steps_of(raw[r.row_fail]["trajectory"])}
        prefix = st[donor][:k]; issue = get_issue(raw[r.row_success]["trajectory"])
        for t in ("S", "F"):
            steps = prefix + st[t][k:]
            # verify: re-rendering the Exp 6 FULL item reproduces the stored file exactly
            old = kk[kk.twin == t].iloc[0]
            assert render_item(old.item_id, issue, steps, k, "none", False) == open(f"{OUT6}/items/{old.item_id}.md", newline="").read(), (pid, t)
            checked += 1
            iid = new_id()
            open(f"{OUT}/items/{iid}.md", "w").write(render_redact(iid, issue, steps, k))
            key.append(dict(item_id=iid, pair_id=pid, twin=t, k=k, n_steps=len(steps), instance_id=r.instance_id,
                            donor=donor, exp6_item=old.item_id))
    K = pd.DataFrame(key)
    items = K.sample(frac=1, random_state=SEED).reset_index(drop=True); nb = len(items) // BATCH
    for attempt in range(200):
        order = list(range(len(items))); rng.shuffle(order)
        batches = [[] for _ in range(nb)]; seen = [set() for _ in range(nb)]; ok = True
        for i in order:
            pid = items.pair_id[i]; cand = [b for b in range(nb) if len(batches[b]) < BATCH and pid not in seen[b]]
            if not cand: ok = False; break
            b = rng.choice(cand); batches[b].append(i); seen[b].add(pid)
        if ok: break
    assert ok
    for b, idx in enumerate(batches):
        bid = f"r{b:03d}"
        for pos, i in enumerate(idx): items.loc[i, "batch"] = bid; items.loc[i, "pos"] = pos
        open(f"{OUT}/lists/{bid}.txt", "w").write("\n".join(f"{OUT}/items/{items.item_id[i]}.md" for i in idx) + "\n")
    items.to_parquet(f"{OUT}/key.parquet")
    # point the instructions at OUT, whether they name $JUDGEMENT_DATA or the original root (as the committed copy does)
    instr = open(f"{DATA_ROOT}/hindsight/JUDGE_INSTRUCTIONS.md").read()
    instr = instr.replace(f"{DATA_ROOT}/hindsight/", f"{OUT}/").replace("/home/user/data/hindsight/", f"{OUT}/")
    open(f"{OUT}/JUDGE_INSTRUCTIONS.md", "w").write(instr)
    print(f"pairs {K.pair_id.nunique()} items {len(K)} batches {nb}; exp6 items re-rendered byte-identically: {checked}")

if __name__ == "__main__":
    main()
