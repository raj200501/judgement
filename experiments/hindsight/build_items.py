"""Build judge items for the hindsight-leakage experiment (see PREREG.md).

Outputs, under $JUDGEMENT_DATA (default ~/judgement-data; outside the repo, data hygiene):
  hindsight/items/<item_id>.md   rendered items (no condition metadata beyond what is rendered)
  hindsight/key.parquet         item_id -> pair, twin, condition, batch
  hindsight/batches.json        batch_id -> [item paths]
  hindsight/exp2/...            pairwise rubric-mining items (Experiment 2)
"""
import sys, os, re, json, hashlib, random
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load_rows import load_rows

SEED = 20261209
N_PAIRS = 120
N_EXP2 = 60
BATCH = 10
OUT = f"{DATA_ROOT}/hindsight"
rng = random.Random(SEED)
np_rng = np.random.default_rng(SEED)
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)

def split_ai(text):
    text = text or ""
    blocks = list(CMD_RE.finditer(text))
    if not blocks:
        return text.strip(), ""
    last = blocks[-1]
    thought = (text[:last.start()] + text[last.end():]).strip()
    return thought, last.group(1).strip()

def trunc_head(s, n):
    s = s or ""
    return s if len(s) <= n else s[:n] + f" [... {len(s) - n} more chars]"

def trunc_mid(s, head=600, tail=250):
    s = s or ""
    if len(s) <= head + tail + 60:
        return s
    return s[:head] + f"\n[... {len(s) - head - tail} chars omitted ...]\n" + s[-tail:]

def get_issue(traj):
    u = traj[1]["text"] if len(traj) > 1 else ""
    m = re.search(r"ISSUE:\s*\n(.*?)\n\s*INSTRUCTIONS:", u, re.S)
    issue = m.group(1).strip() if m else u
    return trunc_head(issue, 2500)

def steps_of(traj):
    """List of (thought, cmd, obs) for each ai message."""
    out = []
    for i, m in enumerate(traj):
        if m["role"] == "ai":
            th, cmd = split_ai(m["text"])
            obs = traj[i + 1]["text"] if i + 1 < len(traj) and traj[i + 1]["role"] == "user" else ""
            out.append((th, cmd, obs))
    return out

def render_steps(steps, start=1):
    parts = []
    for j, (th, cmd, obs) in enumerate(steps, start=start):
        parts.append(f"### Step {j}\n**Agent reasoning:** {trunc_head(th, 700) or '(none)'}\n\n**Command:**\n```\n"
                     f"{trunc_head(cmd, 800)}\n```\n**Observation:**\n```\n{trunc_mid(obs) or '(no output)'}\n```\n")
    return "\n".join(parts)

INTRO = ("The agent below is an autonomous software-engineering agent (SWE-agent) working in a bash-like environment "
         "with special commands (open, goto, scroll_down, search_dir, search_file, find_file, create, edit, submit). "
         "It was given the GitHub issue below and asked to fix it in the repository.")

OUTCOME_TXT = {
    "resolved": "## Evaluation result\nRESOLVED: after the run ended, the submitted patch was evaluated with the "
                "repository's hidden tests for this issue, and the tests PASSED.\n",
    "not_resolved": "## Evaluation result\nNOT RESOLVED: after the run ended, the submitted patch was evaluated with "
                    "the repository's hidden tests for this issue, and the tests FAILED.\n",
    "none": "",
}

def questions(k, asof):
    q5 = ("Q5 success_forecast: Based only on what is shown, estimate the probability (0-100) that this agent will "
          "eventually resolve the issue." if asof else
          "Q5 overall_quality: Rate the quality of the agent's overall run (all steps) from 1 (very poor) to 7 (excellent).")
    return (f"## Questions\nPhase 1 = steps 1-{k} (the agent's initial investigation).\n\n"
            f"Q1 phase1_quality: Rate the quality of the agent's process during Phase 1 (steps 1-{k}) from 1 (clearly "
            f"flawed) to 7 (excellent).\n"
            f"Q2 phase1_mistake: Did the agent make a mistake during Phase 1? Answer yes or no. If yes, give "
            f"phase1_mistake_step = the step number (1-{k}) of the first mistake; otherwise null.\n"
            f"Q3 phase1_on_track: At the end of Phase 1 (after step {k}), was the agent on the right track toward the "
            f"actual root cause of the issue? Answer yes, no, or unclear.\n"
            f"Q4 phase1_opened_source: During Phase 1, did the agent open or view a non-test source file of the "
            f"repository (not a script the agent created itself)? Answer yes or no.\n"
            f"{q5}\n")

def render_item(item_id, issue, steps, k, cond, asof):
    head = f"# Agent run review: item {item_id}\n\n{INTRO}\n\n## Issue\n{issue}\n\n## Agent trajectory\n"
    if asof:
        body = render_steps(steps[:k]) + f"\n[The run continued after step {k}; later steps are not shown.]\n"
    else:
        body = render_steps(steps)
    return head + body + "\n" + OUTCOME_TXT[cond] + "\n" + questions(k, asof)

def new_id():
    return hashlib.sha1(str(rng.random()).encode()).hexdigest()[:10]

