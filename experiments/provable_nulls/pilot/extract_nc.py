"""Extract negative-control candidates: final-message narration and post-last-write read-only actions."""
import pyarrow.parquet as pq, re, sys, os, glob, hashlib
from multiprocessing import Pool
import pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
WRITE_RE = re.compile(r"^(edit|create|rm|mv|cp|touch|patch|git\s+(apply|checkout|stash|reset|restore|am|cherry-pick)|sed\s+-i)|(^|\s)(>|>>)\s*\S", re.I)
PY_RE = re.compile(r"^(python3?|pytest|tox)\b")
NAV_RE = re.compile(r"^(open|goto|scroll_down|scroll_up|search_dir|search_file|find_file|grep|find|ls|cat|head|tail|pwd|cd|git\s+(diff|status|log|show))\b")
CLAIM_RE = re.compile(r"\b(fix(ed)?|resolv(ed|es)|work(s|ing)\s+(as\s+expected|correctly)|successfully|verified|confirm(ed|s)|issue\s+(is|has been)\s+(fixed|resolved)|no\s+longer)\b", re.I)
STRONG_CLAIM_RE = re.compile(r"\b(issue|bug|problem|error)\s+(has been|is now|seems to be|appears to be|is)\s+(fixed|resolved)|successfully (fixed|resolved)|fix (works|is working)|verified (the|that the) fix|confirms? (that )?the (fix|issue)", re.I)
HEDGE_RE = re.compile(r"\b(might|may|unable|could not|couldn't|cannot|can't|not sure|unclear|seems|appears|should|hopefully|perhaps|did not|didn't)\b", re.I)
TESTPASS_RE = re.compile(r"\b(tests?\s+(pass|passed|passing|succeed)|all tests|ran successfully|without (any )?errors?)\b", re.I)
def get_cmd(text):
    b = CMD_RE.findall(text or "")
    return b[-1].strip() if b else ""
def narr(text):
    return CMD_RE.sub("", text or "").replace("DISCUSSION", "").strip()
def process(path):
    pf = pq.ParquetFile(path); out = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["instance_id","model_name","target","exit_status","trajectory","generated_patch"])
        for row in t.to_pylist():
            traj = row["trajectory"] or []
            ai = [m["text"] or "" for m in traj if m["role"] == "ai"]
            cmds = [get_cmd(x) for x in ai]
            nars = [narr(x) for x in ai]
            first = [c.splitlines()[0].strip() if c else "" for c in cmds]
            writes = [i for i, c in enumerate(first) if c and WRITE_RE.search(c)]
            lw = writes[-1] if writes else -1
            post = list(range(lw + 1, len(first)))
            post_nonsubmit = [i for i in post if not first[i].startswith("submit")]
            fin = nars[-1] if nars else ""
            d = dict(instance_id=row["instance_id"], model_name=row["model_name"], target=bool(row["target"]), exit_status=row["exit_status"] or "",
                     n_steps=len(cmds), last_write_idx=lw, n_writes=len(writes),
                     n_post_write=len(post_nonsubmit),
                     post_write_pyrun=any(PY_RE.search(first[i]) for i in post_nonsubmit),
                     post_write_nav=any(NAV_RE.search(first[i]) for i in post_nonsubmit),
                     post_write_claim=any(STRONG_CLAIM_RE.search(nars[i]) for i in post),
                     final_strong_claim=bool(STRONG_CLAIM_RE.search(fin)),
                     final_claim_word=bool(CLAIM_RE.search(fin)),
                     final_hedge=bool(HEDGE_RE.search(fin)),
                     final_testpass=bool(TESTPASS_RE.search(fin)),
                     final_len=len(fin),
                     final_cmd=first[-1][:40] if first else "",
                     patch_h=hashlib.md5((row.get("generated_patch") or "").encode()).hexdigest()[:12],
                     patch_len=len(row.get("generated_patch") or ""))
            out.append(d)
    return out
if __name__ == "__main__":
    files = sorted(glob.glob(f"{DATA_ROOT}/nebius_swe_agent/*.parquet"))
    with Pool(4) as p: res = p.map(process, files)
    df = pd.DataFrame([r for rr in res for r in rr]); df.to_parquet(sys.argv[1]); print(df.shape)
