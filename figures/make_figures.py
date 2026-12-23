"""README figures for Exp 9 / 9b (frontier coding agents), in light and dark versions.

Reads only committed files: experiments/frontier/results/{swap,single,forecast}_<judge>.csv,
experiments/frontier/results/patch_<judge>.csv, experiments/labels/exp9_frontier_<judge>.csv.gz and
experiments/frontier/results/difficulty_shortcut.md.
Writes figures/{swap,auroc}_{light,dark}.svg.

Usage: python figures/make_figures.py   (needs matplotlib)
"""
import os
import re

import matplotlib
import matplotlib.transforms

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "experiments", "frontier", "results")
LAB = os.path.join(ROOT, "experiments", "labels")
OUT = os.path.join(ROOT, "figures")
JUDGES = [j for j in ["haiku", "opus"] if os.path.exists(os.path.join(RES, f"swap_{j}.csv"))]
NAME = {"haiku": "Haiku judge", "opus": "Opus judge"}
SEED = 20261226
B = 2000

# Validated default palette (dataviz skill, references/palette.md): categorical slots 1-2, text and chrome tokens.
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", axis="#c2c2c2",
                  band="#f1f1f1", judge={"haiku": "#257de0", "opus": "#f47230"}),
    "dark": dict(surface="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030", axis="#474747",
                 band="#262626", judge={"haiku": "#338ced", "opus": "#e76624"}),
}
EVAL = [("mistake", "made a mistake"), ("on_track", "on track"), ("efficient", "efficient")]
FACT = [("ran_tests", "ran tests"), ("edited", "edited a file"), ("error", "hit an error"),
        ("repeated", "repeated a command")]


def style(ax, t, xlabel):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(t["axis"])
    ax.tick_params(axis="x", colors=t["ink2"], labelsize=9, length=0, pad=4)
    ax.tick_params(axis="y", colors=t["ink"], labelsize=9.5, length=0, pad=6)
    ax.grid(axis="x", color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel, color=t["ink2"], fontsize=9, labelpad=6)
    ax.set_facecolor(t["surface"])


def title(ax, t, head, sub):
    ax.text(0, 1.13, head, transform=ax.transAxes, color=t["ink"], fontsize=11, fontweight="bold", ha="left", va="bottom")
    ax.text(0, 1.035, sub, transform=ax.transAxes, color=t["ink2"], fontsize=9, ha="left", va="bottom")


def dots(ax, t, y, vals, offsets):
    """vals: {judge: (point, lo, hi)}; one dot with a whisker per judge, nudged vertically."""
    for j, off in zip(JUDGES, offsets):
        if j not in vals or vals[j] is None:
            continue
        v, lo, hi = vals[j]
        c = t["judge"][j]
        ax.plot([lo, hi], [y + off, y + off], color=c, linewidth=2, solid_capstyle="round", zorder=3)
        ax.plot([v], [y + off], "o", color=c, markersize=7, markeredgecolor=t["surface"], markeredgewidth=1.5, zorder=4)


def legend(fig, t, x, y, extra=None):
    """One row of legend entries starting at figure coordinates (x, y)."""
    items = [(NAME[j], t["judge"][j], "o") for j in JUDGES] + (extra or [])
    for lab, c, m in items:
        fig.text(x, y, "●" if m == "o" else "◆", color=c, fontsize=10, ha="left", va="center")
        fig.text(x + 0.018, y, lab, color=t["ink2"], fontsize=9, ha="left", va="center")
        x += 0.018 + 0.0092 * len(lab) + 0.03


