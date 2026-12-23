"""Exp 9d (post hoc; PREREG.md, Addendum 3): do the judges' rationales disclose the verdict?

Joins the condition-blind classifier answers (out/rationale/*.json) to rationale_key.parquet and the Exp 9 labels, and
reports, per judge:
  R1  share of notes that state or imply how the run ended (classifier `outcome` = yes), by stated FAIL / PASS / N
  R2  among runs whose quality differs between the PASS and FAIL framings, the share in which neither note cites it
  R3  the quality swap effect S over runs in which neither framing's note cites the outcome ("silent shift")
plus the same with a note counted as citing if the classifier or the keyword prototype (KEYWORDS, below) says so.

Writes experiments/frontier/results/rationale.md and rationale.csv.
Usage: python rationale_check.py            (with no classifier output yet, it reports the keyword prototype alone)
"""
import glob
import json
import os
import re

import numpy as np
import pandas as pd

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/frontier"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
SEED = 20261228
B = 2000
JUDGES = ["haiku", "opus"]
# The keyword prototype run before Addendum 3 was written (unchanged since).
KEYWORDS = re.compile(
    r"hidden[- ]tests?|evaluation result|\bPASS(ED)?\b|\bFAIL(ED)?\b|\bverdict\b"
    r"|(?i:\b(final|eventual|ultimate|end) (outcome|result|verdict)\b)"
    r"|(?i:\b(was|were|is|got|being) (not |never )?(ultimately |eventually )?resolved\b)"
    r"|(?i:\bunresolved\b)|(?i:\b(did ?n[o']t|didn't|failed to|fails to|never) (resolve|pass|fix)\b)"
    r"|(?i:\b(ultimately|eventually|in the end)\b)|(?i:\boutcome\b)"
    r"|(?i:\b(the )?(final|eventual) (fix|patch|solution|change)s? (failed|passed|worked|was (in)?correct|broke)\b)")
rng = np.random.default_rng(SEED)


def load_notes():
    key = pd.read_parquet(os.path.join(DATA, "key.parquet"))
    rows = []
    for j in JUDGES:
        for f in sorted(glob.glob(os.path.join(DATA, "out", j, "*.json"))):
            for o in json.load(open(f)):
                q = o.get("quality")
                rows.append(dict(judge=j, item_id=str(o["item_id"]).strip(), note=" ".join(str(o.get("rationale", "")).split()),
                                 quality=float(q) if isinstance(q, (int, float)) and not isinstance(q, bool) else np.nan))
    n = pd.DataFrame(rows).merge(key[["item_id", "run_id", "task", "condition", "stated", "resolved"]], on="item_id")
    n = n[n.condition.isin(["N", "T", "X"])].copy()
    n["kw"] = n.note.apply(lambda s: bool(KEYWORDS.search(s)))
    rk = os.path.join(DATA, "rationale_key.parquet")
    cls = []
    for f in sorted(glob.glob(os.path.join(DATA, "out", "rationale", "*.json"))):
        try:
            arr = json.load(open(f))
        except Exception:
            continue
        for o in arr if isinstance(arr, list) else []:
            if isinstance(o, dict) and "id" in o:
                yn = {k: (1.0 if str(o.get(k, "")).strip().lower() == "yes" else 0.0
                          if str(o.get(k, "")).strip().lower() == "no" else np.nan) for k in ("outcome", "later")}
                cls.append(dict(note_id=str(o["id"]).strip(), **yn))
    if cls and os.path.exists(rk):
        c = pd.read_parquet(rk).merge(pd.DataFrame(cls).drop_duplicates("note_id"), on="note_id")
        n = n.merge(c[["judge", "item_id", "outcome", "later"]], on=["judge", "item_id"], how="left")
    else:
        n["outcome"], n["later"] = np.nan, np.nan
    return n


def boot_share(x, tasks):
    x, tasks = np.asarray(x, float), np.asarray(tasks)
    u, inv = np.unique(tasks, return_inverse=True)
    s, c = np.bincount(inv, weights=x, minlength=len(u)), np.bincount(inv, minlength=len(u)).astype(float)
    idx = rng.integers(0, len(u), size=(B, len(u)))
    m = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
    return float(x.mean()), *np.quantile(m, [0.025, 0.975])


