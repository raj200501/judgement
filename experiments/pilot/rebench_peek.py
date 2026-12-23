import pyarrow.parquet as pq, json, glob, collections, sys
import os
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
files = sorted(glob.glob(f"{DATA_ROOT}/swe_rebench_lb/python_spring2026/*.parquet"))
t = pq.read_table(files[0], columns=["instance_id","agent_config_id","canonical_model","scaffold","run_index","resolved","exit_status","trajectory"])
row = t.slice(0,1).to_pylist()[0]
traj = json.loads(row["trajectory"])
print({k: row[k] for k in row if k != "trajectory"})
print("top keys:", list(traj.keys()))
print("usage:", traj.get("usage")); print("run:", traj.get("run")); print("evaluation:", traj.get("evaluation"))
ev = traj["events"]; print("n events", len(ev)); print(collections.Counter(e["type"] for e in ev))
for e in ev[:14]:
    d = {k: (str(v)[:300] if isinstance(v,(str,dict,list)) else v) for k, v in e.items()}
    print(d)