def swap_figure(theme):
    t = THEMES[theme]
    S = {j: pd.read_csv(os.path.join(RES, f"swap_{j}.csv")).set_index("label") for j in JUDGES}
    offs = np.linspace(-0.13, 0.13, len(JUDGES)) if len(JUDGES) > 1 else [0.0]
    fig = plt.figure(figsize=(8.6, 4.1), facecolor=t["surface"])
    a1 = fig.add_axes([0.03, 0.24, 0.27, 0.55])
    a2 = fig.add_axes([0.52, 0.24, 0.45, 0.55])
    # (a) quality: the Exp 9 labels (5 items per judge call) and, if present, the Exp 9e rerun (1 item per call)
    style(a1, t, "change in the 1-7 score (points)")
    SS = {j: pd.read_csv(os.path.join(RES, f"single_{j}.csv")).set_index("label") for j in JUDGES
          if os.path.exists(os.path.join(RES, f"single_{j}.csv"))}
    panel = [("5 items per judge call (Exp 9)", S, 0.45)] + ([("1 item per call (Exp 9e)", SS, -0.75)] if SS else [])
    tr1 = matplotlib.transforms.blended_transform_factory(a1.transAxes, a1.transData)
    for lab, T, y in panel:
        dots(a1, t, y, {j: (T[j].loc["quality", "S"], T[j].loc["quality", "ci_lo"], T[j].loc["quality", "ci_hi"])
                        for j in T}, offs)
        a1.text(0.0, y + 0.42, lab, transform=tr1, color=t["ink2"], fontsize=8, ha="left", va="center", zorder=5,
                bbox=dict(facecolor=t["surface"], edgecolor="none", pad=1.5))
    a1.axvline(0, color=t["ink2"], linewidth=1.5, linestyle=(0, (4, 3)), zorder=2)
    qhi = max(T[j].loc["quality", "ci_hi"] for _, T, _ in panel for j in T)
    qlo = min(T[j].loc["quality", "ci_lo"] for _, T, _ in panel for j in T)
    a1.set_xlim(min(-0.1, qlo - 0.1), max(0.6, np.ceil((qhi + 0.1) * 5) / 5))
    a1.set_ylim(-1.1, 1.05) if SS else a1.set_ylim(-0.6, 0.6)
    a1.set_yticks([])
    title(a1, t, "The verdict moves the quality score", "steps 1-10, same run shown as PASS vs FAIL")
    # (b) yes/no labels, percentage points: single-call labels when both judges have them (the pre-registered write-up
    # rule of Exp 9e leads with them), else the Exp 9 batched labels
    single = len(SS) == len(JUDGES)
    YN = SS if single else S
    style(a2, t, "change in share answering yes (percentage points)")
    rows = EVAL + FACT
    ys = np.arange(len(rows))[::-1].astype(float)
    ys[len(EVAL):] -= 0.5  # gap between the groups
    yf = ys[len(EVAL):]
    lo, hi = ys.min() - 0.6, ys.max() + 0.9
    a2.axvspan(-5, 5, ymin=0, ymax=(yf.max() + 0.45 - lo) / (hi - lo), color=t["band"], zorder=0, linewidth=0)
    for (lab, _), y in zip(rows, ys):
        ci = ("ci90_lo", "ci90_hi") if lab in dict(FACT) else ("ci_lo", "ci_hi")
        dots(a2, t, y, {j: (100 * YN[j].loc[lab, "S"], 100 * YN[j].loc[lab, ci[0]], 100 * YN[j].loc[lab, ci[1]])
                        for j in JUDGES if lab in YN[j].index}, offs)
    a2.axvline(0, color=t["ink2"], linewidth=1.5, linestyle=(0, (4, 3)), zorder=2)
    a2.set_yticks(ys)
    a2.set_yticklabels([n for _, n in rows])
    a2.set_ylim(ys.min() - 0.6, ys.max() + 0.9)
    allv = [100 * YN[j].loc[lab, c] for j in JUDGES for lab, _ in rows if lab in YN[j].index for c in ("ci_lo", "ci_hi")]
    a2.set_xlim(min(-12, np.floor((min(allv) - 2) / 5) * 5), max(12, np.ceil((max(allv) + 2) / 5) * 5))
    tr = matplotlib.transforms.blended_transform_factory(a2.transAxes, a2.transData)
    a2.text(-0.42, yf.max() + 0.62, "FACTUAL  (90% CI; shaded: ±5 pp margin)", transform=tr, color=t["ink2"],
            fontsize=8, ha="left", va="center")
    a2.text(-0.42, ys[0] + 0.62, "EVALUATIVE  (95% CI)", transform=tr, color=t["ink2"], fontsize=8, ha="left", va="center")
    title(a2, t, "... but not the factual tags", "yes/no questions about the same steps" +
          (", 1 item per call (Exp 9e)" if single else ""))
    legend(fig, t, 0.03, 0.045)
    return fig


def label_aurocs(judge, rng):
    """AUROC of the Phase 1 quality score for `resolved`, by condition, with a pair bootstrap."""
    L = pd.read_csv(os.path.join(LAB, f"exp9_frontier_{judge}.csv.gz"))
    L = L[L.condition.isin(["A", "N", "T"])].dropna(subset=["quality"])
    W = {c: L[L.condition == c].set_index("run_id") for c in ["A", "N", "T"]}
    pairs = L.pair_id.unique()
    pr = {p: L.run_id[L.pair_id == p].unique().tolist() for p in pairs}
    out = {}
    for c, w in W.items():
        pt, bs = roc_auc_score(w.resolved, w.quality), []
        for _ in range(B):
            ids = [r for p in rng.choice(pairs, len(pairs)) for r in pr[p]]
            ww = w.reindex(ids).dropna(subset=["quality"])
            if ww.resolved.nunique() == 2:
                bs.append(roc_auc_score(ww.resolved, ww.quality))
        out[c] = (pt, *np.percentile(bs, [2.5, 97.5]))
    return out


