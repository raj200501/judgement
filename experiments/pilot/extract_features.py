"""Pilot: extract code-detectable behavior features from nebius/SWE-agent-trajectories.
Each trajectory -> one row of metadata + binary/count behavior features.
"""
import pyarrow.parquet as pq, pyarrow as pa, re, sys, os, glob, json
from multiprocessing import Pool

CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
TEST_RE = re.compile(r"(^|\s|;|&&)(pytest|py\.test|tox|nosetests|python\s+-m\s+(pytest|unittest|nose)|python\s+\S*test\S*\.py|\./runtests|python\s+runtests|python\s+manage\.py\s+test|make\s+test)", re.I)
REPRO_CREATE_RE = re.compile(r"^create\s+\S*(reproduce|repro|bug|test_issue|issue)\S*", re.I)
RUN_PY_RE = re.compile(r"^python3?\s+(\S+\.py)")

def get_cmd(text):
    if not text: return None
    blocks = CMD_RE.findall(text)
    if not blocks: return None
    return blocks[-1].strip()

def is_test_path(p):
    p = p.lower()
    return ("/tests/" in p or p.startswith("tests/") or "/test/" in p or re.search(r"(^|/)test_[^/]*\.py$", p) is not None or p.endswith("_test.py") or "conftest" in p)

def features(row):
    traj = row["trajectory"] or []
    ai_idx = [i for i,m in enumerate(traj) if m["role"] == "ai"]
    cmds = []
    for i in ai_idx:
        c = get_cmd(traj[i]["text"])
        obs = traj[i+1]["text"] if i+1 < len(traj) and traj[i+1]["role"] == "user" else ""
        cmds.append((c or "", obs or "", traj[i]["text"] or ""))
    n = len(cmds)
    names = [ (c.split()[0] if c.split() else "") for c,_,_ in cmds ]
    f = {}
    f["n_steps"] = n
    f["total_chars"] = sum(len(m["text"] or "") for m in traj)
    f["issue_chars"] = len(traj[1]["text"]) if len(traj) > 1 and traj[1]["text"] else 0
    open_file = None
    edits = [k for k,nm in enumerate(names) if nm == "edit"]
    f["n_edits"] = len(edits)
    f["n_search"] = sum(nm in ("search_dir","search_file","find_file","grep","find") for nm in names)
    f["n_scroll"] = sum(nm in ("scroll_down","scroll_up","goto") for nm in names)
    f["n_open"] = sum(nm == "open" for nm in names)
    f["n_create"] = sum(nm == "create" for nm in names)
    f["created_repro"] = any(REPRO_CREATE_RE.search(c) for c,_,_ in cmds)
    py_runs = [k for k,(c,_,_) in enumerate(cmds) if RUN_PY_RE.search(c)]
    f["n_python_runs"] = len(py_runs)
    test_runs = [k for k,(c,_,_) in enumerate(cmds) if TEST_RE.search(c)]
    f["ran_tests"] = len(test_runs) > 0
    f["n_test_runs"] = len(test_runs)
    f["n_syntax_err_edits"] = sum("introduced new syntax error" in o for _,o,_ in cmds)
    f["n_traceback_obs"] = sum("Traceback (most recent call last)" in o for _,o,_ in cmds)
    f["n_cmd_not_found"] = sum("command not found" in o for _,o,_ in cmds)
    f["n_no_matches"] = sum(("No matches found" in o) or ("not found" in o.lower()[:200]) for _,o,_ in cmds)
    f["n_pip_install"] = sum(bool(re.search(r"pip3?\s+install", c)) for c,_,_ in cmds)
    f["n_python_c"] = sum(bool(re.search(r"python3?\s+-c", c)) for c,_,_ in cmds)
    f["n_git"] = sum(c.startswith("git ") for c,_,_ in cmds)
    f["n_rm"] = sum(c.startswith("rm ") for c,_,_ in cmds)
    # consecutive identical command repeats (looping)
    max_rep, cur = 1 if n else 0, 1
    for k in range(1, n):
        if cmds[k][0] and cmds[k][0] == cmds[k-1][0]:
            cur += 1; max_rep = max(max_rep, cur)
        else:
            cur = 1
    f["max_consecutive_repeat"] = max_rep
    # identical command issued >=3 times overall (non-scroll)
    from collections import Counter
    cc = Counter(c for c,_,_ in cmds if c and not c.startswith(("scroll_","goto","open")))
    f["max_same_cmd_total"] = max(cc.values()) if cc else 0
    # edits to test files: track current open file
    edited_test = False; edited_files = set(); cur_file = None
    for c,o,_ in cmds:
        m = re.match(r"^(open|create)\s+\"?([^\s\"]+)", c)
        if m: cur_file = m.group(2)
        m2 = re.search(r"\[File:\s*([^\s\]]+)", o)
        if m2: cur_file = m2.group(1)
        if c.startswith("edit") and cur_file:
            edited_files.add(cur_file)
            if is_test_path(cur_file): edited_test = True
    f["edited_test_file"] = edited_test
    f["n_files_edited"] = len(edited_files)
    # behavior after last edit
    last_edit = edits[-1] if edits else -1
    after = cmds[last_edit+1:] if last_edit >= 0 else []
    f["verified_after_last_edit"] = any(RUN_PY_RE.search(c) or TEST_RE.search(c) for c,_,_ in after)
    f["submitted"] = any(nm == "submit" for nm in names)
    # submitted right after an error observation (traceback) without further edits
    sub_after_err = False
    for k,(c,o,_) in enumerate(cmds):
        if c.startswith("submit") and k > 0 and "Traceback (most recent call last)" in cmds[k-1][1]:
            sub_after_err = True
    f["submit_after_traceback"] = sub_after_err
    # claims of success in AI text
    claims = [k for k,(_,_,t) in enumerate(cmds) if re.search(r"\b(issue|bug|problem)\s+(has been|is now|seems to be|appears to be)\s+(fixed|resolved)|successfully (fixed|resolved)", t, re.I)]
    f["claimed_fixed"] = len(claims) > 0
    f["claimed_fixed_unverified"] = any(not any(RUN_PY_RE.search(c) or TEST_RE.search(c) for c,_,_ in cmds[max(0,k-3):k+1]) for k in claims)
    # first edit position (fraction of trajectory before first edit = exploration)
    f["frac_before_first_edit"] = (edits[0] / n) if (edits and n) else 1.0
    f["reproduced_before_edit"] = any((RUN_PY_RE.search(cmds[k][0]) is not None) for k in range(0, edits[0])) if edits else False
    f["patch_chars"] = len(row.get("generated_patch") or "")
    f["patch_touches_tests"] = bool(re.search(r"^diff --git a/\S*test", row.get("generated_patch") or "", re.M))
    f["patch_n_files"] = len(re.findall(r"^diff --git", row.get("generated_patch") or "", re.M))
    return f

def process(path):
    pf = pq.ParquetFile(path)
    out = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["instance_id","model_name","target","exit_status","trajectory","generated_patch"])
        for row in t.to_pylist():
            f = features(row)
            f.update(instance_id=row["instance_id"], model_name=row["model_name"], target=bool(row["target"]), exit_status=row["exit_status"] or "",
                     issue_text=(row["trajectory"][1]["text"][:4000] if len(row["trajectory"])>1 and row["trajectory"][1]["text"] else ""))
            out.append(f)
    return out

if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.parquet")))
    with Pool(4) as p:
        res = p.map(process, files)
    rows = [r for rr in res for r in rr]
    import pandas as pd
    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True)
    df.to_parquet(sys.argv[2])
    print(df.shape)
    print(df.describe(include="all").T.head(60).to_string())
