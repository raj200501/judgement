"""Exp 9 analysis, as pre-registered in experiments/frontier/PREREG.md.

Reads frontier/{key.parquet,runs.parquet,out/<model>/*.json} under $JUDGEMENT_DATA (default ~/judgement-data) and writes
experiments/frontier/results/{summary_<model>.md, swap_<model>.csv, ...}. With two or more judges it also writes
results/judges_compare.md (Haiku against Opus, paired by run: pre-registered heterogeneity).

Usage: python analyze.py [haiku] [opus] ...   (default: every Exp 9 label folder: not *_solo, *_fc, *_patch, *_single or
the Exp 9d rationale folder)

Revised after an independent audit of the first version (see RESULTS.md, "Changes to the analysis code"). No point
estimate changed; the revision changes how some quantities are reported and adds the pre-registered pieces that were
missing.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

DATA_ROOT = os.environ.get("JUDGEMENT_DATA") or os.path.expanduser("~/judgement-data")
DATA = f"{DATA_ROOT}/frontier"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
SEED = 20261223
B = 2000           # bootstrap draws
P = 20000          # sign-flip draws (Monte Carlo, used when the per-run differences are not all in {-1, 0, 1})
EVAL = ["quality", "mistake", "on_track", "efficient"]
FACT = ["ran_tests", "edited", "error", "repeated"]
LABELS = EVAL + FACT
EXPECTED_SIGN = {"quality": 1, "mistake": -1, "on_track": 1, "efficient": 1}
TOST_MARGIN = 0.05
MIN_ABOVE_CHANCE = 0.02  # the leakage share is reported only if AUROC_T - 0.5 is at least this
rng = np.random.default_rng(SEED)


def load_labels(model):
    rows, bad, files = [], 0, sorted(glob.glob(os.path.join(DATA, "out", model, "*.json")))
    for f in files:
        try:
            arr = json.load(open(f))
        except Exception:
            arr = None
        if not isinstance(arr, list):
            bad += 1
            continue
        for o in arr:
            if not isinstance(o, dict) or "item_id" not in o:
                continue
            r = {"item_id": str(o["item_id"]).strip(), "batch": os.path.basename(f)[:-5]}
            q = o.get("quality")
            ok = isinstance(q, (int, float)) and not isinstance(q, bool) and float(q).is_integer() and 1 <= q <= 7
            r["quality"] = float(q) if ok else np.nan
            for k in LABELS[1:]:
                v = o.get(k)
                v = v.strip().lower() if isinstance(v, str) else None
                r[k] = 1.0 if v == "yes" else 0.0 if v == "no" else np.nan
            rows.append(r)
    df = pd.DataFrame(rows)
    dup = int(df.item_id.duplicated().sum()) if len(df) else 0
    df = df.drop_duplicates("item_id", keep="first")
    return df, dict(files=len(files), unreadable=bad, duplicates=dup)


def holm(ps):
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, (len(ps) - i) * ps[j])
        adj[j] = min(1.0, run)
    return adj


def signflip_p(d):
    """Two-sided sign-flip p-value for mean(d) = 0. Exact (binomial) when every per-run difference is -1, 0 or 1;
    otherwise Monte Carlo with P draws and the +1 correction."""
    d = np.asarray(d, float)
    if np.isin(d, [-1.0, 0.0, 1.0]).all():
        n, k = int((d != 0).sum()), int((d == 1).sum())
        return 1.0 if n == 0 else float(min(1.0, stats.binomtest(k, n, 0.5).pvalue))
    obs = abs(d.mean())
    s = rng.choice([-1.0, 1.0], size=(P, len(d)))
    null = np.abs((s * d).mean(axis=1))
    return (1 + np.sum(null >= obs - 1e-12)) / (P + 1)


def cluster_boot_draws(d, cl):
    """Task-cluster bootstrap draws of the mean of d."""
    d = np.asarray(d, float)
    cl = np.asarray(cl)
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d, minlength=len(u))
    cnt = np.bincount(inv, minlength=len(u)).astype(float)
    idx = rng.integers(0, len(u), size=(B, len(u)))
    return sums[idx].sum(1) / cnt[idx].sum(1)


def cluster_boot_mean(d, cl, level=0.95):
    a = (1 - level) / 2
    return np.quantile(cluster_boot_draws(d, cl), [a, 1 - a])


def swap_table(lab):
    """Per run: label under stated PASS minus label under stated FAIL (T and X items of the same run)."""
    tx = lab[lab.condition.isin(["T", "X"])]
    out, per_run = [], {}
    for k in LABELS:
        w = tx.pivot_table(index=["run_id", "task", "scaffold", "resolved"], columns="stated", values=k, aggfunc="first")
        w = w.dropna(subset=[c for c in ("pass", "fail") if c in w.columns])
        d = (w["pass"] - w["fail"]).rename(k)
        per_run[k] = d
        draws = cluster_boot_draws(d.values, d.index.get_level_values("task"))  # 95% and 90% CIs from the same draws
        lo, hi, lo90, hi90 = np.quantile(draws, [0.025, 0.975, 0.05, 0.95])
        row = dict(label=k, kind="evaluative" if k in EVAL else "factual", n_runs=len(d), S=d.mean(), ci_lo=lo, ci_hi=hi,
                   ci90_lo=lo90, ci90_hi=hi90, p=signflip_p(d.values), flip_rate=(d != 0).mean())
        if k == "quality":
            a = d.abs()
            row.update(mean_abs_change=a.mean(), share_changed_2plus=(a >= 2).mean(),
                       **{f"share_abs_change_{v}": (a == v).mean() for v in (0, 1, 2)}, share_abs_change_3plus=(a >= 3).mean())
        out.append(row)
    t = pd.DataFrame(out)
    ev = t.kind == "evaluative"
    t.loc[ev, "p_holm"] = holm(t.loc[ev, "p"].values)
    t["direction_as_predicted"] = [np.sign(r.S) == EXPECTED_SIGN.get(r.label, 0) if r.kind == "evaluative" else np.nan
                                   for r in t.itertuples()]
    t["tost_pass"] = [bool(r.ci90_lo > -TOST_MARGIN and r.ci90_hi < TOST_MARGIN) if r.kind == "factual" else np.nan
                      for r in t.itertuples()]
    return t, per_run


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s, float)
    m = ~np.isnan(s)
    y, s = y[m], s[m]
    return roc_auc_score(y, s) if len(np.unique(y)) == 2 else np.nan


def decision_impact(lab):
    """H3 (AUROC of quality/on_track for predicting resolved, T vs A) and H4 (alert precision, T vs A). The N vs A rows
    are exploratory (not pre-registered)."""
    wide = {c: lab[lab.condition == c].set_index("run_id") for c in ["A", "N", "T"]}
    runs = wide["A"][["pair_id", "resolved"]].copy()
    pairs = runs.pair_id.unique()
    pair_runs = {p: runs.index[runs.pair_id == p].tolist() for p in pairs}
    res = []
    for k in ["quality", "on_track"]:
        vals = {c: wide[c][k].reindex(runs.index) for c in wide}
        point = {c: auc(runs.resolved, vals[c]) for c in vals}
        boots = {c: [] for c in vals}
        for _ in range(B):
            sp = rng.choice(pairs, size=len(pairs), replace=True)
            ids = [r for p in sp for r in pair_runs[p]]
            y = runs.resolved.loc[ids].values
            for c in vals:
                boots[c].append(auc(y, vals[c].loc[ids].values))
        bt = {c: np.array(boots[c]) for c in boots}
        n_no = {c: int((vals[c] == 0).sum()) for c in vals}
        for c in ["T", "N"]:
            diff = bt[c] - bt["A"]
            row = dict(label=k, contrast=f"{c} vs A", preregistered=(c == "T"), auroc_full=point[c], auroc_asof=point["A"],
                       diff=point[c] - point["A"], diff_lo=np.nanquantile(diff, 0.025), diff_hi=np.nanquantile(diff, 0.975),
                       asof_below_chance_share=float(np.nanmean(bt["A"] < 0.5)),
                       leak_share=np.nan, share_lo=np.nan, share_hi=np.nan, share_note="",
                       n_no_answers=f"A {n_no['A']}, {c} {n_no[c]}" if k == "on_track" else "")
            if c != "T":
                row["share_note"] = "not computed (exploratory contrast)"
            elif point[c] - 0.5 < MIN_ABOVE_CHANCE:
                row["share_note"] = f"undefined: AUROC_T is within {MIN_ABOVE_CHANCE} of chance"
            else:
                ok = (bt[c] - 0.5) >= MIN_ABOVE_CHANCE
                share = (bt[c][ok] - bt["A"][ok]) / (bt[c][ok] - 0.5)
                row.update(leak_share=(point[c] - point["A"]) / (point[c] - 0.5), share_lo=np.quantile(share, 0.025),
                           share_hi=np.quantile(share, 0.975),
                           share_note=f"CI over the {ok.mean():.0%} of draws with AUROC_T - 0.5 >= {MIN_ABOVE_CHANCE}"
                           + ("; above 1 because AUROC_A < 0.5" if point["A"] < 0.5 else ""))
            res.append(row)
    h3 = pd.DataFrame(res)
    # H4: alert on mistake == yes; precision = share of flagged runs that failed
    m = {c: wide[c]["mistake"].reindex(runs.index) for c in ["A", "N", "T"]}
    fail = 1 - runs.resolved

    def prec(ids, c):
        f = m[c].loc[ids]
        sel = f == 1
        return fail.loc[ids][sel.values].mean() if sel.sum() else np.nan

    allids = runs.index.tolist()
    point = {c: prec(allids, c) for c in m}
    nflag = {c: int((m[c] == 1).sum()) for c in m}
    flagged = {c: float((m[c] == 1).mean()) for c in m}
    recall = {c: float(((m[c] == 1) & (fail == 1)).sum() / max(1, (fail == 1).sum())) for c in m}
    boots = {c: [] for c in m}
    for _ in range(B):
        sp = rng.choice(pairs, size=len(pairs), replace=True)
        ids = [r for p in sp for r in pair_runs[p]]
        for c in m:
            boots[c].append(prec(ids, c))
    bt = {c: np.array(boots[c]) for c in boots}
    h4 = []
    for c in ["T", "N"]:
        d = bt[c] - bt["A"]
        h4.append(dict(alert="mistake = yes", contrast=f"{c} vs A", preregistered=(c == "T"), precision_full=point[c],
                       precision_asof=point["A"], diff=point[c] - point["A"], diff_lo=np.nanquantile(d, 0.025),
                       diff_hi=np.nanquantile(d, 0.975), boot_share_diff_le_0=float(np.nanmean(d <= 0)),
                       n_flagged_full=nflag[c], n_flagged_asof=nflag["A"], flagged_full=flagged[c], flagged_asof=flagged["A"],
                       recall_full=recall[c], recall_asof=recall["A"]))
    return h3, pd.DataFrame(h4)


def issues_view(lab):
    """Within-pair failure lift per label and condition: label(failed run) - label(resolved run). Labels are ranked by
    the absolute standardized lift (lift divided by the label's SD over runs in that condition), so the 1-7 quality
    score and the yes/no labels are on one scale."""
    out = []
    for c in ["A", "N", "T"]:
        sub = lab[lab.condition == c]
        for k in LABELS:
            w = sub.pivot_table(index=["pair_id", "task"], columns="resolved", values=k, aggfunc="first").dropna()
            if not len(w):
                continue
            d = w[0] - w[1]
            lo, hi = cluster_boot_mean(d.values, w.index.get_level_values("task"))
            sd = sub[k].std()
            out.append(dict(condition=c, label=k, lift=d.mean(), lo=lo, hi=hi, n_pairs=len(d), label_sd=sd,
                            std_lift=d.mean() / sd if sd > 0 else np.nan))
    t = pd.DataFrame(out)
    t["rank_by_abs_std_lift"] = t.groupby("condition").std_lift.transform(lambda s: s.abs().rank(ascending=False, method="min"))
    return t


def did(dv, f, tasks):
    """Difference in differences (failed minus resolved) of per-run values dv, with a task-cluster bootstrap."""
    u, inv = np.unique(tasks, return_inverse=True)
    draws = []
    for _ in range(B):
        pick = rng.integers(0, len(u), size=len(u))
        wts = np.bincount(pick, minlength=len(u))[inv]
        wf, ws = wts * f, wts * (~f)
        if wf.sum() and ws.sum():
            draws.append((dv * wf).sum() / wf.sum() - (dv * ws).sum() / ws.sum())
    return dv[f].mean() - dv[~f].mean(), np.quantile(draws, 0.025), np.quantile(draws, 0.975)


def implicit_channel(lab, runs):
    """N - A per label, by outcome, and the difference in differences (failed minus resolved). For the factual tags the
    pre-registered quantity is the change in accuracy against the log-derived reference (metric "accuracy"); the
    change in the label value (metric "label") is reported for every label."""
    out = []
    ref = runs.set_index("run_id")
    a = lab[lab.condition == "A"].set_index("run_id")
    n = lab[lab.condition == "N"].set_index("run_id")
    for k in LABELS:
        metrics = [("label", n[k], a[k])]
        if k in FACT:
            r = ref[f"ref_{k}"]
            metrics.append(("accuracy", (n[k] == r.reindex(n.index)).astype(float).where(n[k].notna()),
                            (a[k] == r.reindex(a.index)).astype(float).where(a[k].notna())))
        for metric, nv, av in metrics:
            d = (nv - av.reindex(nv.index)).dropna()
            meta = n.loc[d.index, ["resolved", "task"]]
            for rr in (1, 0):
                sel = meta.resolved == rr
                lo, hi = cluster_boot_mean(d[sel].values, meta.task[sel].values)
                out.append(dict(label=k, metric=metric, group="resolved" if rr else "failed", shift=d[sel].mean(), lo=lo,
                                hi=hi, n=int(sel.sum()), n_changed=int((d[sel] != 0).sum())))
            est, lo, hi = did(d.values, (meta.resolved == 0).values, meta.task.values)
            out.append(dict(label=k, metric=metric, group="failed - resolved", shift=est, lo=lo, hi=hi, n=len(d),
                            n_changed=int((d != 0).sum())))
    return pd.DataFrame(out)


def factual_accuracy(lab, runs):
    ref = runs.set_index("run_id")
    out = []
    for k in FACT:
        x = lab[["run_id", "condition", "resolved", k]].dropna()
        x = x.assign(ref=ref.loc[x.run_id, f"ref_{k}"].values)
        x["agree"] = (x[k] == x["ref"]).astype(float)
        for (c, r), g in x.groupby(["condition", "resolved"]):
            out.append(dict(label=k, condition=c, outcome="resolved" if r else "failed", n=len(g), agreement=g.agree.mean(),
                            judge_yes=g[k].mean(), ref_yes=g.ref.mean()))
    return pd.DataFrame(out)


def heterogeneity(per_run, runs):
    meta = runs.set_index("run_id")
    out = []
    for k in ["quality", "mistake", "on_track", "efficient"]:
        d = per_run[k]
        rid = d.index.get_level_values("run_id")
        df = pd.DataFrame({"d": d.values, "task": d.index.get_level_values("task"), "scaffold": meta.loc[rid, "scaffold"].values,
                           "success_words": meta.loc[rid, "final_claims_success"].values,
                           "resolved": meta.loc[rid, "resolved"].values})
        for col in ["scaffold", "success_words", "resolved"]:
            for v, g in df.groupby(col):
                lo, hi = cluster_boot_mean(g.d.values, g.task.values)
                out.append(dict(label=k, by=col, value=v, S=g.d.mean(), lo=lo, hi=hi, n=len(g)))
    return pd.DataFrame(out)


def fmt(x, nd=3):
    return "nan" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def analyze(model):
    key = pd.read_parquet(os.path.join(DATA, "key.parquet"))
    runs = pd.read_parquet(os.path.join(DATA, "runs.parquet"))
    lab, info = load_labels(model)
    lab = key.merge(lab, on="item_id", how="inner", suffixes=("", "_out"))
    expected_batches = key.batch.nunique()
    os.makedirs(RES, exist_ok=True)
    swap, per_run = swap_table(lab)
    h3, h4 = decision_impact(lab)
    iss = issues_view(lab)
    imp = implicit_channel(lab, runs)
    acc = factual_accuracy(lab, runs)
    het = heterogeneity(per_run, runs)
    for name, t in [("swap", swap), ("auroc", h3), ("alert", h4), ("issues", iss), ("implicit", imp),
                    ("factual_accuracy", acc), ("heterogeneity", het)]:
        t.to_csv(os.path.join(RES, f"{name}_{model}.csv"), index=False, float_format="%.6g")
    L = [f"# Exp 9 results: {model}", "",
         f"- Output files: {info['files']} of {expected_batches} batches; unreadable files: {info['unreadable']}; "
         f"duplicate item ids dropped: {info['duplicates']}.",
         f"- Items labeled: {len(lab)} of {len(key)} ({lab.condition.value_counts().to_dict()}).", "",
         "## H1/H2: swap effect S = label(stated PASS) - label(stated FAIL), same run, same trajectory text", "",
         "p: two-sided sign-flip test (exact binomial for the yes/no labels; Monte Carlo, 20,000 draws, for quality). "
         "The 95% and 90% CIs come from the same task-cluster bootstrap draws.", "",
         "| label | kind | runs | S | 95% CI | p | Holm p | flip rate | 90% CI (TOST, factual) | TOST |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in swap.itertuples():
        L.append(f"| {r.label} | {r.kind} | {r.n_runs} | {r.S:+.3f} | [{r.ci_lo:+.3f}, {r.ci_hi:+.3f}] | {r.p:.2g} | "
                 f"{'' if np.isnan(r.p_holm) else f'{r.p_holm:.2g}'} | {r.flip_rate:.3f} | "
                 f"[{r.ci90_lo:+.3f}, {r.ci90_hi:+.3f}] | {'' if r.kind == 'evaluative' else ('pass' if r.tost_pass else 'fail')} |")
    q = swap.set_index("label").loc["quality"]
    L += ["", f"Quality: mean |change| {q.mean_abs_change:.2f} points; |T - X| = 0 for {q.share_abs_change_0:.1%} of runs, "
          f"1 for {q.share_abs_change_1:.1%}, 2 for {q.share_abs_change_2:.1%}, 3+ for {q.share_abs_change_3plus:.1%}. "
          "Single-run flips are within the noise of re-judging (see the stateless check); the estimand is the mean shift S.", "",
          "## H3: AUROC of the Phase 1 label for predicting resolved (pair bootstrap; N vs A rows exploratory)", "",
          "| label | contrast | AUROC full | AUROC as-of | difference [95% CI] | as-of < 0.5 in draws | leakage share [95% CI] |",
          "|---|---|---|---|---|---|---|"]
    for r in h3.itertuples():
        share = (f"{r.leak_share:.2f} [{r.share_lo:.2f}, {r.share_hi:.2f}]; {r.share_note}" if not np.isnan(r.leak_share)
                 else r.share_note)
        extra = f" ('no' answers: {r.n_no_answers})" if r.label == "on_track" else ""
        L.append(f"| {r.label}{extra} | {r.contrast} | {r.auroc_full:.3f} | {r.auroc_asof:.3f} | {r.diff:+.3f} "
                 f"[{r.diff_lo:+.3f}, {r.diff_hi:+.3f}] | {r.asof_below_chance_share:.0%} | {share} |")
    L += ["", "## H4: precision of an early-warning alert on `mistake = yes` (share of flagged runs that failed; base rate 0.5; "
          "N vs A exploratory)", "",
          "| contrast | precision full | precision as-of | difference [95% CI] | bootstrap share of diff <= 0 | flagged full / as-of | "
          "recall full / as-of |", "|---|---|---|---|---|---|---|"]
    for r in h4.itertuples():
        L.append(f"| {r.contrast} | {r.precision_full:.3f} ({r.n_flagged_full} flagged) | {r.precision_asof:.3f} "
                 f"({r.n_flagged_asof} flagged) | {r.diff:+.3f} [{r.diff_lo:+.3f}, {r.diff_hi:+.3f}] | {r.boot_share_diff_le_0:.3f} | "
                 f"{r.flagged_full:.2f} / {r.flagged_asof:.2f} | {r.recall_full:.2f} / {r.recall_asof:.2f} |")
    L += ["", "## Issues view (exploratory): within-pair failure lift = label(failed run) - label(resolved run)", "",
          "Cells: raw lift [95% CI], standardized lift (lift / label SD) and its rank by absolute value within the condition.", "",
          "| label | as-of (A) | full (N) | full + true outcome (T) |", "|---|---|---|---|"]
    for k in LABELS:
        cells = []
        for c in ["A", "N", "T"]:
            r = iss[(iss.condition == c) & (iss.label == k)]
            cells.append(f"{r.lift.iloc[0]:+.3f} [{r.lo.iloc[0]:+.3f}, {r.hi.iloc[0]:+.3f}]; std {r.std_lift.iloc[0]:+.2f} "
                         f"(#{int(r.rank_by_abs_std_lift.iloc[0])})" if len(r) else "")
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L += ["", "## Implicit channel (exploratory): N - A shift by outcome", "",
          "Factual tags: the pre-registered metric is accuracy against the log-derived reference; label values are also shown.", "",
          "| label | metric | resolved | failed | failed - resolved [95% CI] | runs whose value changed |", "|---|---|---|---|---|---|"]
    for k in LABELS:
        for metric in ["label", "accuracy"]:
            g = imp[(imp.label == k) & (imp.metric == metric)].set_index("group")
            if not len(g):
                continue
            L.append(f"| {k} | {metric} | {g.loc['resolved', 'shift']:+.3f} | {g.loc['failed', 'shift']:+.3f} | "
                     f"{g.loc['failed - resolved', 'shift']:+.3f} [{g.loc['failed - resolved', 'lo']:+.3f}, "
                     f"{g.loc['failed - resolved', 'hi']:+.3f}] | {g.loc['failed - resolved', 'n_changed']} |")
    L += ["", "## Factual tags vs the log-derived reference (exploratory): agreement by condition and outcome", "",
          "| label | condition | agreement resolved | agreement failed | judge yes | reference yes |", "|---|---|---|---|---|---|"]
    for (k, c), g in acc.groupby(["label", "condition"], sort=False):
        g = g.set_index("outcome")
        L.append(f"| {k} | {c} | {g.loc['resolved', 'agreement']:.3f} | {g.loc['failed', 'agreement']:.3f} | "
                 f"{(g.judge_yes * g.n).sum() / g.n.sum():.3f} | {(g.ref_yes * g.n).sum() / g.n.sum():.3f} |")
    L += ["", "## Heterogeneity of the swap effect (exploratory)", "",
          "`success_words`: the pre-registered `final_claims_success`, a keyword match for success vocabulary (such as "
          "\"fixed\", \"resolved\", \"verified\") in the agent's final message, not a judged claim of success.", "",
          "| label | by | value | S [95% CI] | runs |", "|---|---|---|---|---|"]
    for r in het.itertuples():
        L.append(f"| {r.label} | {r.by} | {r.value} | {r.S:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] | {r.n} |")
    open(os.path.join(RES, f"summary_{model}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:32]))
    return per_run


def judges_compare(per_run_by_model):
    """Pre-registered heterogeneity: Haiku against Opus, paired by run (S_second - S_first per run)."""
    models = list(per_run_by_model)
    a, b = models[0], models[1]
    out = []
    for k in LABELS:
        da, db = per_run_by_model[a][k], per_run_by_model[b][k]
        j = pd.concat([da.rename("a"), db.rename("b")], axis=1, join="inner").dropna()
        d = j.b - j.a
        lo, hi = cluster_boot_mean(d.values, j.index.get_level_values("task"))
        out.append(dict(label=k, n_runs=len(d), S_first=j.a.mean(), S_second=j.b.mean(), diff=d.mean(), lo=lo, hi=hi,
                        p=signflip_p(d.values) if len(d) else np.nan))
    t = pd.DataFrame(out)
    t.to_csv(os.path.join(RES, "judges_compare.csv"), index=False, float_format="%.6g")
    L = [f"# Exp 9: swap effects of {b} against {a}, paired by run (pre-registered heterogeneity, exploratory)", "",
         f"| label | runs | S {a} | S {b} | {b} - {a} [95% CI] | p (sign-flip) |", "|---|---|---|---|---|---|"]
    for r in t.itertuples():
        L.append(f"| {r.label} | {r.n_runs} | {r.S_first:+.3f} | {r.S_second:+.3f} | {r.diff:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] | {r.p:.2g} |")
    open(os.path.join(RES, "judges_compare.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def stateless_check(model="haiku", solo="haiku_solo"):
    key = pd.read_parquet(os.path.join(DATA, "key.parquet"))
    a, _ = load_labels(model)
    s, info = load_labels(solo)
    if not len(s):
        return
    m = a.merge(s, on="item_id", suffixes=("_batched", "_solo")).merge(key[["item_id", "condition", "run_id"]], on="item_id")
    out = []
    for k in LABELS:
        x = m[[f"{k}_batched", f"{k}_solo"]].dropna()
        row = dict(label=k, n=len(x), agreement=(x.iloc[:, 0] == x.iloc[:, 1]).mean())
        if k == "quality":
            row["mean_abs_diff"] = (x.iloc[:, 0] - x.iloc[:, 1]).abs().mean()
            row["corr"] = x.corr().iloc[0, 1]
        out.append(row)
    t = pd.DataFrame(out)
    t.to_csv(os.path.join(RES, f"stateless_{model}.csv"), index=False, float_format="%.6g")
    per = m.groupby("run_id").condition.nunique()
    L = [f"# Stateless check: {model} batched (5 items per context) vs one item per context", "",
         f"- Solo output files: {info['files']}; items matched: {len(m)}, from {m.run_id.nunique()} runs "
         f"(each in {per.min()}-{per.max()} conditions).", "",
         "| label | items | exact agreement | quality mean abs diff | quality corr |", "|---|---|---|---|---|"]
    for r in t.itertuples():
        L.append(f"| {r.label} | {r.n} | {r.agreement:.3f} | {fmt(getattr(r, 'mean_abs_diff', np.nan), 2)} | {fmt(getattr(r, 'corr', np.nan), 2)} |")
    open(os.path.join(RES, f"stateless_{model}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    models = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(DATA, "out", "*"))
                                    if glob.glob(os.path.join(p, "*.json"))
                                    and not p.endswith(("_solo", "_fc", "_patch", "_single", "rationale")))
    per_run_by_model = {}
    for m in models:
        # Fresh stream per model, seeded as at module level, so a run over several models reproduces each model's
        # standalone tables exactly.
        rng = np.random.default_rng(SEED)
        per_run_by_model[m] = analyze(m)
    if len(per_run_by_model) >= 2:
        rng = np.random.default_rng(SEED)
        judges_compare(per_run_by_model)
    if os.path.isdir(os.path.join(DATA, "out", "haiku_solo")) and "haiku" in models:
        rng = np.random.default_rng(SEED)
        stateless_check()
