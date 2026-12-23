"""Per-step flags for every nebius trajectory (all models), in the global row order of nebius_features.parquet.

Writes derived/immortal_steps.parquet under $JUDGEMENT_DATA (default ~/judgement-data), one row per assistant turn, and
checks that per-run sums reproduce the run-level features of experiments/pilot/extract_features.py. Single process,
one row group at a time.
"""
import sys, os, glob, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from common import (RAW, DERIVED, RES, STEPS_PATH, TEST_RE, REPRO_CREATE_RE, RUN_PY_RE, CLAIM_RE, SEARCH_NAMES,
                    CLS_CODE, aclass, get_cmd)

COLS = ["row", "step", "cls", "is_edit", "is_search", "tb", "se", "err", "nm", "test", "pyrun", "repro", "claim",
        "rep", "ai_len", "obs_len"]


def compact(out):
    S = pd.DataFrame(out, columns=COLS)
    for c in ["row", "step", "rep", "ai_len", "obs_len"]: S[c] = S[c].astype(np.int32)
    for c in COLS[2:13]: S[c] = S[c].astype(np.int8)
    return S


def process_file(path, row0):
    pf = pq.ParquetFile(path); row = row0; out = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["trajectory"])
        tr = t.column("trajectory").combine_chunks()
        offs = tr.offsets.to_numpy()
        flat = tr.flatten()
        roles = flat.field("role").to_pylist(); texts = flat.field("text").to_pylist()
        for r in range(len(tr)):
            a, b = offs[r], offs[r + 1]
            prev = None; rep = 1; step = 0
            for j in range(a, b):
                if roles[j] != "ai":
                    continue
                txt = texts[j] or ""
                obs = (texts[j + 1] or "") if (j + 1 < b and roles[j + 1] == "user") else ""
                c = get_cmd(txt)
                nm0 = c.split()[0] if c.split() else ""
                step += 1
                if step > 1 and c and c == prev: rep += 1
                else: rep = 1
                prev = c
                tb = "Traceback (most recent call last)" in obs
                se = "introduced new syntax error" in obs
                out.append((row, step, CLS_CODE[aclass(c)], nm0 == "edit", nm0 in SEARCH_NAMES, tb, se, tb or se,
                            ("No matches found" in obs) or ("not found" in obs.lower()[:200]),
                            bool(TEST_RE.search(c)), bool(RUN_PY_RE.search(c)), bool(REPRO_CREATE_RE.search(c)),
                            bool(CLAIM_RE.search(txt)), rep, len(txt), len(obs)))
            row += 1
        del t, tr, flat, roles, texts
    return row, compact(out)


if __name__ == "__main__":
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(RAW, "*.parquet")))
    parts = []; row = 0
    for f in files:
        row, part = process_file(f, row); parts.append(part)
        print(f"{os.path.basename(f)}: rows so far {row}, steps {sum(map(len, parts))}, {time.time()-t0:.0f}s", flush=True)
    S = pd.concat(parts, ignore_index=True); del parts
    S.to_parquet(STEPS_PATH, index=False)

    # ---- consistency check against the run-level features ----
    ft = pd.read_parquet(os.path.join(DERIVED, "nebius_features.parquet"))
    cs = pd.read_parquet(os.path.join(DERIVED, "nebius_cmdseq.parquet"), columns=["cmds"])
    g = S.groupby("row")
    mine = pd.DataFrame({
        "n_steps": g.size(), "n_edits": g.is_edit.sum(), "n_search": g.is_search.sum(),
        "n_traceback_obs": g.tb.sum(), "n_syntax_err_edits": g.se.sum(), "n_no_matches": g.nm.sum(),
        "n_python_runs": g.pyrun.sum(), "n_test_runs": g.test.sum(), "created_repro": g.repro.max(),
        "claimed_fixed": g.claim.max(), "max_consecutive_repeat": g.rep.max()}).reindex(range(len(ft)))
    lines = [f"runs in raw data: {row}; runs in nebius_features: {len(ft)}; steps: {len(S)}"]
    zero = ft.n_steps.values == 0
    lines.append(f"runs with zero steps (absent from step table): {int(zero.sum())}")
    for c in mine.columns:
        a = mine[c].fillna(0).values.astype(float); b = ft[c].values.astype(float)
        lines.append(f"{c:24s} mismatching runs: {int((a != b).sum())}")
    lines.append(f"cmdseq lengths equal n_steps: {bool((cs.cmds.map(len).values == ft.n_steps.values).all())}")
    rep = "\n".join(lines); print(rep)
    with open(os.path.join(RES, "extract_check.txt"), "w") as fh:
        fh.write(rep + "\n")
    print(f"done in {time.time()-t0:.0f}s")
