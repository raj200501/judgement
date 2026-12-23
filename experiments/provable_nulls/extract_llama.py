"""Extract provable-null (NC) labels, re-derived real behaviors, landmark rows and patch hashes
from the raw nebius SWE-agent trajectories (all models; the analysis restricts the sample).

Usage: python extract_llama.py OUT_DIR
Writes OUT_DIR/llama_runs.parquet (one row per trajectory, same order as nebius_features.parquet)
   and OUT_DIR/llama_landmarks.parquet (one row per trajectory x landmark t it is alive at).
"""
import glob
import hashlib
import os
import re
import sys
from collections import Counter
from multiprocessing import Pool

import pandas as pd
import pyarrow.parquet as pq

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nc_lib import STRONG_CLAIM_RE, classify_shell, nc_labels  # noqa: E402

RAW = f"{DATA_ROOT}/nebius_swe_agent/*.parquet"
LANDMARKS = [10, 15, 20, 25, 30]
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
# --- copied from experiments/pilot/extract_features.py (real behaviors) ---
TEST_RE = re.compile(r"(^|\s|;|&&)(pytest|py\.test|tox|nosetests|python\s+-m\s+(pytest|unittest|nose)|python\s+\S*test\S*\.py|\./runtests|python\s+runtests|python\s+manage\.py\s+test|make\s+test)", re.I)
REPRO_CREATE_RE = re.compile(r"^create\s+\S*(reproduce|repro|bug|test_issue|issue)\S*", re.I)
RUN_PY_RE = re.compile(r"^python3?\s+(\S+\.py)")


def get_cmd(text):
    b = CMD_RE.findall(text or "")
    return b[-1].strip() if b else ""


def narr(text):
    return CMD_RE.sub("", text or "").replace("DISCUSSION", "").strip()


def is_test_path(p):
    p = p.lower()
    return ("/tests/" in p or p.startswith("tests/") or "/test/" in p or re.search(r"(^|/)test_[^/]*\.py$", p) is not None or p.endswith("_test.py") or "conftest" in p)


def real_prefix(cmds, T):
    """Pilot real behaviors (extract_features.py logic) computed on steps [0, T)."""
    c = cmds[:T]
    n = len(c)
    names = [(x.split()[0] if x.split() else "") for x, _ in c]
    edits = [k for k, nm in enumerate(names) if nm == "edit"]
    rep, cur = (1 if n else 0), 1
    for k in range(1, n):
        if c[k][0] and c[k][0] == c[k - 1][0]:
            cur += 1
            rep = max(rep, cur)
        else:
            cur = 1
    cc = Counter(x for x, _ in c if x and not x.startswith(("scroll_", "goto", "open")))
    cur_file, edited_files, edited_test = None, set(), False
    for x, o in c:
        m = re.match(r"^(open|create)\s+\"?([^\s\"]+)", x)
        if m:
            cur_file = m.group(2)
        m2 = re.search(r"\[File:\s*([^\s\]]+)", o)
        if m2:
            cur_file = m2.group(1)
        if x.startswith("edit") and cur_file:
            edited_files.add(cur_file)
            if is_test_path(cur_file):
                edited_test = True
    return {
        "created_repro": any(REPRO_CREATE_RE.search(x) for x, _ in c),
        "ran_tests": any(TEST_RE.search(x) for x, _ in c),
        "edited_test_file": edited_test,
        "syntax_err>=3": sum("introduced new syntax error" in o for _, o in c) >= 3,
        "traceback>=3": sum("Traceback (most recent call last)" in o for _, o in c) >= 3,
        "cmd_not_found": sum("command not found" in o for _, o in c) > 0,
        "no_matches>=3": sum(("No matches found" in o) or ("not found" in o.lower()[:200]) for _, o in c) >= 3,
        "pip_install": sum(bool(re.search(r"pip3?\s+install", x)) for x, _ in c) > 0,
        "consec_repeat>=4": rep >= 4,
        "same_cmd>=8": (max(cc.values()) if cc else 0) >= 8,
        "n_steps>=40": n >= 40,
        "n_edits>=10": len(edits) >= 10,
        "n_search>=6": sum(nm in ("search_dir", "search_file", "find_file", "grep", "find") for nm in names) >= 6,
        "files_edited>=3": len(edited_files) >= 3,
        "explore_frac>=0.4": ((edits[0] / n) if (edits and n) else 1.0) >= 0.4,
        "reproduced_before_edit": any(RUN_PY_RE.search(c[k][0]) is not None for k in range(0, edits[0])) if edits else False,
    }


def snippet(texts, rx, w=120):
    for t in texts:
        m = rx.search(t or "")
        if m:
            return t[max(0, m.start() - w): m.end() + w]
    return ""