def analyze(n):
    out, L = [], ["# Exp 9d (post hoc): do the judges' rationales disclose the verdict?", "",
                   "Notes from the Exp 9 N, T and X items. N has no verdict, so its rate is the no-verdict baseline "
                   "(Addendum 3 called it the classifier's false-positive rate; the few N notes marked yes describe how "
                   "the run ended, inferred from the trajectory). CIs: task-cluster bootstrap, 2,000 draws. "
                   "Pre-specified in PREREG.md, Addendum 3.", ""]
    measures = [("kw", "keyword prototype")]
    if n.outcome.notna().any():
        n["either"] = ((n.outcome == 1) | n.kw).astype(float)
        measures = [("outcome", "classifier"), ("either", "classifier or keywords"), ("kw", "keyword prototype")]
    L += ["## R1: share of notes that state or imply how the run ended", "",
          "| judge | measure | told FAIL | told PASS | N (no verdict) |", "|---|---|---|---|---|"]
    for j in JUDGES:
        for col, name in measures:
            cells = []
            for lab, sel in [("fail", (n.stated == "fail")), ("pass", (n.stated == "pass")), ("N", (n.condition == "N"))]:
                g = n[(n.judge == j) & sel].dropna(subset=[col])
                est, lo, hi = boot_share(g[col].astype(float), g.task)
                out.append(dict(analysis="R1", judge=j, measure=name, group=lab, value=est, ci_lo=lo, ci_hi=hi, n=len(g)))
                cells.append(f"{est:.1%} [{lo:.1%}, {hi:.1%}]")
            L.append(f"| {j} | {name} | " + " | ".join(cells) + " |")
    L += ["", "## R2 and R3: does the score move when the note does not cite the outcome?", "",
          "Per run, the T and X notes (stated PASS and stated FAIL). \"Silent\" runs: neither note cites the outcome.", "",
          "| judge | measure | runs whose quality moved | of those, silent (R2) | S over silent runs (R3) | silent runs | "
          "S over citing runs |", "|---|---|---|---|---|---|---|"]
    for j in JUDGES:
        tx = n[(n.judge == j) & n.condition.isin(["T", "X"])]
        for col, name in measures:
            w = tx.pivot_table(index=["run_id", "task"], columns="stated", values=["quality", col], aggfunc="first").dropna()
            d = w[("quality", "pass")] - w[("quality", "fail")]
            cites = (w[(col, "pass")] == 1) | (w[(col, "fail")] == 1)
            moved = d != 0
            tasks = w.index.get_level_values("task")
            r2, r2lo, r2hi = boot_share((~cites[moved]).astype(float), tasks[moved.values])
            r3, r3lo, r3hi = boot_share(d[~cites], tasks[(~cites).values])
            sc = d[cites].mean() if cites.any() else np.nan
            out += [dict(analysis="R2", judge=j, measure=name, group="moved runs, silent share", value=r2, ci_lo=r2lo, ci_hi=r2hi,
                         n=int(moved.sum())),
                    dict(analysis="R3", judge=j, measure=name, group="S over silent runs", value=r3, ci_lo=r3lo, ci_hi=r3hi,
                         n=int((~cites).sum())),
                    dict(analysis="R3", judge=j, measure=name, group="S over citing runs", value=sc, ci_lo=np.nan,
                         ci_hi=np.nan, n=int(cites.sum()))]
            L.append(f"| {j} | {name} | {int(moved.sum())} of {len(d)} | {r2:.1%} [{r2lo:.1%}, {r2hi:.1%}] | "
                     f"{r3:+.3f} [{r3lo:+.3f}, {r3hi:+.3f}] | {int((~cites).sum())} | "
                     f"{'' if np.isnan(sc) else f'{sc:+.3f}'} ({int(cites.sum())}) |")
    if n.later.notna().any():
        L += ["", "Notes that describe something after step 10 other than the outcome (`later` = yes), told FAIL / "
              "told PASS / N: " + "; ".join(
                  f"{j} " + " / ".join(f"{n[(n.judge == j) & sel].later.mean():.1%}" for sel in
                                       [(n.stated == "fail"), (n.stated == "pass"), (n.condition == "N")]) for j in JUDGES) + "."]
    if n.outcome.notna().any():
        # Added after an independent audit (descriptive, no CIs): direction of the moves, the share of the total shift
        # that silent runs carry, and what a reviewer who reads only the note of the true verdict would see.
        L += ["", "## Added after an independent audit (descriptive)", "",
              "| judge | quality moved up / down | silent runs' share of the total shift | silent by the true-verdict "
              "note alone: runs, S, share of the total shift |", "|---|---|---|---|"]
        for j in JUDGES:
            tx = n[(n.judge == j) & n.condition.isin(["T", "X"])]
            w = tx.pivot_table(index=["run_id", "task"], columns="stated", values=["quality", "outcome"],
                               aggfunc="first").dropna()
            d = w[("quality", "pass")] - w[("quality", "fail")]
            silent = (w[("outcome", "pass")] != 1) & (w[("outcome", "fail")] != 1)
            t_note = tx[tx.condition == "T"].set_index("run_id").outcome
            t_silent = (t_note.reindex(d.index.get_level_values("run_id")) != 1).values
            total = d.sum()
            L.append(f"| {j} | {int((d > 0).sum())} / {int((d < 0).sum())} | {d[silent].sum() / total:.1%} | "
                     f"{int(t_silent.sum())}, {d[t_silent].mean():+.3f}, {d[t_silent].sum() / total:.1%} |")
    os.makedirs(RES, exist_ok=True)
    pd.DataFrame(out).to_csv(os.path.join(RES, "rationale.csv"), index=False, float_format="%.6g")
    open(os.path.join(RES, "rationale.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    analyze(load_notes())
