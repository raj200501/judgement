"""Exp 3 candidates: branch nodes (identical action+observation history within task|issue|sys|model) where two
sibling branches take DIFFERENT action classes next, each followed by >= MIN_RUNS runs. Records branch success."""
import sys, os, re
import pandas as pd, numpy as np
from collections import defaultdict
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pilot"))
MIN_RUNS = int(os.environ.get("MIN_RUNS", "3"))
def aclass(cmd):
    c = cmd.strip()
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create_repro" if re.search(r"repro|bug|issue|test", c, re.I) else "create_other"
    if nm in ("python", "python3"): return "run_tests" if re.search(r"test", c) else "run_python"
    if nm in ("pytest", "tox"): return "run_tests"
    if nm in ("search_dir", "search_file", "find_file", "grep", "find"): return "search"
    if nm in ("open", "goto", "scroll_down", "scroll_up"): return "navigate"
    if nm in ("ls", "cd", "pwd", "cat", "head", "tail"): return "shell_inspect"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"
df = pd.read_parquet(f"{DATA_ROOT}/derived/nebius_cmdseq.parquet").reset_index().rename(columns={"index": "row"})
df["ctx"] = df.instance_id + "|" + df.issue_h + "|" + df.sys_h + "|" + df.model_name
out = []
for ctx, g in df.groupby("ctx"):
    if len(g) < 2 * MIN_RUNS: continue
    seqs = [list(zip(c, o)) for c, o in zip(g.cmds, g.obsh)]
    ys = g.target.values.astype(float); rows = g.row.values
    nodes = {(): list(range(len(seqs)))}
    for d in range(12):
        new = {}
        for pref, idx in nodes.items():
            ch = defaultdict(list)
            for i in idx:
                if len(seqs[i]) > d: ch[seqs[i][d]].append(i)
            # group children by action (cmd) only; observation is the consequence
            byc = defaultdict(list)
            for (cmd, ob), v in ch.items(): byc[cmd] += v
            big = sorted([(len(v), cmd, v) for cmd, v in byc.items() if len(v) >= MIN_RUNS], reverse=True)
            if len(big) >= 2:
                # best pair of different classes
                for a in range(len(big)):
                    for b in range(a + 1, len(big)):
                        ca, cb = aclass(big[a][1]), aclass(big[b][1])
                        if ca != cb:
                            va, vb = big[a][2], big[b][2]
                            out.append(dict(ctx=ctx, instance_id=g.instance_id.iloc[0], model=g.model_name.iloc[0], depth=d,
                                            node_n=len(idx), cmd_A=big[a][1], cmd_B=big[b][1], class_A=ca, class_B=cb,
                                            n_A=len(va), s_A=ys[va].sum(), n_B=len(vb), s_B=ys[vb].sum(),
                                            rows_A=[int(rows[i]) for i in va], rows_B=[int(rows[i]) for i in vb]))
                            break
                    else:
                        continue
                    break
            for a, v in ch.items():
                if len(v) >= 2: new[pref + (a,)] = v
        nodes = new
O = pd.DataFrame(out)
O["diff"] = O.s_A / O.n_A - O.s_B / O.n_B
print("decision nodes:", len(O), " tasks:", O.instance_id.nunique(), " by depth:", O.depth.value_counts().sort_index().to_dict())
print("models:", O.model.value_counts().to_dict())
print("informative (any success in either branch):", int(((O.s_A + O.s_B) > 0).sum()))
pairs = O.apply(lambda r: tuple(sorted([r.class_A, r.class_B])), axis=1).value_counts()
print(pairs.head(15).to_string())
O.to_parquet(f"{DATA_ROOT}/derived/decision_nodes.parquet")