def process(job):
    path, rg = job
    pf = pq.ParquetFile(path)
    t = pf.read_row_group(rg, columns=["instance_id", "model_name", "target", "exit_status", "trajectory", "generated_patch"])
    runs, lms = [], []
    for row in t.to_pylist():
        traj = row["trajectory"] or []
        steps = []  # (cmd_full, obs, ai_text)
        for i, m in enumerate(traj):
            if m["role"] == "ai":
                obs = traj[i + 1]["text"] if i + 1 < len(traj) and traj[i + 1]["role"] == "user" else ""
                steps.append((get_cmd(m["text"]), obs or "", m["text"] or ""))
        n = len(steps)
        acts, nar = [], []
        for k, (c, o, txt) in enumerate(steps):
            r = classify_shell(c) if c else dict(cls="none", kind="none", test=False, pyrun=False, install=False)
            acts.append(dict(pos=k, cls=r["cls"], kind=r["kind"], test=r["test"], pyrun=r["pyrun"]))
            nar.append((k, narr(txt)))
        fin_pos, fin_txt = (n - 1, nar[-1][1]) if n else (None, None)
        lab = nc_labels(acts, nar, fin_pos, fin_txt)
        patch = row["generated_patch"] or ""
        cmds = [(c, o) for c, o, _ in steps]
        rid = len(runs)
        d = dict(instance_id=row["instance_id"], model_name=row["model_name"], target=bool(row["target"]), exit_status=row["exit_status"] or "",
                 n_steps=n, patch_md5=hashlib.md5(patch.encode()).hexdigest(), patch_len=len(patch),
                 patch_n_files=len(re.findall(r"^diff --git", patch, re.M)),
                 patch_touches_tests=bool(re.search(r"^diff --git a/\S*test", patch, re.M)),
                 n_write=sum(a["cls"] == "write" for a in acts), n_exec=sum(a["cls"] == "exec" for a in acts),
                 n_read=sum(a["cls"] == "read" for a in acts), n_none=sum(a["cls"] == "none" for a in acts),
                 final_cls=acts[-1]["cls"] if acts else "", final_cmd=(steps[-1][0].split("\n")[0][:60] if n else ""),
                 final_narr=(fin_txt or "")[:800],
                 claim_snip=snippet([t2 for p2, t2 in nar if p2 > lab["lw_c"]], STRONG_CLAIM_RE),
                 **lab)
        d.update({"re_" + k: v for k, v in real_prefix(cmds, n).items()})
        runs.append(d)
        # landmark rows: alive at t (n_steps > t); labels on steps [0, t)
        lw_c, lw_e = lab["lw_c"], lab["lw_e"]
        tb = ["Traceback (most recent call last)" in o for _, o in cmds]
        se = ["introduced new syntax error" in o for _, o in cmds]
        for T in LANDMARKS:
            if n <= T:
                break
            post = [a for a in acts[:T] if a["pos"] > lw_c and a["cls"] == "read"]
            post_e = [a for a in acts[:T] if a["pos"] > lw_e and a["cls"] in ("read", "exec")]
            post_e_run = [a for a in post_e if a["cls"] == "exec" and (a["test"] or a["pyrun"])]
            wpos = [a["pos"] for a in acts[:T] if a["cls"] == "write"]
            L = dict(rid=rid, t=T,
                     nc_post_read_any=len(post) >= 1, nc_post_read_ge3=len(post) >= 3,
                     nc_post_view=any(a["kind"] == "view" for a in post), nc_post_search=any(a["kind"] == "search" for a in post),
                     nc_post_git=any(a["kind"] == "git" for a in post),
                     nc_post_claim_strong=any(STRONG_CLAIM_RE.search(tx or "") for p2, tx in nar[:T] if p2 > lw_c),
                     nc_final_claim_word=False, nc_final_testpass=False, nc_final_hedge=False,
                     nc2_post_run=len(post_e_run) >= 1, nc2_post_test=any(a["test"] for a in post_e_run), nc2_post_any=len(post_e) >= 1,
                     nc2_post_claim_strong=any(STRONG_CLAIM_RE.search(tx or "") for p2, tx in nar[:T] if p2 > lw_e),
                     s_n_writes=len(wpos), s_any_write=len(wpos) > 0, s_since_write=min(T - 1 - wpos[-1], 10) if wpos else 10,
                     s_n_tb=sum(tb[:T]), s_n_synerr=sum(se[:T]), s_r5_err=sum(tb[k] or se[k] for k in range(T - 5, T)),
                     s_n_exec=sum(a["cls"] == "exec" for a in acts[:T]))
            L.update(real_prefix(cmds, T))
            lms.append(L)
    return runs, lms


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(RAW))
    jobs = [(f, rg) for f in files for rg in range(pq.ParquetFile(f).num_row_groups)]
    R, L, off = [], [], 0
    with Pool(3) as p:
        for runs, lms in p.imap(process, jobs, chunksize=1):
            for x in lms:
                x["rid"] += off
            off += len(runs)
            R.extend(runs)
            L.extend(lms)
    df = pd.DataFrame(R)
    df.to_parquet(os.path.join(out, "llama_runs.parquet"))
    pd.DataFrame(L).to_parquet(os.path.join(out, "llama_landmarks.parquet"))
    print(df.shape, len(L))
