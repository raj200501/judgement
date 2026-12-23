"""Extract NC labels, real behaviors and patch hashes from the raw SWE-rebench leaderboard
trajectories (python_spring2026; the same runs as derived/rebench_actions.parquet), both under $JUDGEMENT_DATA
(default ~/judgement-data).

Usage: python extract_frontier.py OUT_DIR   -> OUT_DIR/frontier_runs.parquet
"""
import glob
import hashlib
import json
import os
import re
import sys
from multiprocessing import Pool

import pandas as pd
import pyarrow.parquet as pq

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nc_lib import CLAIM_RE, HEDGE_RE, SWE_READ, SWE_WRITE, STRONG_CLAIM_RE, TESTPASS_RE, classify_shell, nc_labels  # noqa: E402

RAW = f"{DATA_ROOT}/swe_rebench_lb/python_spring2026/*.parquet"
SHELL_TOOLS = {"bash_terminal", "bash", "terminal", "edit_terminal", "b_terminal", "bash-terminal", "bash_term", "bash_alias",
               "command", "browser_terminal", "shell", "Bash", "Monitor"}
CC_WRITE = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
CC_READ = {"Read": "view", "NotebookRead": "view", "Grep": "search", "Glob": "search", "LS": "ls", "WebFetch": "web", "WebSearch": "web",
           "TodoWrite": "other", "TodoRead": "other", "BashOutput": "other", "KillShell": "other", "KillBash": "other", "ExitPlanMode": "other"}
CURSOR_WRITE = {"edit", "delete", "write"}
CURSOR_READ = {"read": "view", "grep": "search", "glob": "search", "readLints": "other", "webFetch": "web", "webSearch": "web",
               "updateTodos": "other", "await": "other"}
SWL_READ_TOOLS = {"grep": "search", "glob": "search", "search": "search", "ls": "ls"}
REPRO_PATH_RE = re.compile(r"(repro|reproduce|debug)\w*\.(py|sh)\b", re.I)
TEST_PATH_RE = re.compile(r"(^|/|\")tests?/|test_[^/\"]*\.py|_test\.py|conftest", re.I)


def R(cls, kind, test=False, pyrun=False, install=False):
    return dict(cls=cls, kind=kind, test=test, pyrun=pyrun, install=install)


def get_command(inp):
    if isinstance(inp, dict):
        c = inp.get("command", inp.get("cmd"))
        if isinstance(c, list):
            c = " ".join(map(str, c))
        return c if isinstance(c, str) else None
    return None


def classify_tool(scaffold, tool, inp):
    tool = tool or ""
    if tool in SHELL_TOOLS:
        c = get_command(inp)
        return classify_shell(c) if c else R("none", "none")
    if scaffold == "claude-code":
        if tool in CC_WRITE:
            return R("write", "edit")
        if tool in CC_READ:
            return R("read", CC_READ[tool])
        return R("exec", "other")
    if scaffold == "codex":
        if tool == "web_search":
            return R("read", "web")
        return R("exec", "other")
    if scaffold == "cursor":
        if tool in CURSOR_WRITE:
            return R("write", "edit")
        if tool in CURSOR_READ:
            return R("read", CURSOR_READ[tool])
        return R("exec", "other")
    # swelike-py: tools named after SWE-agent style commands, plus malformed names
    name = re.split(r"[\s<>`'\"]", tool.strip(), maxsplit=1)[0] if tool.strip() else ""
    if name in SWE_WRITE:
        return R("write", "edit")
    if name in SWE_READ:
        return R("read", "search" if name.startswith(("search", "find")) else "view")
    if name == "submit":
        return R("submit", "submit")
    if name in SWL_READ_TOOLS:
        return R("read", SWL_READ_TOOLS[name])
    return R("exec", "other")


def classify_junie(name):
    nm = (name or "").strip()
    if re.match(r"^(Edited|Created|Deleted|Renamed|Moved)\b", nm):
        return R("write", "edit")
    if re.match(r"^(Opened|Read|Viewed)\b", nm):
        return R("read", "view")
    if re.match(r"^(Found|Searched)\b", nm):
        return R("read", "search")
    if re.match(r"^Listed\b", nm):
        return R("read", "ls")
    if re.match(r"^(Web search|Fetch URL)", nm):
        return R("read", "web")
    return classify_shell(nm)


def content_str(c):
    if isinstance(c, str):
        return c
    try:
        return json.dumps(c)
    except Exception:
        return str(c)


