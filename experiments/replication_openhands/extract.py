"""Exp 5 step extraction (see PREREG.md). Streams nebius/SWE-rebench-openhands-trajectories by row group and writes one
row per run: context key, outcome, exit status, per-step action classes (all steps) and, for the first MAXD steps,
two history keys per step:
  exact: sha1 of (assistant text, tool-call name + sorted-keys args, observation text)   -> primary node definition
  ao:    sha1 of (canonical action, observation text), where the `think` tool's argument is treated as thought text
         and ignored (its observation is a constant "Your thought has been logged.")          -> secondary definition
"""
import sys, os, re, json, hashlib
import numpy as np, pandas as pd, pyarrow.parquet as pq

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
SRC = f"{DATA_ROOT}/openhands/trajectories.parquet"
OUT = f"{DATA_ROOT}/openhands/steps.parquet"
MAXD = 15
h = lambda s: hashlib.sha1(s.encode("utf-8", "replace")).hexdigest()[:16]

def strip_cd(c):
    c = c.strip()
    while True:
        m = re.match(r"^cd\s+[^;&|]+?\s*(&&|;)\s*(.*)$", c, re.S)
        if not m: return c
        c = m.group(2).strip()

def classify(name, args, obs):
    if name == "str_replace_editor":
        cmd, path = args.get("command"), str(args.get("path", ""))
        if cmd == "create":
            return "create_repro" if re.search(r"repro|bug|issue|test", os.path.basename(path), re.I) else "create_other"
        if cmd == "view":
            return "navigate" if obs.lstrip().startswith("Here's the result of running `cat -n`") else "shell_inspect"
        if cmd in ("str_replace", "insert", "undo_edit"): return "edit"
        return "other"
    if name == "execute_bash":
        c = strip_cd(str(args.get("command", "")))
        tok = c.split()[0] if c.split() else ""
        if tok in ("grep", "find", "rg", "ag", "egrep", "fgrep") or c.startswith("git grep"): return "search"
        if re.search(r"\bpytest\b|\btox\b", c) or (tok in ("python", "python3") and "test" in c): return "run_tests"
        if tok in ("python", "python3"): return "run_python"
        if tok in ("ls", "cat", "head", "tail", "pwd", "tree", "wc", "cd"): return "shell_inspect"
        return "other"
    if name == "think": return "think"
    if name == "finish": return "submit"
    return "other"

def parse(traj):
    sys_c = next((m["content"] or "" for m in traj if m["role"] == "system"), "")
    first_user = next((i for i, m in enumerate(traj) if m["role"] == "user"), None)
    user_c = traj[first_user]["content"] or "" if first_user is not None else ""
    steps = []  # (thought, action_key, ao_action_key, cls, obs)
    i = (first_user + 1) if first_user is not None else 0
    n = len(traj)
    while i < n:
        m = traj[i]
        if m["role"] != "assistant":
            i += 1; continue
        thought = m["content"] or ""
        calls = m.get("tool_calls") or []
        keys, aokeys, cls = [], [], None
        j = i + 1; obs_parts = []
        while j < n and traj[j]["role"] != "assistant":
            obs_parts.append(traj[j]["content"] or ""); j += 1
        obs = "\n".join(obs_parts)
        for tc in calls:
            nm = tc["function"]["name"]; raw = tc["function"]["arguments"] or ""
            try: a = json.loads(raw)
            except Exception: a = {"_raw": raw}
            if not isinstance(a, dict): a = {"_raw": str(a)}
            keys.append(nm + json.dumps(a, sort_keys=True))
            aokeys.append("think" if nm == "think" else nm + json.dumps(a, sort_keys=True))
            if cls is None: cls = classify(nm, a, obs)
        if not calls:
            keys, aokeys, cls = ["<msg>"], ["<msg>"], "message"
        steps.append((thought, "|".join(keys), "|".join(aokeys), cls, obs))
        i = j
    return sys_c, user_c, steps

def main():
    f = pq.ParquetFile(SRC)
    rows = []
    for rg in range(f.num_row_groups):
        t = f.read_row_group(rg, columns=["trajectory_id", "instance_id", "resolved", "exit_status", "trajectory"])
        for s in range(0, t.num_rows, 256):
            for r in t.slice(s, 256).to_pylist():
                sys_c, user_c, steps = parse(r["trajectory"])
                ex = [h(th + "\x1f" + k + "\x1f" + ob) for th, k, _, _, ob in steps[:MAXD]]
                ao = [h(ak + "\x1f" + (ob if ak != "think" else "")) for _, _, ak, _, ob in steps[:MAXD]]
                rows.append(dict(trajectory_id=r["trajectory_id"], instance_id=r["instance_id"],
                                 ctx=r["instance_id"] + "|" + h(sys_c) + "|" + h(user_c),
                                 resolved=int(r["resolved"]), exit_status=str(r["exit_status"]), n_steps=len(steps),
                                 classes=[c for *_, c, _ in steps], exact=ex, ao=ao,
                                 first_cmds=[k[:200] for _, k, _, _, _ in steps[:MAXD]]))
        del t
        print(f"row group {rg + 1}/{f.num_row_groups}: {len(rows)} runs", flush=True)
    pd.DataFrame(rows).to_parquet(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    main()
