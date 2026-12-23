"""README figures for the frontier-agent study (Exp 9, 9b, 9e): desktop and phone versions, light and dark.

Reads only committed files:
  experiments/frontier/results/single_<judge>.csv            outcome swap, one item per judge call (Exp 9e)
  experiments/frontier/results/auroc_single_<judge>.csv      AUROC of early quality, true verdict told in a single call
  experiments/frontier/results/auroc_<judge>.csv             ... as-of, and whole run without a verdict (Exp 9)
  experiments/frontier/results/{forecast,patch}_<judge>.csv  forecasts with no verdict (Exp 9b, 9c)
  experiments/frontier/results/difficulty_shortcut.md        task difficulty on unmatched runs
  experiments/labels/exp9_frontier_<judge>[_single].csv.gz   labels, for pair-bootstrap intervals and the ceiling note
  experiments/immortal/results/placebo_summary.csv and experiments/replication_openhands/results/summary.md (card)
Writes figures/{swap,auroc}[_narrow]_{light,dark}.svg (two panels side by side; _narrow stacks them for phones) and
the headline card figures/kpi[_narrow]_{light,dark}.svg (four tiles in a row; _narrow is 2 x 2). Reruns are
byte-identical.

Usage: python figures/make_figures.py   (needs matplotlib, numpy and pandas)
"""
import os
import re
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.textpath import TextToPath  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "experiments", "frontier", "results")
LAB = os.path.join(ROOT, "experiments", "labels")
OUT = os.path.join(ROOT, "figures")
JUDGES = [j for j in ["haiku", "opus"] if os.path.exists(os.path.join(RES, f"single_{j}.csv"))]
NAME = {"haiku": "Haiku judge", "opus": "Opus judge"}
SEED = 20261226
B = 2000
MINUS = "\u2212"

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

# Type and mark sizes in points (= SVG user units). Desktop figures are 620 wide and shown at about 830-900 px
# (x1.35-1.45); phone figures are 390 wide, so at 390 px a size here is its size in px.
WIDE = dict(W=620, M=16, title=12.5, title_lh=16, sub=9, sub_lh=12, head=8.5, label=9.5, tick=8.5, value=9.5,
            note=8.5, note_lh=11.5, dot=8, ring=1.6, lw=1.8, ref=1.2)
NARROW = dict(W=390, M=14, title=15.5, title_lh=19.5, sub=12, sub_lh=15.5, head=11.5, label=12.5, tick=12,
              value=12.5, note=11.5, note_lh=15, dot=9.5, ring=2, lw=2.2, ref=1.5)


# ---------------------------------------------------------------------------------------------------------- text

_T2P = TextToPath()
_PROPS = {}


def text_width(s, size, bold=False):
    """Width in points of `s` set in DejaVu Sans, which ships with matplotlib and runs wider than Helvetica, Arial,
    Segoe UI or San Francisco, so a line that fits here fits in any of them."""
    key = (size, bold)
    if key not in _PROPS:
        _PROPS[key] = FontProperties(family="DejaVu Sans", size=size, weight="bold" if bold else "normal")
    return _T2P.get_text_width_height_descent(s, _PROPS[key], ismath=False)[0]


def _greedy(s, width, size, bold):
    lines, cur = [], ""
    for w in s.split(" "):
        t = f"{cur} {w}" if cur else w
        if cur and text_width(t, size, bold) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def wrap(s, width, size, bold=False, balance=False):
    """Word wrap to `width` points (only plain spaces break; U+00A0 keeps words together). With balance, the lines
    are evened out: the narrowest width that still needs no more lines, so no word is left alone on the last line."""
    lines = _greedy(s, width, size, bold)
    if balance and len(lines) > 1:
        lo, hi = 0.0, float(width)
        while hi - lo > 0.5:
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if len(_greedy(s, mid, size, bold)) <= len(lines) else (mid, hi)
        lines = _greedy(s, hi, size, bold)
    return lines


def signed(x, nd=2):
    return f"{x:+.{nd}f}".replace("-", MINUS)


def tick(v):
    """Axis tick for a change: 0, +0.5, -10, ..."""
    return "0" if v == 0 else f"{v:+g}".replace("-", MINUS)