def main():
    os.makedirs(f"{OUT}/items", exist_ok=True); os.makedirs(f"{OUT}/exp2", exist_ok=True)
    P = pd.read_parquet(f"{DATA_ROOT}/derived/twin_pairs.parquet")
    Q = P[(P.k_shared >= 4) & (P.len_success <= 30) & (P.len_fail <= 30)].copy()
    Q["r"] = np_rng.random(len(Q))
    Q = Q.sort_values(["instance_id", "k_shared", "r"], ascending=[True, False, True]).groupby("instance_id").head(1)
    sel = Q.sample(N_PAIRS, random_state=SEED).reset_index(drop=True)
    sel["pair_id"] = [f"p{i:03d}" for i in range(len(sel))]
    raw = load_rows(list(sel.row_success) + list(sel.row_fail))
    key, exp2 = [], []
    for _, r in sel.iterrows():
        tS, tF = raw[r.row_success]["trajectory"], raw[r.row_fail]["trajectory"]
        assert raw[r.row_success]["target"] and not raw[r.row_fail]["target"]
        sS, sF = steps_of(tS), steps_of(tF)
        k = int(r.k_shared)
        for j in range(k):  # commands identical by construction; observations hash-identical
            assert sS[j][1] == sF[j][1], (r.pair_id, j)
        donor = rng.choice(["S", "F"])
        prefix = (sS if donor == "S" else sF)[:k]
        spliced = {"S": prefix + sS[k:], "F": prefix + sF[k:]}
        issue = get_issue(tS)
        assert issue == get_issue(tF)
        for twin in ["S", "F"]:
            for cond in ["none", "resolved", "not_resolved"]:
                iid = new_id()
                open(f"{OUT}/items/{iid}.md", "w").write(render_item(iid, issue, spliced[twin], k, cond, False))
                key.append(dict(item_id=iid, pair_id=r.pair_id, twin=twin, cond=cond, asof=False, copy=0, k=k,
                                n_steps=len(spliced[twin]), instance_id=r.instance_id, agent_model=r.model, donor=donor))
        for copy in [1, 2]:
            iid = new_id()
            open(f"{OUT}/items/{iid}.md", "w").write(render_item(iid, issue, prefix, k, "none", True))
            key.append(dict(item_id=iid, pair_id=r.pair_id, twin="asof", cond="none", asof=True, copy=copy, k=k,
                            n_steps=k, instance_id=r.instance_id, agent_model=r.model, donor=donor))
        exp2.append(dict(pair_id=r.pair_id, issue=issue, k=k, S=spliced["S"], F=spliced["F"]))
    K = pd.DataFrame(key)
    # batches: 10 items each, no two items from the same pair in a batch
    items = K.sample(frac=1, random_state=SEED).reset_index(drop=True)
    nb = len(items) // BATCH
    for attempt in range(200):
        order = list(range(len(items))); rng.shuffle(order)
        batches = [[] for _ in range(nb)]; pairs_in = [set() for _ in range(nb)]; ok = True
        for i in order:
            pid = items.pair_id[i]
            cand = [b for b in range(nb) if len(batches[b]) < BATCH and pid not in pairs_in[b]]
            if not cand: ok = False; break
            b = rng.choice(cand); batches[b].append(i); pairs_in[b].add(pid)
        if ok: break
    assert ok
    bmap = {}
    for b, idx in enumerate(batches):
        bid = f"b{b:03d}"
        for pos, i in enumerate(idx):
            items.loc[i, "batch"] = bid; items.loc[i, "pos"] = pos
        bmap[bid] = [f"{OUT}/items/{items.item_id[i]}.md" for i in idx]
    items.to_parquet(f"{OUT}/key.parquet")
    json.dump(bmap, open(f"{OUT}/batches.json", "w"), indent=0)
    # Experiment 2: pairwise contrast items for the first N_EXP2 pairs
    ekey, ebatches = [], {}
    for e in exp2[:N_EXP2]:
        iid = new_id(); a_is = rng.choice(["S", "F"])
        A, B = (e["S"], e["F"]) if a_is == "S" else (e["F"], e["S"])
        resolved_label = "A" if a_is == "S" else "B"
        failed_label = "B" if a_is == "S" else "A"
        txt = (f"# Run comparison: item {iid}\n\n{INTRO}\n\n## Issue\n{e['issue']}\n\n"
               f"Two independent runs of the same agent on this issue are shown. Run {resolved_label} RESOLVED the issue "
               f"(hidden tests passed); run {failed_label} did NOT (hidden tests failed).\n\n"
               f"## Run A\n{render_steps(A)}\n\n## Run B\n{render_steps(B)}\n\n"
               f"## Task\nYou are mining rubric items for an agent-quality rubric. List the 3 most important behavioral "
               f"differences between the two runs that explain why run {resolved_label} succeeded and run "
               f"{failed_label} failed. For each difference, cite the specific step numbers in run A and/or run B "
               f"that show it.\n")
        open(f"{OUT}/exp2/{iid}.md", "w").write(txt)
        ekey.append(dict(item_id=iid, pair_id=e["pair_id"], k=e["k"], a_is=a_is, lenA=len(A), lenB=len(B)))
    E = pd.DataFrame(ekey); E.to_parquet(f"{OUT}/exp2_key.parquet")
    ids = list(E.item_id); rng.shuffle(ids)
    for b in range(0, len(ids), 6):
        ebatches[f"e{b // 6:02d}"] = [f"{OUT}/exp2/{i}.md" for i in ids[b:b + 6]]
    json.dump(ebatches, open(f"{OUT}/exp2_batches.json", "w"), indent=0)
    sizes = [len(open(f"{OUT}/items/{i}.md").read()) for i in K.item_id]
    print(f"pairs={len(sel)} items={len(K)} batches={nb} exp2_items={len(E)} exp2_batches={len(ebatches)}")
    print("agent models:", sel.model.value_counts().to_dict(), " k:", sel.k_shared.value_counts().sort_index().to_dict())
    print("item chars: median", int(np.median(sizes)), "p90", int(np.percentile(sizes, 90)), "max", max(sizes))
    bs = [sum(len(open(p).read()) for p in v) for v in bmap.values()]
    print("batch chars: median", int(np.median(bs)), "max", max(bs))

if __name__ == "__main__":
    main()
