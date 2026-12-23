"""Fetch raw Nebius SWE-agent trajectories by global row index (row order = sorted shards, row groups, rows,
matching extract_cmdseq.py)."""
import pyarrow.parquet as pq, glob, os, numpy as np
DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/nebius_swe_agent"
COLS = ["instance_id", "model_name", "target", "trajectory", "exit_status", "generated_patch"]
def load_rows(rows):
    files = sorted(glob.glob(os.path.join(DATA, "*.parquet")))
    want = sorted(set(int(r) for r in rows)); out = {}; base = 0
    for f in files:
        pf = pq.ParquetFile(f); n = pf.metadata.num_rows
        local = [r - base for r in want if base <= r < base + n]
        if local:
            rg_off = 0
            for rg in range(pf.num_row_groups):
                m = pf.metadata.row_group(rg).num_rows
                sel = [l for l in local if rg_off <= l < rg_off + m]
                if sel:
                    t = pf.read_row_group(rg, columns=COLS).to_pylist()
                    for l in sel: out[base + l] = t[l - rg_off]
                rg_off += m
        base += n
    return out