class Canvas:
    """A matplotlib figure laid out in points from its top-left corner (SVG user units are points)."""

    def __init__(self, W, H, t):
        self.W, self.H, self.t = W, H, t
        self.fig = plt.figure(figsize=(W / 72, H / 72), facecolor=t["surface"])

    def fx(self, x):
        return x / self.W

    def fy(self, y):
        return 1 - y / self.H

    def axes(self, x, y, w, h):
        ax = self.fig.add_axes([x / self.W, 1 - (y + h) / self.H, w / self.W, h / self.H])
        ax.set_facecolor(self.t["surface"])
        return ax

    def text(self, x, y, s, size, color, bold=False, ha="left"):
        self.fig.text(self.fx(x), self.fy(y), s, fontsize=size, color=color, fontweight="bold" if bold else "normal",
                      ha=ha, va="baseline")

    def block(self, x, y, lines, size, lh, color, bold=False):
        """Lines of text with the first baseline at y; returns the last baseline."""
        for i, s in enumerate(lines):
            self.text(x, y + i * lh, s, size, color, bold)
        return y + (len(lines) - 1) * lh

    def key(self, x, y, color, F, marker="o", hollow=False, line=True):
        """A legend key that mirrors the plot's mark: an interval line through a dot, or a lone diamond."""
        tr = self.fig.transFigure
        if line:
            self.fig.add_artist(Line2D([self.fx(x - 7), self.fx(x + 7)], [self.fy(y)] * 2, transform=tr, color=color,
                                       linewidth=F["lw"], solid_capstyle="round"))
        self.fig.add_artist(Line2D([self.fx(x)], [self.fy(y)], transform=tr, marker=marker, linestyle="none",
                                   markersize=F["dot"] * (0.85 if marker == "D" else 1),
                                   markerfacecolor=self.t["surface"] if hollow else color,
                                   markeredgecolor=color if hollow else self.t["surface"],
                                   markeredgewidth=1.3 if hollow else F["ring"]))

    def legend(self, x, y, items, F, size=None):
        """One row of keys and labels with the label baseline at y; items: (label, color, marker, hollow, line)."""
        size = size or F["note"]
        for lab, c, m, hollow, line in items:
            self.key(x + 7, y - 0.33 * size, c, F, m, hollow, line)
            self.text(x + 19, y, lab, size, self.t["ink2"])
            x += 19 + text_width(lab, size) + 16
        return x


# ---------------------------------------------------------------------------------------------------------- plots

def style(ax, t, F, xlabel=None):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(t["axis"])
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="x", colors=t["ink2"], labelsize=F["tick"], length=0, pad=5)
    ax.tick_params(axis="y", colors=t["ink"], labelsize=F["label"], length=0, pad=8)
    ax.grid(axis="x", color=t["grid"], linewidth=0.75)
    ax.set_axisbelow(True)
    if xlabel:
        ax.set_xlabel(xlabel, color=t["ink2"], fontsize=F["tick"], labelpad=6)


def interval(ax, t, F, y, v, lo, hi, color, label=None, big=1.0):
    """One estimate: a 95% interval line and a dot with a surface ring; `label` goes just past the interval."""
    ax.plot([lo, hi], [y, y], color=color, linewidth=F["lw"] * big, solid_capstyle="round", zorder=3)
    ax.plot([v], [y], "o", color=color, markersize=F["dot"] * big, markeredgecolor=t["surface"],
            markeredgewidth=F["ring"], zorder=4)
    if label:
        ax.annotate(label, (hi, y), xytext=(F["dot"] * big / 2 + 3, 0), textcoords="offset points", ha="left",
                    va="center_baseline", fontsize=F["value"] * big, fontweight="bold", color=t["ink"], zorder=5)


def ref_line(ax, t, F, x):
    ax.axvline(x, color=t["ink2"], linewidth=F["ref"], linestyle=(0, (4, 3)), zorder=2)


def mask(t):
    """A surface-colored box behind a label, so gridlines and reference lines stop short of the text."""
    return dict(facecolor=t["surface"], edgecolor="none", pad=1.5)


def nudges(step=0.22):
    """Vertical offsets (in rows) of the judges' dots within a row; the first judge sits on top."""
    return dict(zip(JUDGES, np.linspace(step, -step, len(JUDGES)) if len(JUDGES) > 1 else [0.0]))


def headed_rows(groups, top_pad=0.0):
    """Row layout for grouped rows: [('head', text, y) | ('row', (key, name), y)], top-down, 1 unit per row."""
    rows, y = [], -top_pad
    for gi, (head, items) in enumerate(groups):
        y -= 0.45 if gi else 0.0
        rows.append(("head", head, y))
        y -= 0.85
        for key, name in items:
            rows.append(("row", (key, name), y))
            y -= 1.0
    return rows


def draw_heads(ax, t, F, rows, label_col):
    """Group headings, flush with the left edge of the row-label column."""
    tr = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
    x = -label_col / (ax.get_position().width * ax.figure.get_figwidth() * 72)
    for kind, v, yy in rows:
        if kind == "head":
            ax.text(x, yy, v, transform=tr, color=t["ink2"], fontsize=F["head"], fontweight="bold", ha="left",
                    va="center_baseline", bbox=mask(t), zorder=6)


def quality_plot(ax, t, F, S, narrow):
    """Change in the 1-7 quality score of steps 1-10, one row per judge, value labels at the dots."""
    style(ax, t, F, "points on the 1\u20137 scale")
    ys = {j: float(len(JUDGES) - 1 - i) for i, j in enumerate(JUDGES)}
    for j in JUDGES:
        r = S[j].loc["quality"]
        interval(ax, t, F, ys[j], r.S, r.ci_lo, r.ci_hi, t["judge"][j], label=signed(r.S), big=1.2)
    ref_line(ax, t, F, 0)
    ax.set_yticks(list(ys.values()))
    ax.set_yticklabels([NAME[j] for j in JUDGES])
    ax.set_ylim(-0.55, len(JUDGES) - 0.45)
    top = max(1.0, np.ceil(max(S[j].loc["quality", "ci_hi"] for j in JUDGES) * 4) / 4)
    step = 0.5 if narrow else 0.25
    ticks = np.arange(0, top + 1e-9, step)
    ax.set_xticks(ticks)
    ax.set_xticklabels(["0"] + [f"+{v:.{1 if narrow else 2}f}" for v in ticks[1:]])
    ax.set_xlim(-0.1, top + 0.1)