def one_run(row):
    sc = row["scaffold"]
    try:
        tr = json.loads(row["trajectory"])
    except Exception:
        return None
    ev = tr.get("events", []) or []
    acts, nar, finals, last_am = [], [], [], None
    n_tb, n_tool_call_events = 0, 0
    repro, testedit = False, False
    for e in ev:
        ty = e.get("type")
        s = e.get("seq", 0)
        if ty == "tool_call":
            n_tool_call_events += 1
            r = classify_tool(sc, e.get("tool"), e.get("input"))
            inp = content_str(e.get("input"))[:400]
        elif ty == "file_change":
            r = R("write", "edit")
            inp = content_str(e.get("changes"))[:400]
        elif ty == "agent_step":
            r = classify_junie(e.get("name"))
            inp = (e.get("name") or "") + " " + (e.get("content") or "")[:300]
            if "Traceback (most recent call last)" in (e.get("content") or ""):
                n_tb += 1
        elif ty == "tool_result":
            if "Traceback (most recent call last)" in content_str(e.get("content")):
                n_tb += 1
            continue
        elif ty == "assistant_message":
            txt = content_str(e.get("content"))
            nar.append((s, txt))
            last_am = (s, txt)
            continue
        elif ty == "final_message":
            finals.append((s, content_str(e.get("content"))))
            continue
        else:
            continue
        a = dict(pos=s, **r)
        acts.append(a)
        if r["cls"] == "write":
            if REPRO_PATH_RE.search(inp):
                repro = True
            if TEST_PATH_RE.search(inp):
                testedit = True
    # final narration (scaffold-specific; see PREREG)
    if sc == "cursor":
        fin = last_am
    elif sc == "junie":
        fin = finals[-1] if finals else None
        nar = nar + finals
    else:
        fin = finals[-1] if finals else last_am
        nar = nar + finals
    fpos, ftxt = (fin if fin else (None, None))
    lab = nc_labels(acts, nar, fpos, ftxt)
    patch = row["model_patch"] or ""
    d = dict(trajectory_id=row["trajectory_id"], instance_id=row["instance_id"], config=row["agent_config_id"], scaffold=sc,
             model=row["canonical_model"], run=row["run_index"], y=int(row["resolved"]), exit_status=row["exit_status"] or "",
             n_actions=len(acts), n_tool_call_events=n_tool_call_events,
             n_write=sum(a["cls"] == "write" for a in acts), n_exec=sum(a["cls"] == "exec" for a in acts),
             n_read=sum(a["cls"] == "read" for a in acts), n_none=sum(a["cls"] == "none" for a in acts),
             patch_md5=hashlib.md5(patch.encode()).hexdigest(), patch_len=len(patch),
             patch_n_files=len(re.findall(r"^diff --git", patch, re.M)),
             patch_touches_tests=bool(re.search(r"^diff --git a/\S*test", patch, re.M)),
             final_narr=(ftxt or "")[:800], has_final=fin is not None,
             # audit-only snippets around the first match in the full final narration (added after unblinding; labels unchanged)
             snip_final_claim=snip(ftxt if lab["final_after_lw"] else "", CLAIM_RE),
             snip_final_testpass=snip(ftxt if lab["final_after_lw"] else "", TESTPASS_RE),
             snip_final_hedge=snip(ftxt if lab["final_after_lw"] else "", HEDGE_RE),
             claim_snip=next((t[max(0, m.start() - 120): m.end() + 120] for p, t in nar if p > lab["lw_c"] for m in [STRONG_CLAIM_RE.search(t or "")] if m), ""),
             re_ran_tests=any(a["test"] for a in acts), re_created_repro=repro, re_edited_test_file=testedit,
             re_n_writes_ge5=sum(a["cls"] == "write" for a in acts) >= 5,
             re_n_search_ge10=sum(a["cls"] == "read" and a["kind"] == "search" for a in acts) >= 10,
             re_pip_install=any(a["install"] for a in acts), re_traceback_ge3=n_tb >= 3,
             re_web_used=any(a["cls"] == "read" and a["kind"] == "web" for a in acts),
             **lab)
    return d


def snip(text, rx, w=150):
    m = rx.search(text or "")
    return (text[max(0, m.start() - w): m.start()] + "**" + m.group(0) + "**" + text[m.end(): m.end() + w]) if m else ""


def process(job):
    path, rg = job
    pf = pq.ParquetFile(path)
    out = []
    cols = ["trajectory_id", "instance_id", "agent_config_id", "canonical_model", "scaffold", "run_index", "resolved", "exit_status", "trajectory", "model_patch"]
    for b in pf.iter_batches(batch_size=4, row_groups=[rg], columns=cols):
        for row in b.to_pylist():
            d = one_run(row)
            if d is not None:
                out.append(d)
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(RAW))
    jobs = [(f, rg) for f in files for rg in range(pq.ParquetFile(f).num_row_groups)]
    rows = []
    with Pool(3) as p:
        for r in p.imap(process, jobs, chunksize=1):
            rows.extend(r)
    df = pd.DataFrame(rows)
    df.to_parquet(os.path.join(out, "frontier_runs.parquet"))
    print(df.shape)
