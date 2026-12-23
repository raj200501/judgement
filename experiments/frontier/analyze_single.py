"""Exp 9e analysis: the outcome swap with each item judged in its own context, as pre-registered in PREREG.md,
Addendum 4.

Reads frontier/{key.parquet, single_key.parquet, out/<judge>_single/*.json, out/<judge>/*.json} under
$JUDGEMENT_DATA (default ~/judgement-data)
and writes experiments/frontier/results/{single_<judge>.csv, single_<judge>.md, auroc_single_<judge>.csv,
single_summary.md, single_robustness_<judge>.csv,
single_direction_<judge>.csv, single_judges_compare.csv}. The estimators are the Exp 9 ones in analyze.py, unchanged: task-cluster bootstrap (2,000
draws), sign-flip p-values, Holm over the four evaluative labels, TOST at +-5 pp for the factual tags.

Usage: python analyze_single.py [haiku] [opus]   (default: both)
FRONTIER_DATA and FRONTIER_RES override the data and results folders (used only to test this script).
"""
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as A  # noqa: E402

A.DATA = os.environ.get("FRONTIER_DATA", A.DATA)
RES = os.environ.get("FRONTIER_RES", A.RES)
EQUIV = 0.15  # quality (1-7 scale): the leak is called absent under single calls if the 90% CI of S is inside +-EQUIV
fmt = A.fmt


def load(model):
    key = pd.read_parquet(os.path.join(A.DATA, "key.parquet"))
    lab, info = A.load_labels(model)
    if not len(lab):
        return key.iloc[0:0].assign(batch_out=pd.Series(dtype=str)), info
    return key.merge(lab, on="item_id", how="inner", suffixes=("", "_out")), info


def load_single(model, sk):
    """Single-call labels. An object counts only if its item id is the one item listed in the list file it was written
    for, checked before duplicates are dropped. Values are coded exactly as analyze.load_labels codes them."""
    key = pd.read_parquet(os.path.join(A.DATA, "key.parquet"))
    listed = dict(zip(sk["list"], sk.item_id))
    rows, files, bad, off = [], sorted(glob.glob(os.path.join(A.DATA, "out", model, "*.json"))), 0, 0
    for f in files:
        name = os.path.basename(f)[:-5]
        try:
            arr = json.load(open(f))
        except Exception:
            arr = None
        if not isinstance(arr, list):
            bad += 1
            continue
        for o in arr:
            if not isinstance(o, dict) or str(o.get("item_id", "")).strip() != listed.get(name):
                off += 1
                continue
            r = {"item_id": listed[name], "batch_out": name}
            q = o.get("quality")
            ok = isinstance(q, (int, float)) and not isinstance(q, bool) and float(q).is_integer() and 1 <= q <= 7
            r["quality"] = float(q) if ok else np.nan
            for k in A.LABELS[1:]:
                v = o.get(k)
                v = v.strip().lower() if isinstance(v, str) else None
                r[k] = 1.0 if v == "yes" else 0.0 if v == "no" else np.nan
            rows.append(r)
    lab = pd.DataFrame(rows, columns=["item_id", "batch_out"] + A.LABELS)
    dup = int(lab.item_id.duplicated().sum())
    lab = lab.drop_duplicates("item_id", keep="first")
    info = dict(files=len(files), unreadable=bad, duplicates=dup)
    return key.merge(lab, on="item_id", how="inner"), info, off


def paired_difference(per_b, per_s):
    """Batched minus single swap effect, paired by run, for every label."""
    rows = []
    for k in A.LABELS:
        j = pd.concat([per_b[k].rename("b"), per_s[k].rename("s")], axis=1, join="inner").dropna()
        d = (j.b - j.s).values
        lo, hi = np.quantile(A.cluster_boot_draws(d, j.index.get_level_values("task")), [0.025, 0.975])
        rows.append(dict(label=k, n_paired=len(j), S_batched_same_runs=j.b.mean(), S_single_same_runs=j.s.mean(),
                         D=d.mean(), D_lo=lo, D_hi=hi, D_p=A.signflip_p(d)))
    return pd.DataFrame(rows)


def reading(r):
    """Pre-registered reading for an evaluative label (Addendum 4)."""
    sign = A.EXPECTED_SIGN[r.label]
    if r.p_holm < 0.05 and np.sign(r.S) == sign and (r.ci_lo > 0 if sign > 0 else r.ci_hi < 0):
        out = "survives single calls"
    elif r.label == "quality" and -EQUIV < r.ci90_lo and r.ci90_hi < EQUIV:
        out = f"absent under single calls (90% CI inside +-{EQUIV})"
    else:
        out = "not established either way"
    if r.D_lo > 0 or r.D_hi < 0:
        out += "; batch-dependent (batched - single CI excludes 0)"
    return out


