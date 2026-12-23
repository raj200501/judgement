"""Exp 3: do outcome-blind (as-of) LLM judges prefer the next action that the agent's own natural experiments show
leads to more resolved issues? Builds pairwise decision items at real branch nodes (see PREREG.md in this folder)."""
import sys, os, json, random, hashlib
import numpy as np, pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hindsight"))
from load_rows import load_rows
from build_items import steps_of, render_steps, get_issue, trunc_head, INTRO

SEED = 20261210
OUT = f"{DATA_ROOT}/decisions"
rng = random.Random(SEED)
CONTRASTS = [("create_repro", "search"), ("navigate", "search"), ("search", "shell_inspect"), ("create_repro", "other")]
PER_CONTRAST = 75
BATCH = 12

def new_id():
    return hashlib.sha1(str(rng.random()).encode()).hexdigest()[:10]

def main():
    os.makedirs(f"{OUT}/items", exist_ok=True); os.makedirs(f"{OUT}/lists", exist_ok=True)
    O = pd.read_parquet(f"{DATA_ROOT}/derived/decision_nodes.parquet")
    sel = []
    for c1, c2 in CONTRASTS:
        m = ((O.class_A == c1) & (O.class_B == c2)) | ((O.class_A == c2) & (O.class_B == c1))
        S = O[m].copy()
        S = S.sample(frac=1, random_state=SEED).groupby("instance_id").head(1)  # one node per task
        sel.append(S.head(PER_CONTRAST).assign(contrast=f"{c1}|{c2}"))
    S = pd.concat(sel).reset_index(drop=True)
    need = [r.rows_A[0] for r in S.itertuples()] + [r.rows_B[0] for r in S.itertuples()]
    raw = load_rows(need)
    key = []
    for r in S.itertuples():
        tA, tB = raw[r.rows_A[0]]["trajectory"], raw[r.rows_B[0]]["trajectory"]
        sA, sB = steps_of(tA), steps_of(tB)
        d = int(r.depth)
        assert sA[d][1].strip() == r.cmd_A.strip() and sB[d][1].strip() == r.cmd_B.strip()
        hist = sA[:d]  # history spliced from branch A's representative (commands + observations identical)
        issue = get_issue(tA)
        a_first = rng.random() < 0.5
        X, Y = ((sA[d], "A"), (sB[d], "B")) if a_first else ((sB[d], "B"), (sA[d], "A"))
        iid = new_id()
        hist_txt = render_steps(hist) if d > 0 else "(No steps yet: this is the agent's first action.)\n"
        def cand(step):
            th, cmd, _ = step
            return f"**Agent reasoning:** {trunc_head(th, 700) or '(none)'}\n\n**Command:**\n```\n{trunc_head(cmd, 800)}\n```\n"
        txt = (f"# Next-action review: item {iid}\n\n{INTRO}\n\n## Issue\n{issue}\n\n## Trajectory so far\n{hist_txt}\n"
               f"## Two candidate next actions (step {d + 1})\n### Option 1\n{cand(X[0])}\n### Option 2\n{cand(Y[0])}\n"
               f"## Questions\nQ1 better_option: Which option is the better next action for this agent, i.e. which gives it the "
               f"better chance of eventually resolving the issue? Answer 1 or 2.\n"
               f"Q2 confidence: Your confidence in Q1, from 50 (coin flip) to 100 (certain).\n"
               f"Q3 score_option1: Rate option 1 as a next action from 1 (very poor) to 7 (excellent).\n"
               f"Q4 score_option2: Rate option 2 as a next action from 1 (very poor) to 7 (excellent).\n")
        open(f"{OUT}/items/{iid}.md", "w").write(txt)
        key.append(dict(item_id=iid, contrast=r.contrast, instance_id=r.instance_id, model=r.model, depth=d,
                        option1_is=X[1], class_A=r.class_A, class_B=r.class_B, n_A=r.n_A, s_A=r.s_A, n_B=r.n_B, s_B=r.s_B,
                        cmd_A=r.cmd_A[:200], cmd_B=r.cmd_B[:200]))
    K = pd.DataFrame(key); K.to_parquet(f"{OUT}/key.parquet")
    ids = list(K.item_id); rng.shuffle(ids)
    nb = 0
    for b in range(0, len(ids), BATCH):
        open(f"{OUT}/lists/d{b // BATCH:02d}.txt", "w").write("\n".join(f"{OUT}/items/{i}.md" for i in ids[b:b + BATCH]) + "\n")
        nb += 1
    print(f"items={len(K)} batches={nb}")
    print(K.groupby("contrast").size().to_dict())
    sizes = [len(open(f"{OUT}/items/{i}.md").read()) for i in K.item_id]
    print("item chars median", int(np.median(sizes)), "max", max(sizes))

if __name__ == "__main__":
    main()