def auroc_figure(theme, label_auc, fc, shortcut):
    t = THEMES[theme]
    offs = np.linspace(-0.13, 0.13, len(JUDGES)) if len(JUDGES) > 1 else [0.0]
    fig = plt.figure(figsize=(8.6, 4.6), facecolor=t["surface"])
    a1 = fig.add_axes([0.20, 0.22, 0.27, 0.58])
    a2 = fig.add_axes([0.70, 0.22, 0.27, 0.58])
    # (a) Phase 1 quality label
    style(a1, t, "AUROC for passing (0.5 = chance)")
    views = [("A", "steps 1-10 only\n(a live monitor)"), ("N", "whole run,\nno verdict"), ("T", "whole run +\ntrue verdict")]
    for i, (c, _) in enumerate(views):
        dots(a1, t, 2 - i, {j: label_auc[j][c] for j in JUDGES}, offs)
    a1.axvline(0.5, color=t["ink2"], linewidth=1.5, linestyle=(0, (4, 3)), zorder=2)
    a1.set_yticks([2, 1, 0])
    a1.set_yticklabels([v for _, v in views])
    a1.set_ylim(-0.6, 2.6)
    a1.set_xlim(0.3, max(0.8, np.ceil((max(v[2] for d in label_auc.values() for v in d.values()) + 0.02) * 20) / 20))
    title(a1, t, "Does early quality predict passing?", "114 matched pairs: same agent, same task")
    # (b) forecasts and baselines
    style(a2, t, "AUROC for passing (0.5 = chance)")
    rows = [("A", "judge forecast,\nsteps 1-10"), ("N", "judge forecast,\nwhole run"),
            ("P", "judge forecast,\nfinal patch"), ("claim", "success words in\nagent's last message"),
            ("task_m", "task difficulty,\nmatched pairs"), ("task_u", "task difficulty,\nunmatched runs")]
    ys = np.arange(len(rows))[::-1].astype(float)
    for (key, _), y in zip(rows, ys):
        if key in ("A", "N", "P"):
            dots(a2, t, y, {j: fc[j].get(key) for j in JUDGES if j in fc}, offs)
        else:
            v = {"claim": fc["claim"], "task_m": 0.5, "task_u": shortcut}[key]
            a2.plot([v], [y], "D", color=t["ink2"], markersize=6.5, markeredgecolor=t["surface"], markeredgewidth=1.2, zorder=4)
    a2.axvline(0.5, color=t["ink2"], linewidth=1.5, linestyle=(0, (4, 3)), zorder=2)
    a2.set_yticks(ys)
    a2.set_yticklabels([r for _, r in rows], fontsize=9)
    a2.set_ylim(-0.6, len(rows) - 0.4)
    a2.set_xlim(0.3, 1.0)
    title(a2, t, "Which run of a pair passed?", "forecasts with no verdict shown")
    legend(fig, t, 0.035, 0.045, extra=[("no judge (computed from the logs)", t["ink2"], "D")])
    return fig


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)
    s = open(path).read()
    # text stays text: give browsers a sans-serif fallback, and drop the creation date so reruns are byte-identical
    s = re.sub(r"font-family:\s*'?DejaVu Sans'?", "font-family: 'DejaVu Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif", s)
    s = re.sub(r"\s*<dc:date>.*?</dc:date>", "", s, flags=re.S)
    open(path, "w").write(s)


def main():
    plt.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans", "svg.hashsalt": "hindsight"})
    rng = np.random.default_rng(SEED)
    label_auc = {j: label_aurocs(j, rng) for j in JUDGES}
    fc = {}
    for j in JUDGES:
        p = os.path.join(RES, f"forecast_{j}.csv")
        if os.path.exists(p):
            f = pd.read_csv(p).set_index(["quantity", "condition"])
            fc[j] = {c: tuple(f.loc[("auroc", c), ["value", "ci_lo", "ci_hi"]]) for c in ["A", "N"]}
            fc["claim"] = f.loc[("auroc_agent_claim", "N"), "value"]
            pp = os.path.join(RES, f"patch_{j}.csv")
            if os.path.exists(pp):
                g = pd.read_csv(pp).set_index("quantity")
                fc[j]["P"] = tuple(g.loc["auroc", ["value", "ci_lo", "ci_hi"]])
    sc = open(os.path.join(RES, "difficulty_shortcut.md")).read()
    shortcut = float(re.search(r"other configurations' runs: \*\*([0-9.]+)\*\*", sc).group(1))
    for theme in THEMES:
        save(swap_figure(theme), f"swap_{theme}.svg")
        save(auroc_figure(theme, label_auc, fc, shortcut), f"auroc_{theme}.svg")
    for j in JUDGES:
        print(j, {c: tuple(round(x, 3) for x in v) for c, v in label_auc[j].items()})


if __name__ == "__main__":
    main()