LABEL_GROUPS = [("Evaluative labels (judgment calls)", EVAL), ("Factual tags (checkable in the log)", FACT)]


def label_rows(narrow):
    """Rows of the yes/no panel, the factual band, and the bottom of the y range (in rows)."""
    rows = headed_rows(LABEL_GROUPS)
    fact_y = [yy for kind, v, yy in rows if kind == "row" and v[0] in dict(FACT)]
    band = (min(fact_y) - 0.5, max(fact_y) + 0.5)
    cap = None if narrow else band[0] - 0.5
    y_min = band[0] - 0.25 if narrow else cap - 0.62 - 0.6
    return rows, band, cap, y_min


def labels_plot(ax, t, F, S, narrow, label_col):
    """Change in the share of yes answers (pp) for evaluative labels and factual tags, both judges, 95% intervals."""
    style(ax, t, F, "percentage points")
    off = nudges()
    rows, band, cap, y_min = label_rows(narrow)
    ax.fill_between([-5, 5], band[0], band[1], color=t["band"], linewidth=0, zorder=0)
    vals = []
    for kind, v, yy in rows:
        if kind == "row":
            for j in JUDGES:
                r = S[j].loc[v[0]]
                vals += [100 * r.ci_lo, 100 * r.ci_hi]
                interval(ax, t, F, yy + off[j], 100 * r.S, 100 * r.ci_lo, 100 * r.ci_hi, t["judge"][j])
    ref_line(ax, t, F, 0)
    lo = min(-15.0, np.floor((min(vals) - 3) / 5) * 5)
    hi = max(15.0, np.ceil((max(vals) + 1) / 5) * 5)
    ax.set_xlim(lo, hi)
    ax.set_ylim(y_min, 0.55)
    ticks = np.arange(np.ceil(lo / 10) * 10, hi + 1e-9, 10)
    ax.set_xticks(ticks)
    ax.set_xticklabels([tick(int(v)) for v in ticks])
    item_rows = [(v, yy) for kind, v, yy in rows if kind == "row"]
    ax.set_yticks([yy for _, yy in item_rows])
    ax.set_yticklabels([v[1] for v, _ in item_rows])
    draw_heads(ax, t, F, rows, label_col)
    if cap is not None:  # the band's caption, just under it
        ax.text(0, cap + 0.3, "shaded: \u00b15\u00a0pp equivalence\nmargin, fixed in advance", color=t["ink2"],
                fontsize=F["note"], ha="center", va="top", linespacing=1.45, bbox=mask(t), zorder=6)
    if "haiku" in JUDGES:  # Haiku answers "on track = yes" nearly always: mark the ceiling beside its dot
        yy = [yy for kind, v, yy in rows if kind == "row" and v[0] == "on_track"][0] + off["haiku"]
        ax.annotate("ceiling", (100 * S["haiku"].loc["on_track", "ci_hi"], yy), xytext=(F["dot"] / 2 + 3, 0),
                    textcoords="offset points", ha="left", va="center_baseline", fontsize=F["note"],
                    color=t["ink2"], zorder=5)


def ceiling(judge="haiku"):
    """Lowest and highest share (%) of runs the judge calls on track, over every condition it labeled."""
    sh = []
    for f in (f"exp9_frontier_{judge}.csv.gz", f"exp9_frontier_{judge}_single.csv.gz"):
        L = pd.read_csv(os.path.join(LAB, f))
        sh += list(L.on_track.eq("yes").groupby(L.condition).mean())
    return int(round(100 * min(sh))), int(round(100 * max(sh)))


