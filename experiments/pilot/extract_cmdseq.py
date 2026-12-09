"""Extract per-trajectory action (command) sequences + per-step observation hash, for prefix-tree analysis."""
import pyarrow.parquet as pq, re, sys, os, glob, hashlib
from multiprocessing import Pool
import pandas as pd
CMD_RE = re.compile(r"```(?:[a-zA-Z]*)\n(.*?)```", re.S)
def get_cmd(text):
    if not text: return ""
    b = CMD_RE.findall(text)
    return b[-1].strip() if b else ""
def h(s): return hashlib.md5((s or "").encode()).hexdigest()[:10]
def process(path):
    pf = pq.ParquetFile(path); out = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["instance_id","model_name","target","trajectory"])
        for row in t.to_pylist():
            traj = row["trajectory"] or []
            cmds, obsh = [], []
            for i, m in enumerate(traj):
                if m["role"] == "ai":
                    cmds.append(get_cmd(m["text"]))
                    obs = traj[i+1]["text"] if i+1 < len(traj) and traj[i+1]["role"] == "user" else ""
                    obsh.append(h(obs))
            out.append(dict(instance_id=row["instance_id"], model_name=row["model_name"], target=bool(row["target"]),
                            cmds=cmds, obsh=obsh, sys_h=h(traj[0]["system_prompt"] if traj else ""), issue_h=h(traj[1]["text"] if len(traj)>1 else "")))
    return out
if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.parquet")))
    with Pool(4) as p: res = p.map(process, files)
    df = pd.DataFrame([r for rr in res for r in rr]); df.to_parquet(sys.argv[2]); print(df.shape)
