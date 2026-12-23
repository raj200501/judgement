"""Export every judge's raw labels, joined to the item key, to experiments/labels/<exp>_<model>.csv.gz (audit trail).
The item texts are deterministic functions of the public data (see each build script); the labels are not, so they
are committed here.

Usage: python export_labels.py [exp ...]   (default: every experiment; e.g. `python export_labels.py exp9_frontier`)"""
import os, glob, json, sys
import pandas as pd
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels")
DIRS = {"exp1_hindsight": f"{DATA_ROOT}/hindsight", "exp3_decisions": f"{DATA_ROOT}/decisions",
        "exp4_dashboard": f"{DATA_ROOT}/dashboard", "exp6_implicit": f"{DATA_ROOT}/implicit",
        "exp7_redact": f"{DATA_ROOT}/implicit7", "exp8_debias": f"{DATA_ROOT}/debias",
        "exp9_frontier": f"{DATA_ROOT}/frontier"}
os.makedirs(OUT, exist_ok=True)
for exp, d in DIRS.items():
    if sys.argv[1:] and exp not in sys.argv[1:]:
        continue
    for mdir in sorted(glob.glob(f"{d}/out/*")):
        model = os.path.basename(mdir); rows = []
        # Exp 9b forecasts (out/<model>_fc) are keyed by forecast_key.parquet, Exp 9c patch forecasts (out/<model>_patch)
        # by patch_key.parquet, the Exp 9d rationale classifications (out/rationale) by rationale_key.parquet on the
        # note id, everything else by key.parquet
        keyf, on = f"{d}/key.parquet", "item_id"
        if exp == "exp9_frontier" and model.endswith(("_fc", "_patch")):
            keyf = f"{d}/{'forecast' if model.endswith('_fc') else 'patch'}_key.parquet"
        if exp == "exp9_frontier" and model == "rationale":
            keyf, on = f"{d}/rationale_key.parquet", "id"
        K = pd.read_parquet(keyf) if os.path.exists(keyf) else None
        if K is not None and on == "id":
            K = K.rename(columns={"note_id": "id"})
        for f in sorted(glob.glob(f"{mdir}/*.json")):
            try:
                for r in json.load(open(f)):
                    r["_batch_file"] = os.path.basename(f); rows.append(r)
            except Exception as e:
                print("skip", f, e)
        if not rows:
            continue
        L = pd.DataFrame(rows)
        if K is not None and on in L.columns:
            L = L.merge(K, on=on, how="left", suffixes=("", "_key"))
        # Exp 9e (out/<model>_single): one item per judge; listed_item_id is the item its list file named. The analysis
        # (frontier/analyze_single.py) counts an answer only if its item_id equals it.
        sk = f"{d}/single_key.parquet"
        if exp == "exp9_frontier" and model.endswith("_single") and os.path.exists(sk):
            SK = pd.read_parquet(sk)[["list", "item_id"]].rename(columns={"item_id": "listed_item_id"})
            L["list"] = L["_batch_file"].str.replace(".json", "", regex=False)
            L = L.merge(SK, on="list", how="left")
        # mtime 0 keeps the gzip bytes deterministic for the files added from Exp 9 on
        comp = {"method": "gzip", "mtime": 0} if exp == "exp9_frontier" else "gzip"
        L.to_csv(f"{OUT}/{exp}_{model}.csv.gz", index=False, compression=comp)
        print(f"{exp}_{model}: {len(L)} rows")
