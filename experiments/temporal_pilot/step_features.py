"""Per-checkpoint prefix features for every trajectory alive at checkpoint t (n_steps > t)."""
import pyarrow.parquet as pq, re, sys, os, glob
from multiprocessing import Pool
import pandas as pd, numpy as np
from collections import Counter
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
TEST_RE = re.compile(r"(^|\s|;|&&)(pytest|py\.test|tox|nosetests|python\s+-m\s+(pytest|unittest|nose)|python\s+\S*test\S*\.py|\./runtests|python\s+runtests|python\s+manage\.py\s+test|make\s+test)", re.I)
REPRO_RE = re.compile(r"^create\s+\S*(reproduce|repro|bug|test_issue|issue)\S*", re.I)
RUN_PY_RE = re.compile(r"^python3?\s+(\S+\.py)")
CLAIM_RE = re.compile(r"\b(issue|bug|problem)\s+(has been|is now|seems to be|appears to be)\s+(fixed|resolved)|successfully (fixed|resolved)", re.I)
CKPTS = [3,5,8,10,12,15,20,25,30,40,50,60,80]
def get_cmd(text):
    if not text: return ""
    b = CMD_RE.findall(text); return b[-1].strip() if b else ""
def aclass(c):
    if not c: return "none"
    nm = c.split()[0]
    if nm == "create": return "create"
    if nm in ("python","python3","pytest","tox"): return "run"
    if nm in ("search_dir","search_file","find_file","grep","find"): return "search"
    if nm in ("open","goto","scroll_down","scroll_up"): return "nav"
    if nm == "edit": return "edit"
    if nm == "submit": return "submit"
    return "other"
def process(path):
    pf = pq.ParquetFile(path); out = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["instance_id","model_name","target","exit_status","trajectory"])
        for ti, row in enumerate(t.to_pylist()):
            traj = row["trajectory"] or []
            steps = []
            for i, m in enumerate(traj):
                if m["role"] == "ai":
                    obs = traj[i+1]["text"] if i+1 < len(traj) and traj[i+1]["role"] == "user" else ""
                    steps.append((get_cmd(m["text"]), obs or "", m["text"] or ""))
            n = len(steps)
            issue_chars = len(traj[1]["text"]) if len(traj) > 1 and traj[1]["text"] else 0
            base_chars = sum(len(traj[k]["text"] or "") for k in range(min(2,len(traj))))
            # running accumulators
            acc = Counter(); cmd_counter = Counter(); cur_rep = 1; max_rep = 1; chars = base_chars
            first_edit = -1; last_edit = -1; last_verify = -1; claimed = 0; created_repro = 0
            recent = []  # list of dicts per step
            ck_iter = iter(CKPTS); nxt = next(ck_iter)
            for k,(c,o,txt) in enumerate(steps):
                a = aclass(c); acc[a] += 1
                if c and not c.startswith(("scroll_","goto","open")): cmd_counter[c] += 1
                if k>0 and c and c == steps[k-1][0]: cur_rep += 1; max_rep = max(max_rep, cur_rep)
                else: cur_rep = 1
                tb = "Traceback (most recent call last)" in o
                se = "introduced new syntax error" in o
                nm = ("No matches found" in o) or ("not found" in o.lower()[:200])
                acc["tb"] += tb; acc["synerr"] += se; acc["nomatch"] += nm
                acc["test"] += bool(TEST_RE.search(c)); acc["pyrun"] += bool(RUN_PY_RE.search(c))
                if REPRO_RE.search(c): created_repro = 1
                if a == "edit":
                    if first_edit < 0: first_edit = k
                    last_edit = k
                if (RUN_PY_RE.search(c) or TEST_RE.search(c)) and last_edit >= 0 and k > last_edit and not tb: last_verify = k
                if CLAIM_RE.search(txt): claimed = 1
                chars += len(txt) + len(o)
                recent.append((a, tb or se, len(o)))
                tstep = k+1  # number of completed steps
                if nxt is not None and tstep == nxt:
                    if n > tstep:  # alive (not finished) at checkpoint
                        r5 = recent[-5:]
                        out.append(dict(instance_id=row["instance_id"], model=row["model_name"], y=float(bool(row["target"])),
                            exit=row["exit_status"] or "", n_steps=n, t=tstep, issue_chars=issue_chars, chars=chars,
                            n_edit=acc["edit"], n_search=acc["search"], n_nav=acc["nav"], n_create=acc["create"], n_run=acc["run"], n_other=acc["other"],
                            n_tb=acc["tb"], n_synerr=acc["synerr"], n_nomatch=acc["nomatch"], n_test=acc["test"], n_pyrun=acc["pyrun"],
                            created_repro=created_repro, claimed=claimed, max_rep=max_rep, cur_rep=cur_rep,
                            max_same=max(cmd_counter.values()) if cmd_counter else 0, distinct_frac=len(cmd_counter)/tstep,
                            first_edit=first_edit, since_last_edit=(tstep-1-last_edit) if last_edit>=0 else -1,
                            verified_after_edit=int(last_verify>last_edit>=0),
                            r5_edit=sum(x[0]=="edit" for x in r5), r5_err=sum(x[1] for x in r5), r5_nav=sum(x[0]=="nav" for x in r5),
                            r5_obslen=float(np.mean([x[2] for x in r5])), last_a=a))
                    nxt = next(ck_iter, None)
                if nxt is None: break
    return out
if __name__ == "__main__":
    files = sorted(glob.glob(f"{DATA_ROOT}/nebius_swe_agent/*.parquet"))
    with Pool(4) as p: res = p.map(process, files)
    df = pd.DataFrame([r for rr in res for r in rr]); df.to_parquet(sys.argv[1]); print(df.shape); print(df.groupby("t").size().to_dict())