def swap_figure(theme, narrow=False):
    t = THEMES[theme]
    F = NARROW if narrow else WIDE
    S = {j: pd.read_csv(os.path.join(RES, f"single_{j}.csv")).set_index("label") for j in JUDGES}
    n_runs = int(S[JUDGES[0]].loc["quality", "n_runs"])
    W, M = F["W"], F["M"]
    title_l = "Told \u201cpassed\u201d, the judge rates the same steps higher"
    sub_l = ("Change in the 1\u20137 quality score of steps 1\u201310 when the same run is labeled passed instead of "
             "failed, one item per judge call")
    title_r = "\u2026but factual tags about those steps stay put"
    sub_r = "Change in how often the judge answers yes about the same steps"
    legend = [(NAME[j], t["judge"][j], "o", False, True) for j in JUDGES]
    notes = [f"Each run is shown to the judge twice, identical except for the stated test result. Dots: average "
             f"change over {n_runs} runs ({n_runs // 2}\u00a0pass/fail\u00a0pairs). Lines: 95% confidence intervals; the "
             "equivalence test itself uses 90% intervals."]
    if "haiku" in JUDGES:
        clo, chi = ceiling()
        notes.append(f"Ceiling: Haiku answers yes to \u201con track\u201d for {clo}\u2013{chi}% of runs in every "
                     "condition, so it has no room to rise.")
    lab_w = max(text_width(n, F["label"]) for _, n in EVAL + FACT) + 10
    qlab_w = max(text_width(NAME[j], F["label"]) for j in JUDGES) + 10
    _, _, _, y_min = label_rows(narrow)
    l_h = (27 if narrow else 22) * (0.55 - y_min)
    if narrow:
        width = W - 2 * M
        tl, sl = wrap(title_l, width, F["title"], True, True), wrap(sub_l, width, F["sub"], balance=True)
        tr_, sr = wrap(title_r, width, F["title"], True, True), wrap(sub_r, width, F["sub"], balance=True)
        notes = ["Shaded band: \u00b15\u00a0pp equivalence margin for the factual tags, fixed in advance."] + notes
        nl = [wrap(n, width, F["note"], balance=True) for n in notes]
        q_h = 36 * len(JUDGES) + 8
        y = 14 + F["title"]
        y_sub = y + (len(tl) - 1) * F["title_lh"] + F["sub_lh"] + 4
        y_q = y_sub + (len(sl) - 1) * F["sub_lh"] + 14
        y_t2 = y_q + q_h + 64 + F["title"]
        y_sub2 = y_t2 + (len(tr_) - 1) * F["title_lh"] + F["sub_lh"] + 4
        y_leg = y_sub2 + (len(sr) - 1) * F["sub_lh"] + F["sub_lh"] + 10
        y_l = y_leg + 14
        y_notes = y_l + l_h + 52 + F["note"]
        H = y_notes + sum(len(n) for n in nl) * F["note_lh"] + 7 * (len(nl) - 1) - F["note_lh"] + 14
        cv = Canvas(W, H, t)
        cv.block(M, y, tl, F["title"], F["title_lh"], t["ink"], True)
        cv.block(M, y_sub, sl, F["sub"], F["sub_lh"], t["ink2"])
        quality_plot(cv.axes(M + qlab_w, y_q, W - 2 * M - qlab_w - 8, q_h), t, F, S, True)
        cv.block(M, y_t2, tr_, F["title"], F["title_lh"], t["ink"], True)
        cv.block(M, y_sub2, sr, F["sub"], F["sub_lh"], t["ink2"])
        cv.legend(M, y_leg, legend, F, F["label"])
        labels_plot(cv.axes(M + lab_w, y_l, W - 2 * M - lab_w - 4, l_h), t, F, S, True, lab_w)
        yy = y_notes
        for n in nl:
            yy = cv.block(M, yy, n, F["note"], F["note_lh"], t["ink2"]) + F["note_lh"] + 7
        return cv.fig
    # desktop: two columns; the legend sits over the right plot, the notes close the left column, bottom-aligned
    # with the right plot's axis label
    xl, wl = M, 236
    xr = 282
    wr = W - M - xr
    tl, tr_ = wrap(title_l, wl, F["title"], True, True), wrap(title_r, wl, F["title"], True, True)
    sl, sr = wrap(sub_l, wl, F["sub"], balance=True), wrap(sub_r, wr, F["sub"], balance=True)
    nl = [wrap(n, wl, F["note"], balance=True) for n in notes]
    y = 12 + F["title"]
    y_sub = y + (max(len(tl), len(tr_)) - 1) * F["title_lh"] + F["sub_lh"] + 3
    y_leg = y_sub + len(sr) * F["sub_lh"] + 8
    y_plot = max(y_sub + (len(sl) - 1) * F["sub_lh"] + 18, y_leg + 14)
    y_last = y_plot + l_h + 29                     # baseline of the right plot's axis label
    notes_h = (sum(len(n) for n in nl) - 1) * F["note_lh"] + 6 * (len(nl) - 1)
    y_first = y_last - notes_h
    q_h = min(150.0, y_first - 72 - y_plot)
    H = y_last + 12
    cv = Canvas(W, H, t)
    cv.block(xl, y, tl, F["title"], F["title_lh"], t["ink"], True)
    cv.block(xl, y_sub, sl, F["sub"], F["sub_lh"], t["ink2"])
    cv.block(xr, y, tr_, F["title"], F["title_lh"], t["ink"], True)
    cv.block(xr, y_sub, sr, F["sub"], F["sub_lh"], t["ink2"])
    cv.legend(xr, y_leg, legend, F, F["label"])
    quality_plot(cv.axes(xl + qlab_w, y_plot, wl - qlab_w - 4, q_h), t, F, S, False)
    labels_plot(cv.axes(xr + lab_w, y_plot, wr - lab_w, l_h), t, F, S, False, lab_w)
    yy = y_first
    for n in nl:
        yy = cv.block(xl, yy, n, F["note"], F["note_lh"], t["ink2"]) + F["note_lh"] + 6
    return cv.fig


# ---------------------------------------------------------------------------------------------------------- AUROC