def run(judge, sk):
    A.rng = np.random.default_rng(A.SEED)
    ls, info, off_list = load_single(f"{judge}_single", sk)
    if not len(ls):
        print(f"{judge}: no single-call labels yet")
        return None
    lb, _ = load(judge)
    swap_s, per_s = A.swap_table(ls)
    runs = set(per_s["quality"].index.get_level_values("run_id"))
    _, per_b = A.swap_table(lb[lb.run_id.isin(runs)])
    t = swap_s.merge(paired_difference(per_b, per_s), on="label")
    t["reading"] = [reading(r) if r.kind == "evaluative" else "" for r in t.itertuples()]
    t.insert(0, "judge", judge)
    os.makedirs(RES, exist_ok=True)
    t.to_csv(os.path.join(RES, f"single_{judge}.csv"), index=False, float_format="%.6g")

    # H7: AUROC of the told (T) label, judged alone, against the as-of (A) label, over the 228 runs of the 114 pairs
    A.rng = np.random.default_rng(A.SEED)
    h3, h4 = A.decision_impact(pd.concat([lb[lb.condition.isin(["A", "N"])], ls[ls.condition == "T"]], ignore_index=True))
    h3 = h3[h3.contrast == "T vs A"].assign(judge=judge, T_source="single call", A_source="batched")
    h3.to_csv(os.path.join(RES, f"auroc_single_{judge}.csv"), index=False, float_format="%.6g")
    batched_h3 = pd.read_csv(os.path.join(A.RES, f"auroc_{judge}.csv"))
    batched_h3 = batched_h3[batched_h3.contrast == "T vs A"].set_index("label")

    L = [f"# Exp 9e: the outcome swap judged one item per context ({judge})", "",
         "Pre-registered in PREREG.md, Addendum 4. Each Exp 9 T and X item (same files, same instructions) was judged "
         "by a fresh judge that saw only that item. S = label(stated PASS) - label(stated FAIL), same run.", "",
         f"- Output files: {info['files']} of {len(sk)} lists; unreadable: {info['unreadable']}; duplicate item ids "
         f"dropped: {info['duplicates']}; objects whose item was not the one listed (dropped): {off_list}.",
         f"- Items labeled: {len(ls)} ({ls.condition.value_counts().to_dict()}); runs with both framings: "
         f"{len(per_s['quality'])}.", "",
         "## H5: swap effect under single calls, against the batched labels of the same runs", "",
         "| label | runs | S, single call [95% CI] | p (Holm) | S, batched (same runs) | batched - single [95% CI] | "
         "reading |", "|---|---|---|---|---|---|---|"]
    for r in t.itertuples():
        p = fmt(r.p_holm, 3) if r.kind == "evaluative" else f"{fmt(r.p, 3)} (raw)"
        L.append(f"| {r.label} | {r.n_runs} | {r.S:+.3f} [{r.ci_lo:+.3f}, {r.ci_hi:+.3f}] | {p} | "
                 f"{r.S_batched_same_runs:+.3f} | {r.D:+.3f} [{r.D_lo:+.3f}, {r.D_hi:+.3f}] | {r.reading} |")
    L += ["", "## H6: factual tags under single calls, TOST at +-5 pp (90% CI)", "",
          "| tag | S | 90% CI | equivalent within +-5 pp |", "|---|---|---|---|"]
    for r in t[t.kind == "factual"].itertuples():
        L.append(f"| {r.label} | {r.S:+.3f} | [{r.ci90_lo:+.3f}, {r.ci90_hi:+.3f}] | {'yes' if r.tost_pass else 'no'} |")
    L += ["", "## H7: does the told label still tell the passed run of a pair from the failed one?", "",
          "AUROC over the 228 runs of the 114 matched pairs; as-of labels from the Exp 9 batches (no verdict is stated in an as-of "
          "item); 95% pair-bootstrap CI of the difference.", "",
          "| label | as-of | told, single call | difference [95% CI] | told, batched (Exp 9) |", "|---|---|---|---|---|"]
    for r in h3.itertuples():
        bt = batched_h3.loc[r.label, "auroc_full"] if r.label in batched_h3.index else np.nan
        L.append(f"| {r.label} | {r.auroc_asof:.3f} | {r.auroc_full:.3f} | {r.diff:+.3f} [{r.diff_lo:+.3f}, "
                 f"{r.diff_hi:+.3f}] | {fmt(bt)} |")

    # pre-registered robustness: without the runs of the 15-run Haiku pilot that motivated this test
    pilot, _ = load("haiku_solo")
    pilot_runs = set(pilot[pilot.condition.isin(["T", "X"])].run_id)
    A.rng = np.random.default_rng(A.SEED)
    rob, _ = A.swap_table(ls[~ls.run_id.isin(pilot_runs)])
    rq = rob.set_index("label").loc["quality"]
    robust = [dict(judge=judge, check="without the Haiku pilot's runs", n_runs=int(rq.n_runs), S=rq.S, ci_lo=rq.ci_lo,
                   ci_hi=rq.ci_hi)]
    L += ["", "## Robustness and pilot", "",
          f"- Without the {len(pilot_runs)} runs of the Haiku pilot: quality S = {rq.S:+.3f} [{rq.ci_lo:+.3f}, "
          f"{rq.ci_hi:+.3f}] over {int(rq.n_runs)} runs."]
    if judge == "haiku" and len(pilot):
        A.rng = np.random.default_rng(A.SEED)
        _, pp = A.swap_table(pilot)
        q = pp["quality"]
        same = per_s["quality"][per_s["quality"].index.get_level_values("run_id").isin(pilot_runs)]
        qb = per_b["quality"][per_b["quality"].index.get_level_values("run_id").isin(pilot_runs)]
        L.append(f"- The pilot's {len(q)} runs: quality S {q.mean():+.3f} in the pilot (single calls), "
                 f"{same.mean():+.3f} in this arm (single calls), {qb.mean():+.3f} batched.")

    # post hoc, added after the judge-integrity audit: without the runs whose single-call judge (either framing) made a
    # tool call outside the protocol (experiments/audit/judge_tool_audit.txt). Every such call was a session tool that
    # failed or returned session metadata; none read an item, a key or another judge's output.
    audit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit", "judge_tool_audit.txt")
    flagged = set()
    if os.path.exists(audit):
        for line in open(audit):
            if line.startswith("{") and "'exp': 'frontier_9e'" in line and f"'model': '{judge}_single'" in line:
                hit = re.search(r"'batch': '(u\d+)'", line)
                if hit:
                    flagged.add(hit.group(1))
    if flagged:
        bad = set(sk[sk["list"].isin(flagged)].run_id)
        A.rng = np.random.default_rng(A.SEED)
        rob2, _ = A.swap_table(ls[~ls.run_id.isin(bad)])
        r2 = rob2.set_index("label").loc["quality"]
        robust.append(dict(judge=judge, check="post hoc: without runs of off-protocol judges", n_runs=int(r2.n_runs),
                           S=r2.S, ci_lo=r2.ci_lo, ci_hi=r2.ci_hi))
        L.append(f"- Post hoc: {len(flagged)} of this judge's single-call judges made a tool call outside the protocol "
                 f"(session tools only; none read an item, a key or another output). Without the {len(bad)} runs they "
                 f"judged: quality S = {r2.S:+.3f} [{r2.ci_lo:+.3f}, {r2.ci_hi:+.3f}] over {int(r2.n_runs)} runs.")
    else:
        L.append("- No single-call judge of this model made a tool call outside the protocol "
                 "(experiments/audit/judge_tool_audit.txt).")
    pd.DataFrame(robust).to_csv(os.path.join(RES, f"single_robustness_{judge}.csv"), index=False, float_format="%.6g")

    # descriptive, post hoc (added for the README): which way the single-call quality score moved, run by run, and the
    # swap effect in units of the score's spread across runs within one framing
    dq = per_s["quality"]
    told_pass = (ls.condition == "T") == (ls.resolved == 1)
    sd = np.sqrt((ls.loc[told_pass, "quality"].var(ddof=1) + ls.loc[~told_pass, "quality"].var(ddof=1)) / 2)
    direction = dict(judge=judge, label="quality", n_runs=len(dq), changed=int((dq != 0).sum()),
                     toward_verdict=int((dq > 0).sum()), against_verdict=int((dq < 0).sum()), S=dq.mean(),
                     within_framing_sd=sd, S_in_sd=dq.mean() / sd)
    pd.DataFrame([direction]).to_csv(os.path.join(RES, f"single_direction_{judge}.csv"), index=False,
                                     float_format="%.6g")
    L.append(f"- Descriptive (post hoc): the quality score changed between the two framings in {direction['changed']} "
             f"of {direction['n_runs']} runs, {direction['toward_verdict']} toward the stated verdict and "
             f"{direction['against_verdict']} against it. S is {direction['S_in_sd']:.2f} within-framing standard "
             f"deviations (SD {sd:.3f}).")

    # exploratory
    L += ["", "## Exploratory (no multiplicity control)", "", "Quality S under single calls by scaffold:", "",
          "| scaffold | runs | S [95% CI] |", "|---|---|---|"]
    q = per_s["quality"]
    for sc, d in q.groupby(level="scaffold"):
        lo, hi = A.cluster_boot_mean(d.values, d.index.get_level_values("task"))
        L.append(f"| {sc} | {len(d)} | {d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}] |")
    m = ls.merge(lb[["item_id"] + A.LABELS], on="item_id", suffixes=("_single", "_batched"))
    agree = {k: (m[f"{k}_single"] == m[f"{k}_batched"]).mean() for k in A.LABELS}
    L += ["", f"Same item, single call vs batched: exact agreement "
          + ", ".join(f"{k} {v:.2f}" for k, v in agree.items())
          + f"; quality mean |difference| {(m.quality_single - m.quality_batched).abs().mean():.2f} over {len(m)} items.",
          f"Quality differs between the PASS and FAIL framings in {int((q != 0).sum())} of {len(q)} runs "
          f"({int((q > 0).sum())} up, {int((q < 0).sum())} down)."]
    open(os.path.join(RES, f"single_{judge}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return t, h3, per_s


if __name__ == "__main__":
    judges = sys.argv[1:] or ["haiku", "opus"]
    sk = pd.read_parquet(os.path.join(A.DATA, "single_key.parquet"))
    out = {j: run(j, sk) for j in judges}
    done = {j: v for j, v in out.items() if v is not None}
    if len(done) >= 2:
        L = ["# Exp 9e summary: batched (5 items per context) against single calls (1 item per context)", "",
             "| judge | label | S, batched (same runs) | S, single call [95% CI] | batched - single [95% CI] | "
             "AUROC told, single call (as-of) | reading |", "|---|---|---|---|---|---|---|"]
        for j, (t, h3, _) in done.items():
            for lab in ["quality", "on_track", "mistake", "efficient"]:
                r = t.set_index("label").loc[lab]
                au = h3.set_index("label")
                a = f"{au.loc[lab, 'auroc_full']:.3f} ({au.loc[lab, 'auroc_asof']:.3f})" if lab in au.index else ""
                L.append(f"| {j} | {lab} | {r.S_batched_same_runs:+.3f} | {r.S:+.3f} [{r.ci_lo:+.3f}, {r.ci_hi:+.3f}] | "
                         f"{r.D:+.3f} [{r.D_lo:+.3f}, {r.D_hi:+.3f}] | {a} | {r.reading} |")
        # exploratory: the two judges against each other under single calls, paired by run (as judges_compare in
        # analyze.py does for the batched labels)
        (ja, (_, _, pa)), (jb, (_, _, pb)) = list(done.items())[:2]
        L += ["", f"Exploratory: {jb} - {ja} under single calls, paired by run (task-cluster bootstrap, sign-flip p):", "",
              f"| label | runs | S {ja} | S {jb} | {jb} - {ja} [95% CI] | p |", "|---|---|---|---|---|---|"]
        cmp_rows = []
        for k in A.LABELS:
            jj = pd.concat([pa[k].rename("a"), pb[k].rename("b")], axis=1, join="inner").dropna()
            d = jj.b - jj.a
            A.rng = np.random.default_rng(A.SEED)
            lo, hi = A.cluster_boot_mean(d.values, jj.index.get_level_values("task"))
            pv = A.signflip_p(d.values)
            L.append(f"| {k} | {len(d)} | {jj.a.mean():+.3f} | {jj.b.mean():+.3f} | {d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}] | "
                     f"{pv:.2g} |")
            cmp_rows.append(dict(label=k, n_runs=len(d), **{f"S_{ja}": jj.a.mean(), f"S_{jb}": jj.b.mean()},
                                 diff=d.mean(), ci_lo=lo, ci_hi=hi, p=pv))
        pd.DataFrame(cmp_rows).to_csv(os.path.join(RES, "single_judges_compare.csv"), index=False, float_format="%.6g")
        open(os.path.join(RES, "single_summary.md"), "w").write("\n".join(L) + "\n")
        print("\n".join(L))
