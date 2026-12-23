"""Extract action sequences + metadata from SWE-rebench leaderboard trajectories (python_spring2026)."""
import pyarrow.parquet as pq, json, glob, hashlib, ast, re, sys
from multiprocessing import Pool
import pandas as pd
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
def h(s): return hashlib.md5((s or "").encode()).hexdigest()[:10]
def norm_input(tool, inp):
    try: d = ast.literal_eval(inp) if isinstance(inp, str) else inp
    except Exception:
        try: d = json.loads(inp)
        except Exception: d = {"raw": str(inp)}
    if not isinstance(d, dict): d = {"raw": str(d)}
    d = {k: v for k, v in d.items() if k not in ("description", "timeout", "explanation", "thought", "reason")}
    return json.dumps(d, sort_keys=True, default=str)
def process(path):
    t = pq.read_table(path, columns=["trajectory_id","instance_id","agent_config_id","canonical_model","scaffold","reasoning_effort","run_index","resolved","exit_status","trajectory"])
    out = []
    for row in t.to_pylist():
        try: traj = json.loads(row["trajectory"])
        except Exception: continue
        acts, obs, pending = [], [], {}
        for e in traj.get("events", []):
            if e.get("type") == "tool_call":
                acts.append(f'{e.get("tool")}::{norm_input(e.get("tool"), e.get("input"))}'); obs.append(None)
                pending[e.get("tool_call_id")] = len(acts) - 1
            elif e.get("type") == "tool_result":
                i = pending.get(e.get("tool_call_id"))
                if i is not None: obs[i] = h(str(e.get("content")) + "|" + str(e.get("status")))
        u = traj.get("usage") or {}; tok = (u.get("tokens") or {})
        out.append(dict(trajectory_id=row["trajectory_id"], instance_id=row["instance_id"], config=row["agent_config_id"],
                        model=row["canonical_model"], scaffold=row["scaffold"], effort=row["reasoning_effort"], run=row["run_index"],
                        y=int(row["resolved"]), exit_status=row["exit_status"], n_tool_calls=len(acts), cost=u.get("cost_usd"),
                        tokens_total=tok.get("total"), wall=u.get("wall_time_seconds"),
                        acts=acts, obsh=[o or "" for o in obs]))
    return out
if __name__ == "__main__":
    files = sorted(glob.glob(f"{DATA_ROOT}/swe_rebench_lb/python_spring2026/*.parquet"))
    with Pool(4) as p: res = p.map(process, files)
    df = pd.DataFrame([r for rr in res for r in rr]); df.to_parquet(f"{DATA_ROOT}/derived/rebench_actions.parquet")
    print(df.shape); print(df.groupby("config").y.agg(["mean","count"]).sort_values("mean").to_string())