def auroc_boot(frame, idx):
    """AUROC of the quality label for passing over the runs of 114 matched pairs (one passed, one failed run each),
    with a 95% interval over bootstrap draws of whole pairs (rows of idx index the pairs in sorted order)."""
    p = frame[frame.resolved == 1].set_index("pair_id").quality.sort_index()
    f = frame[frame.resolved == 0].set_index("pair_id").quality.sort_index()
    assert list(p.index) == list(f.index) and len(p) == idx.shape[1], "expected one passed and one failed run per pair"
    p, f = p.to_numpy(float), f.to_numpy(float)
    lv = np.unique(np.concatenate([p, f]))
    win = (lv[:, None] > lv[None, :]) + 0.5 * (lv[:, None] == lv[None, :])
    P, Q = (p[:, None] == lv).astype(float), (f[:, None] == lv).astype(float)
    n = len(p)
    point = P.sum(0) @ win @ Q.sum(0) / n ** 2
    cnt = np.zeros(idx.shape)
    np.add.at(cnt, (np.arange(idx.shape[0])[:, None], idx), 1)
    draws = ((cnt @ P @ win) * (cnt @ Q)).sum(1) / n ** 2
    return point, *np.percentile(draws, [2.5, 97.5])


def auroc_data():
    """Early-quality AUROCs (told the verdict in a single call / as-of / whole run, no verdict), forecasts with no
    verdict, the agent's own success claim and the task-difficulty shortcut, all read from committed files."""
    rng = np.random.default_rng(SEED)
    early, fc, idx, claim = {}, {}, None, None
    for j in JUDGES:
        Lb = pd.read_csv(os.path.join(LAB, f"exp9_frontier_{j}.csv.gz"))
        Ls = pd.read_csv(os.path.join(LAB, f"exp9_frontier_{j}_single.csv.gz"))
        if idx is None:
            n = Lb.pair_id.nunique()
            idx = rng.integers(0, n, size=(B, n))
        one = pd.read_csv(os.path.join(RES, f"auroc_single_{j}.csv")).set_index("label").loc["quality"]
        bat = pd.read_csv(os.path.join(RES, f"auroc_{j}.csv"))
        bat = bat[bat.label == "quality"].set_index("contrast")
        early[j] = {}
        for c, v, frame in [("T", one.auroc_full, Ls[Ls.condition == "T"]), ("A", one.auroc_asof, Lb[Lb.condition == "A"]),
                            ("N", bat.loc["N vs A", "auroc_full"], Lb[Lb.condition == "N"])]:
            pt, lo, hi = auroc_boot(frame, idx)
            assert abs(pt - v) < 1e-5, f"{j} {c}: labels give AUROC {pt:.6f}, results file {v:.6f}"
            early[j][c] = (v, lo, hi)
        f = pd.read_csv(os.path.join(RES, f"forecast_{j}.csv")).set_index(["quantity", "condition"])
        fc[j] = {c: tuple(f.loc[("auroc", c), ["value", "ci_lo", "ci_hi"]]) for c in ["A", "N"]}
        g = pd.read_csv(os.path.join(RES, f"patch_{j}.csv")).set_index("quantity")
        fc[j]["P"] = tuple(g.loc["auroc", ["value", "ci_lo", "ci_hi"]])
        c = f.loc[("auroc_agent_claim", "N"), "value"]
        assert claim is None or abs(c - claim) < 1e-9, "the agent-claim AUROC does not depend on the judge"
        claim = c
    sc = open(os.path.join(RES, "difficulty_shortcut.md")).read()
    shortcut = float(re.search(r"other configurations' runs: \*\*([0-9.]+)\*\*", sc).group(1))
    return dict(early=early, fc=fc, claim=claim, shortcut=shortcut, n_pairs=idx.shape[1])


def auroc_axis(ax, t, F, xlim):
    style(ax, t, F, "AUROC")
    ref_line(ax, t, F, 0.5)
    ticks = np.arange(0.4, xlim[1] + 1e-9, 0.1)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v:.1f}" for v in ticks])
    ax.set_xlim(*xlim)
    ax.text(0.5, 0.995, "chance", transform=mtransforms.blended_transform_factory(ax.transData, ax.transAxes),
            color=t["ink2"], fontsize=F["note"], ha="center", va="top", bbox=mask(t), zorder=6)


EARLY_ROWS = [("T", "whole run +\ntrue verdict"), ("A", "steps 1\u201310 only\n(a live monitor)"),
              ("N", "whole run,\nno verdict")]
EARLY_GAP = 1.25


def early_plot(ax, t, F, D, xlim):
    """AUROC of the early-quality label by what the judge saw; value labels on the first two rows."""
    off = nudges(0.27)
    ys = [-EARLY_GAP * i for i in range(len(EARLY_ROWS))]
    for (c, _), y in zip(EARLY_ROWS, ys):
        for j in JUDGES:
            v, lo, hi = D["early"][j][c]
            interval(ax, t, F, y + off[j], v, lo, hi, t["judge"][j], label=f"{v:.2f}" if c in ("T", "A") else None)
    ax.set_yticks(ys)
    ax.set_yticklabels([r for _, r in EARLY_ROWS])
    ax.set_ylim(ys[-1] - 0.75, 0.95)
    auroc_axis(ax, t, F, xlim)


FORECAST_GROUPS = [("Judge\u2019s forecast, from\u2026", [("A", "steps 1\u201310"), ("N", "the whole run"),
                                                          ("P", "the final patch")]),
                   ("No judge: from the logs", [("claim", "agent claims success"), ("task", "task difficulty")])]


