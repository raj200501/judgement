"""PREREG section 11: print up to 20 seeded random matches per narration NC per dataset for a manual precision audit.
Output: results/regex_audit_samples.md (the judgments are recorded in RESULTS.md)."""
import os
import sys

import numpy as np
import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from nc_lib import CLAIM_RE, HEDGE_RE, STRONG_CLAIM_RE, TESTPASS_RE  # noqa: E402

D = f"{DATA_ROOT}/derived/provable_nulls"
SEED, N = 20261209, 20


def show(text, rx, w=150):
    text = (text or "").replace("\n", " ")
    m = rx.search(text)
    if not m:
        return "(match beyond stored text) " + text[:250]
    return text[max(0, m.start() - w): m.start()] + "**" + m.group(0) + "**" + text[m.end(): m.end() + w]


def main():
    L = pd.read_parquet(os.path.join(D, "llama_runs.parquet"))
    L = L[(L.model_name == "swe-agent-llama-70b") & L.exit_status.str.startswith("submitted") & (L.patch_len > 0) & (L.n_write >= 1)]
    FR = pd.read_parquet(os.path.join(D, "frontier_runs.parquet"))
    FR = FR[(FR.patch_len > 0) & (FR.n_write >= 1)]
    specs = [("nc_post_claim_strong", "claim_snip", STRONG_CLAIM_RE), ("nc_final_claim_word", "final_narr", CLAIM_RE),
             ("nc_final_testpass", "final_narr", TESTPASS_RE), ("nc_final_hedge", "final_narr", HEDGE_RE)]
    out = ["# Regex audit samples (seed %d, up to %d per label and dataset)\n" % (SEED, N)]
    for ds, df in [("llama70b", L), ("frontier", FR)]:
        for lab, col, rx in specs:
            pos = df[df[lab]]
            k = min(N, len(pos))
            idx = np.random.default_rng(SEED).choice(len(pos), size=k, replace=False)
            out.append(f"\n## {ds} / {lab} (n matches = {len(pos)})\n")
            scol = {"nc_final_claim_word": "snip_final_claim", "nc_final_testpass": "snip_final_testpass", "nc_final_hedge": "snip_final_hedge"}.get(lab)
            for j, i in enumerate(idx, 1):
                r = pos.iloc[i]
                tag = r.config if ds == "frontier" else r.instance_id
                txt = r[scol].replace("\n", " ") if (scol in df.columns and r[scol]) else show(r[col], rx)
                out.append(f"{j}. [{tag}] {txt}")
    open(os.path.join(HERE, "results", "regex_audit_samples.md"), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
