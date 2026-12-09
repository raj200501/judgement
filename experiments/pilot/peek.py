import pyarrow.parquet as pq, json, sys
f = sys.argv[1]
t = pq.read_table(f, columns=["instance_id","model_name","target","exit_status","trajectory"])
print(t.num_rows)
row = t.slice(0,1).to_pylist()[0]
print({k: (v if k!="trajectory" else None) for k,v in row.items()})
traj = row["trajectory"]
print("n_msgs", len(traj))
for i,m in enumerate(traj[:8]):
    print("----", i, m["role"], m["mask"], (m["system_prompt"] or "")[:200].replace("\n"," | "), "|| TEXT:", (m["text"] or "")[:600].replace("\n"," | "))
print("==== last msgs")
for m in traj[-3:]:
    print("----", m["role"], (m["text"] or "")[:400].replace("\n"," | "))