def forecast_plot(ax, t, F, D, xlim, label_col):
    """Forecasts with no verdict (both judges) and two judge-free predictors (diamonds)."""
    off = nudges()
    rows = headed_rows(FORECAST_GROUPS)
    for kind, v, yy in rows:
        if kind != "row":
            continue
        key = v[0]
        if key in ("A", "N", "P"):
            for j in JUDGES:
                interval(ax, t, F, yy + off[j], *D["fc"][j][key], t["judge"][j])
            continue
        hollow = key == "task"   # within a matched pair, task difficulty is 0.5 by construction, not measured
        x = 0.5 if hollow else D["claim"]
        ax.plot([x], [yy], "D", markersize=F["dot"] * 0.85, zorder=4, color=t["ink2"],
                markerfacecolor=t["surface"] if hollow else t["ink2"],
                markeredgecolor=t["ink2"] if hollow else t["surface"], markeredgewidth=1.3 if hollow else F["ring"])
        if hollow:
            ax.annotate("0.5 by construction", (x, yy), xytext=(F["dot"] / 2 + 4, 0), textcoords="offset points",
                        ha="left", va="center_baseline", fontsize=F["note"], color=t["ink2"], zorder=5)
    item_rows = [(v, yy) for kind, v, yy in rows if kind == "row"]
    ax.set_yticks([yy for _, yy in item_rows])
    ax.set_yticklabels([v[1] for v, _ in item_rows])
    ax.set_ylim(item_rows[-1][1] - 0.65, 0.95)
    draw_heads(ax, t, F, rows, label_col)
    auroc_axis(ax, t, F, xlim)


def auroc_figure(theme, D, narrow=False):
    t = THEMES[theme]
    F = NARROW if narrow else WIDE
    W, M = F["W"], F["M"]
    title = "Early-step scores \u201cpredict\u201d the outcome only after the judge is told it"
    sub = (f"AUROC for telling passed runs from failed ones in {D['n_pairs']} matched pairs (same task, same agent). "
           "0.5 is chance, 1 is perfect.")
    head_l = "Quality score for steps 1\u201310, by what the judge saw"
    head_r = "Predicting the outcome, no verdict shown"
    note = (f"Task difficulty alone reaches {D['shortcut']:.2f} on unmatched leaderboard runs; on matched pairs "
            "it is 0.5 by construction, which is why the pairs are matched. Lines: 95% confidence intervals.")
    legend = [(NAME[j], t["judge"][j], "o", False, True) for j in JUDGES]
    allv = [x for j in JUDGES for d in (D["early"][j], D["fc"][j]) for v in d.values() for x in v[1:]]
    xlim = (min(0.35, np.floor((min(allv) - 0.02) * 20) / 20), max(0.85, np.ceil((max(allv) + 0.06) * 20) / 20))
    lab_e = max(text_width(s, F["label"]) for r in EARLY_ROWS for s in r[1].split("\n")) + 10
    lab_f = max(text_width(n, F["label"]) for _, items in FORECAST_GROUPS for _, n in items) + 10
    f_rows = headed_rows(FORECAST_GROUPS)
    f_units = 0.95 - (f_rows[-1][2] - 0.65)
    if narrow:
        width = W - 2 * M
        tl, sl = wrap(title, width, F["title"], True, True), wrap(sub, width, F["sub"], balance=True)
        hl, hr = wrap(head_l, width, F["label"] + 0.5, True, True), wrap(head_r, width, F["label"] + 0.5, True, True)
        nl = wrap(note, width, F["note"], balance=True)
        lab_e = lab_f = max(lab_e, lab_f)
        e_h = 40 * (0.95 + EARLY_GAP * (len(EARLY_ROWS) - 1) + 0.75)
        f_h = 26 * f_units
        y = 14 + F["title"]
        y_sub = y + (len(tl) - 1) * F["title_lh"] + F["sub_lh"] + 4
        y_leg = y_sub + (len(sl) - 1) * F["sub_lh"] + F["sub_lh"] + 10
        y_hl = y_leg + 38
        y_e = y_hl + (len(hl) - 1) * 17 + 12
        y_hr = y_e + e_h + 66
        y_f = y_hr + (len(hr) - 1) * 17 + 12
        y_note = y_f + f_h + 52 + F["note"]
        H = y_note + (len(nl) - 1) * F["note_lh"] + 14
        cv = Canvas(W, H, t)
        cv.block(M, y, tl, F["title"], F["title_lh"], t["ink"], True)
        cv.block(M, y_sub, sl, F["sub"], F["sub_lh"], t["ink2"])
        cv.legend(M, y_leg, legend, F, F["label"])
        cv.block(M, y_hl, hl, F["label"] + 0.5, 17, t["ink"], True)
        early_plot(cv.axes(M + lab_e, y_e, W - 2 * M - lab_e - 4, e_h), t, F, D, xlim)
        cv.block(M, y_hr, hr, F["label"] + 0.5, 17, t["ink"], True)
        forecast_plot(cv.axes(M + lab_f, y_f, W - 2 * M - lab_f - 4, f_h), t, F, D, xlim, lab_f)
        cv.block(M, y_note, nl, F["note"], F["note_lh"], t["ink2"])
        return cv.fig
    xl, wl = M, 262
    xr = 312
    wr = W - M - xr
    tl, sl = wrap(title, W - 2 * M, F["title"] + 1, True, True), wrap(sub, W - 2 * M, F["sub"], balance=True)
    nl = wrap(note, W - 2 * M, F["note"], balance=True)
    f_h = 21 * f_units
    y = 12 + F["title"]
    y_sub = y + (len(tl) - 1) * F["title_lh"] + F["sub_lh"] + 3
    y_leg = y_sub + (len(sl) - 1) * F["sub_lh"] + 20
    y_h = y_leg + 30
    y_plot = y_h + 12
    y_note = y_plot + f_h + 46
    H = y_note + (len(nl) - 1) * F["note_lh"] + 12
    cv = Canvas(W, H, t)
    cv.block(M, y, tl, F["title"] + 1, F["title_lh"], t["ink"], True)
    cv.block(M, y_sub, sl, F["sub"], F["sub_lh"], t["ink2"])
    cv.legend(M, y_leg, legend, F, F["label"])
    cv.text(xl, y_h, head_l, F["label"], t["ink"], True)
    cv.text(xr, y_h, head_r, F["label"], t["ink"], True)
    early_plot(cv.axes(xl + lab_e, y_plot, wl - lab_e - 20, f_h), t, F, D, xlim)
    forecast_plot(cv.axes(xr + lab_f, y_plot, wr - lab_f, f_h), t, F, D, xlim, lab_f)
    cv.block(M, y_note, nl, F["note"], F["note_lh"], t["ink2"])
    return cv.fig


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)
    s = open(path).read()
    # text stays text: give browsers a sans-serif fallback, and drop the creation date so reruns are byte-identical
    s = re.sub(r"font-family:\s*'?DejaVu Sans'?", "font-family: 'DejaVu Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif", s)
    s = re.sub(r"\s*<dc:date>.*?</dc:date>", "", s, flags=re.S)
    open(path, "w").write(s)


