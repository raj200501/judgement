"""Export every judge's raw labels, joined to the item key, to experiments/labels/<exp>_<model>.csv.gz (audit trail).
The item texts are deterministic functions of the public data (see each build script); the labels are not, so they
are committed here."""
import os, glob, json
import pandas as pd
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels")
DIRS = {"exp1_hindsight": "/home/user/data/hindsight", "exp3_decisions": "/home/user/data/decisions",
        "exp4_dashboard": "/home/user/data/dashboard", "exp6_implicit": "/home/user/data/implicit",
        "exp7_redact": "/home/user/data/implicit7", "exp8_debias": "/home/user/data/debias"}
os.makedirs(OUT, exist_ok=True)
for exp, d in DIRS.items():
    keyf = f"{d}/key.parquet"
    K = pd.read_parquet(keyf) if os.path.exists(keyf) else None
    for mdir in sorted(glob.glob(f"{d}/out/*")):
        model = os.path.basename(mdir); rows = []
        for f in sorted(glob.glob(f"{mdir}/*.json")):
            try:
                for r in json.load(open(f)):
                    r["_batch_file"] = os.path.basename(f); rows.append(r)
            except Exception as e:
                print("skip", f, e)
        if not rows:
            continue
        L = pd.DataFrame(rows)
        if K is not None and "item_id" in L.columns:
            L = L.merge(K, on="item_id", how="left", suffixes=("", "_key"))
        L.to_csv(f"{OUT}/{exp}_{model}.csv.gz", index=False)
        print(f"{exp}_{model}: {len(L)} rows")