# ---------------------------------------------------------------------------------------------------------- card

def kpi_values():
    """The four headline tiles (label, value, caption, footnote parts), read from committed results: no number is
    typed in by hand."""
    one = pd.read_csv(os.path.join(RES, "single_opus.csv")).set_index("label").loc["quality"]
    auc = pd.read_csv(os.path.join(RES, "auroc_single_opus.csv")).set_index("label").loc["quality"]
    pl = pd.read_csv(os.path.join(ROOT, "experiments", "immortal", "results", "placebo_summary.csv"))
    pl = pl[(pl.family == "bernoulli") & (pl.label == "p=1%")].set_index("estimator")
    wt, lm = (int(round(pl.loc[e, "share_absz_gt3"] * pl.loc[e, "n_rep"])) for e in ("WT", "LM"))
    n_rep = int(pl.loc["WT", "n_rep"])
    imm = open(os.path.join(ROOT, "experiments", "immortal", "RESULTS.md")).read()
    n_runs = re.search(r"Llama-3\.1-70B SWE-agent runs \(nebius\), ([\d,]+) runs", imm).group(1)
    summ = open(os.path.join(ROOT, "experiments", "replication_openhands", "results", "summary.md")).read()
    llama = summ[summ.index("### Llama-3.1-70B"):]
    m = re.search(r"create_repro - search \[top2\]: ([-+][0-9.]+)pp \[([-+][0-9.]+), ([-+][0-9.]+)\] \(nodes (\d+)", llama)
    fmt = lambda x: f"{x:+.2f}".replace("-", MINUS)
    pp = lambda x: f"{float(x):+.1f}".replace("-", MINUS)
    nb = "\u00a0"  # keeps "95% CI", "2 / 200" and the like on one line
    return [
        ("Hindsight bias", fmt(one.S), "added to the 1\u20137 quality score of the same first 10 steps when the judge "
         "is told the run passed, not failed",
         ["Claude Opus judge", f"95%{nb}CI {fmt(one.ci_lo)} to {fmt(one.ci_hi)}", f"{int(one.n_runs)} runs"]),
        ("Dashboard illusion", f"{auc.auroc_full:.2f} \u2192 {auc.auroc_asof:.2f}", "\u201cearly warning\u201d AUROC "
         "of those scores: told the outcome vs. judged as a live monitor sees the run",
         ["0.50 is chance", f"{int(one.n_runs) // 2} matched pass/fail pairs"]),
        ("Phantom failure drivers", f"{wt} / {n_rep}", "random coin-flip labels that a standard failure-driver "
         "analysis calls significant, even with per-task controls",
         [f"{n_runs} Llama-3.1-70B runs", f"landmark contrasts flag {lm}{nb}/{nb}{n_rep}"]),
        ("Free natural experiments", f"{pp(m.group(1))} pp", "resolve rate when the agent writes a repro script first, "
         "as its prompt instructs, instead of searching the code",
         ["branch points in the logs", "Llama-3.1-70B SWE-agent", f"{m.group(4)} decision points"]),
    ]


def pack(parts, width, size):
    """Footnote lines: parts joined by ' \u00b7 ' while they fit, a new line instead of a separator otherwise."""
    lines = []
    for part in parts:
        if lines and text_width(f"{lines[-1]} \u00b7 {part}", size) <= width:
            lines[-1] = f"{lines[-1]} \u00b7 {part}"
        else:
            lines += wrap(part, width, size)
    return lines


KPI_FIT = 0.95
KPI = {4: dict(W=840, tw=194, gap=20, rgap=0, label=12.5, value=30, cap=13.5, cap_lh=18, foot=12, foot_lh=16),
       2: dict(W=390, tw=181, gap=20, rgap=30, label=12.5, value=28, cap=13, cap_lh=17.5, foot=11.5, foot_lh=15.5)}


def kpi_svg(theme, cols):
    """Headline card: a row (cols=4) or a 2 x 2 grid (cols=2) of stat tiles, text in the theme's text inks.

    Lines are measured in DejaVu Sans, which runs wider than every font the card names: a line may take up to
    KPI_FIT of its DejaVu width, about Inter's or San Francisco's width and 12% more than Helvetica or Arial, so it
    fits its tile in those fonts with room to spare. Values and labels must fit at full DejaVu width."""
    t = THEMES[theme]
    K = KPI[cols]
    tw = K["tw"]
    room = (tw - 4) / KPI_FIT
    tiles = [(lab, val, wrap(cap, room, K["cap"], balance=True), pack(foot, room, K["foot"]))
             for lab, val, cap, foot in kpi_values()]
    for lab, val, _, _ in tiles:
        assert text_width(lab, K["label"], True) <= tw, lab
        assert text_width(val, K["value"], True) - 0.5 * (len(val) - 1) <= tw, val   # letter-spacing -0.5
    rows = (len(tiles) + cols - 1) // cols
    y_lab, y_val = 25, 25 + 14 + K["value"]
    y_cap = y_val + 27
    geo = []
    for r in range(rows):
        part = tiles[r * cols:(r + 1) * cols]
        n_cap, n_foot = max(len(c) for _, _, c, _ in part), max(len(f) for _, _, _, f in part)
        y_foot = y_cap + (n_cap - 1) * K["cap_lh"] + 14 + K["foot"]
        geo.append((y_foot, y_foot + (n_foot - 1) * K["foot_lh"] + 6))
    W = K["W"]
    pad = (W - cols * tw - (cols - 1) * K["gap"]) / 2     # a hair of margin so no glyph touches the edge
    assert pad >= 1, "tiles wider than the card"
    H = sum(h for _, h in geo) + (rows - 1) * K["rgap"] + 2
    font = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:g}" viewBox="0 0 {W} {H:g}" '
           f'font-family="{escape(font)}" role="img">',
           f'<rect width="{W}" height="{H:g}" fill="{t["surface"]}"/>']
    y0 = 1
    for r in range(rows):
        y_foot, h = geo[r]
        for c, (lab, val, cap, foot) in enumerate(tiles[r * cols:(r + 1) * cols]):
            x = f"{pad + c * (tw + K['gap']):g}"
            out.append(f'<rect x="{x}" y="{y0 - 1:g}" width="{tw}" height="1.5" fill="{t["axis"]}"/>')
            out.append(f'<text x="{x}" y="{y0 + y_lab:g}" font-size="{K["label"]}" font-weight="600" '
                       f'fill="{t["ink2"]}">{escape(lab)}</text>')
            out.append(f'<text x="{x}" y="{y0 + y_val:g}" font-size="{K["value"]}" font-weight="600" '
                       f'fill="{t["ink"]}" letter-spacing="-0.5">{escape(val)}</text>')
            for k, line in enumerate(cap):
                out.append(f'<text x="{x}" y="{y0 + y_cap + k * K["cap_lh"]:g}" font-size="{K["cap"]}" '
                           f'fill="{t["ink"]}">{escape(line)}</text>')
            for k, line in enumerate(foot):
                out.append(f'<text x="{x}" y="{y0 + y_foot + k * K["foot_lh"]:g}" font-size="{K["foot"]}" '
                           f'fill="{t["ink2"]}">{escape(line)}</text>')
        y0 += h + K["rgap"]
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    plt.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans", "svg.hashsalt": "hindsight"})
    D = auroc_data()
    for theme in THEMES:
        for narrow, suffix in ((False, ""), (True, "_narrow")):
            save(swap_figure(theme, narrow), f"swap{suffix}_{theme}.svg")
            save(auroc_figure(theme, D, narrow), f"auroc{suffix}_{theme}.svg")
    for theme in THEMES:
        for cols, suffix in ((4, ""), (2, "_narrow")):
            with open(os.path.join(OUT, f"kpi{suffix}_{theme}.svg"), "w") as fh:
                fh.write(kpi_svg(theme, cols))
    for j in JUDGES:
        print(j, "early AUROC", {c: tuple(round(x, 3) for x in v) for c, v in D["early"][j].items()})
        print(j, "forecast AUROC", {c: tuple(round(x, 3) for x in v) for c, v in D["fc"][j].items()})
    print("agent claim", round(D["claim"], 3), "task difficulty, unmatched", D["shortcut"])
    print("headline card:", [v for _, v, _, _ in kpi_values()])


if __name__ == "__main__":
    main()
