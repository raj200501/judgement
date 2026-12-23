"""Build page/index.html, a self-contained HTML edition of REPORT.md (no network needed at build time).

    python page/build_page.py          # needs markdown-it-py 4.3.0 and mdit-py-plugins 0.7.0 (CI checks the output)

The first screen (finding, key figures, the leak chart) is written here; everything from the TL;DR on is REPORT.md,
converted as is. The chart numbers are the Exp 9 H3 AUROCs in REPORT.md section 3.5, and every key figure must appear
in the report too (both checked below).
"""
import hashlib, html, pathlib, re
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = (ROOT / "REPORT.md").read_text()

# Exp 9 H3 (experiments/frontier/results/auroc_<judge>.csv, REPORT §3.5): judge, label, AUROC as-of (A), AUROC with
# the true verdict (T), T - A and its 95% CI, at full precision so that the chart rounds each value once
ROWS = [("Haiku", "quality", 0.471491, 0.577024, 0.105532, 0.0426852, 0.170484),
        ("Opus", "quality", 0.495229, 0.775623, 0.280394, 0.226257, 0.33222),
        ("Opus", "on track", 0.5, 0.644737, 0.144737, 0.100877, 0.188596)]
for j, lab, c, a, d, lo, hi in ROWS:  # every chart number must appear in the report's H3 table
    assert f"| {a:.3f} | {c:.3f} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] |" in SRC, (j, lab)
LO, HI = 0.4, 0.9
pct = lambda x: f"{(x - LO) / (HI - LO) * 100:.2f}%"

def gh_slug(s):
    return re.sub(r"[^\w\- ]", "", s.strip().lower()).replace(" ", "-")

body_md = SRC[SRC.index("## TL;DR"):]
md = MarkdownIt("commonmark", {"html": False, "typographer": False}).enable("table")
anchors_plugin(md, min_level=2, max_level=3, slug_func=gh_slug, permalink=False)
body = md.render(body_md)
# REPORT.md links files relative to the repository root, but the page is served from page/: point them at GitHub
body = re.sub(r'href="(?!https?:|#|mailto:)([^"]+)"', r'href="https://github.com/raj200501/judgement/blob/main/\1"', body)

def table(m):
    t = m.group(0)
    heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
    cells = [re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<td[^>]*>(.*?)</td>", t, re.S)]
    wordy = bool(cells) and (sum(map(len, cells)) / len(cells) > 30 or max(map(len, cells)) > 70)
    def td(mm, i=[0]):
        attrs, inner = mm.group(1), mm.group(2)
        k = i[0] % max(len(heads), 1); i[0] += 1
        num = re.match(r"\s*(<strong>)?\s*[+−\-–]?[\d.]", inner) and len(re.sub(r"<[^>]+>", "", inner)) < 40
        cls = ' class="n"' if num and k > 0 else ""
        return f'<td{attrs}{cls} data-l="{html.escape(heads[k] if heads else "", quote=True)}">{inner}</td>'
    t = re.sub(r"<td([^>]*)>(.*?)</td>", td, t, flags=re.S)
    if wordy:
        t = t.replace("<table>", '<table class="stack">', 1)
    return f'<div class="scroll">{t}</div>'

body = re.sub(r"<table>.*?</table>", table, body, flags=re.S)
SHORT = {"TL;DR": "Summary", "1": "Why it matters", "2": "Instruments", "3": "Judge hindsight", "4": "Phantom drivers",
         "5": "Natural experiments", "6": "Rubric mining", "7": "Pipeline", "8": "Toolkit", "9": "Audit trail",
         "10": "Novelty", "11": "Limitations"}
nav = []
for hid, text in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body):
    key = text.split(".")[0].strip()
    nav.append(f'<a href="#{hid}">{SHORT.get(key, SHORT.get(text, html.unescape(text)[:24]))}</a>')

def row(j, lab, c, a, d, lo, hi):
    return (f'<div class="row"><div class="lab"><b>{j}</b> {lab}</div>'
            f'<div class="trk" style="--c:{pct(c)};--a:{pct(a)};--h:{pct(0.5)}">'
            f'<span class="seg"></span><span class="dot"></span><span class="v vc">{c:.2f}</span>'
            f'<span class="ptr"></span><span class="v va">{a:.2f}</span></div>'
            f'<div class="sh"><b>{d:+.2f}</b> <small>[{lo:.2f}–{hi:.2f}]</small></div></div>')

# key figures: each value must appear in REPORT.md as written here
READOUTS = [("+0.74", "+0.74", "Opus's 1-7 score for the same first 10 steps, shown PASS rather than FAIL, each item "
             "judged alone (Haiku +0.21; +0.86 and +0.32 with five items per call). Factual tags barely moved"),
            ("+0.42", "+0.42", "shift in Opus's score in runs where neither rationale mentions the verdict, so "
             "reviewing rationales misses part of the leak (post hoc)"),
            ("200 of 200", "200 of 200", "coin-flip labels flagged as failure drivers with within-task fixed effects; "
             "2 of 200 with landmarks"),
            ("−4.4 pp", "4.4 pp", "resolve rate when the Llama agent writes a repro script instead of searching at the "
             "same decision point (natural experiments)")]
for shown, key, _ in READOUTS:
    assert key in SRC, shown
readouts = "\n".join(f"<div><b>{html.escape(v)}</b>{html.escape(t)}</div>" for v, _, t in READOUTS)
ticks = "".join(f'<span style="left:{pct(x)}">{x:.1f}</span>' for x in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9))
sha = hashlib.sha256(SRC.encode("utf-8")).hexdigest()[:12]  # identifies the exact REPORT.md text rendered
intro = re.search(r"^\*(A research report.*?)\*$", SRC, re.S | re.M).group(1).replace("\n", " ")

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Free experiments hidden in agent logs</title>
<meta name="claude:search" content="A research report showing that Claude judges grade coding-agent runs with hindsight and that agent analytics invent failure drivers, with free controls hidden in ordinary agent logs (outcome swaps, matched pairs, trajectory twins, branch points, provable nulls) that catch both. It opens with the headline finding and four key figures, then a ruler-like chart of how much telling the judge the verdict inflates what its early-step labels predict, then the full report with its tables. Reads like a technical preprint or white paper.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* VOICE work: a research report for an evaluation team; exact, dense, calm
   IDEA a calibration sheet for a measuring instrument: the judge is the instrument, the leak is its bias
   PICTURE one long ruler-like AUROC scale; per judge label, the as-of reading and the outcome-aware reading, gap = leak
   COLOUR aluminium #e9eaec band, black ink, orange #ff4f00 pointer for the leaked reading; night #141517
   TYPE Geist 500 display + Geist text, Geist Mono for paths
   LAYOUT laptop: title and lede left, four readouts right, the scale full width beneath; phone: title, scale, readouts */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#141517);--al:light-dark(#e9eaec,#1e2024);--ink:light-dark(#0b0b0c,#ededee);--mute:light-dark(#4b4e54,#a9acb2);--rule:light-dark(#c9cbd0,#3a3d43);--or:light-dark(#ff4f00,#ff6a26);--soft:light-dark(#f4f4f5,#1a1c1f)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Geist,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}
a{color:inherit;text-decoration-thickness:1px;text-underline-offset:2px}
a:hover{color:var(--or)}
.band{padding-block:clamp(28px,4vw,56px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1240px;margin:0 auto}
header.band{background:var(--al)}
.top{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);grid-template-areas:"t r" "f f";gap:28px 56px;align-items:start}
.tt{grid-area:t}
.rd{grid-area:r}
.fg{grid-area:f}
h1{font-weight:500;font-size:clamp(32px,4.2vw,50px);line-height:1.05;letter-spacing:-.02em;margin:0 0 18px;text-wrap:balance}
.lede{font-size:17px;max-width:62ch;margin:0 0 10px}
.note{font-size:14px;color:var(--mute);max-width:62ch;margin:0}
.rd{display:grid;grid-template-columns:repeat(auto-fit,minmax(11em,1fr));gap:18px 24px;border-top:1px solid var(--ink);padding-top:14px}
.rd div{font-size:14px;line-height:1.4;color:var(--mute)}
.rd b{display:block;font-weight:500;font-size:clamp(28px,3vw,38px);line-height:1.1;letter-spacing:-.02em;color:var(--ink);white-space:nowrap}
.fg{border-top:1px solid var(--ink);padding-top:14px}
.fg h2{font-weight:500;font-size:22px;line-height:1.2;letter-spacing:-.01em;margin:0 0 4px;text-wrap:balance}
.fg p{font-size:14px;color:var(--mute);margin:0 0 14px;max-width:110ch}
.row,.ax{display:grid;grid-template-columns:9.5em minmax(0,1fr) 9em;gap:0 16px;align-items:center}
.ax{height:34px;align-items:end}
.ax .ru{position:relative;height:100%;border-bottom:1px solid var(--ink);background:repeating-linear-gradient(90deg,var(--ink) 0 1px,transparent 1px 2.5%) bottom/100% 6px no-repeat}
.ax .ru span{position:absolute;bottom:9px;transform:translateX(-50%);font-size:13px;font-variant-numeric:tabular-nums}
.ax .ru span::after{content:"";position:absolute;left:50%;top:100%;height:9px;border-left:1px solid var(--ink)}
.ax .hd{font-size:13px;color:var(--mute);text-align:right}
.row{border-bottom:1px solid var(--rule);min-height:52px}
.lab{font-size:15px}
.lab b{font-weight:600}
.trk{position:relative;height:52px}
.trk::before{content:"";position:absolute;top:8px;bottom:8px;left:var(--h);border-left:1px dashed var(--mute)}
.seg{position:absolute;top:50%;height:6px;margin-top:-3px;left:var(--c);width:calc(var(--a) - var(--c));background:color-mix(in srgb,var(--or) 35%,transparent);transform-origin:left;animation:grow 1.1s ease-out both}
.dot{position:absolute;top:50%;left:var(--c);width:13px;height:13px;margin:-6.5px 0 0 -6.5px;border-radius:50%;background:var(--ink)}
.ptr{position:absolute;top:9px;bottom:9px;left:var(--a);width:4px;margin-left:-2px;background:var(--or);animation:slide 1.1s ease-out both}
.ptr::before{content:"";position:absolute;top:-8px;left:-4px;border:6px solid transparent;border-top:8px solid var(--or);border-bottom:0}
.v{position:absolute;top:50%;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
.vc{left:var(--c);transform:translate(calc(-100% - 12px),-50%)}
.va{left:var(--a);transform:translate(12px,-50%);font-weight:600}
.sh{text-align:right;font-size:14px;white-space:nowrap}
.sh b{font-size:20px;font-weight:500;color:var(--or)}
.sh small{font-size:13px;color:var(--mute)}
.key{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:14px;color:var(--mute);margin-top:12px}
.key i{display:inline-block;vertical-align:-1px;margin-right:6px}
.k1{width:12px;height:12px;border-radius:50%;background:var(--ink)}
.k2{width:4px;height:14px;background:var(--or)}
@keyframes slide{from{left:var(--c)}to{left:var(--a)}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media(prefers-reduced-motion:reduce){.seg,.ptr{animation:none}}
nav.sec{background:var(--bg);border-bottom:1px solid var(--rule);padding:0 max(5vw,16px)}
nav.sec .in{max-width:1240px;margin:0 auto;display:flex;gap:4px 18px;overflow-x:auto;white-space:nowrap;scrollbar-width:thin}
nav.sec a{flex:none;font-size:14px;text-decoration:none;padding:12px 0;color:var(--mute)}
nav.sec a:hover{color:var(--or)}
@media(min-width:900px){nav.sec{position:sticky;top:0;z-index:2}}
main.band{padding-top:8px}
main .wrap{max-width:1080px}
main h2{font-weight:500;font-size:30px;line-height:1.12;letter-spacing:-.02em;margin:56px 0 14px;padding-top:18px;border-top:1px solid var(--ink);text-wrap:balance;max-width:34em}
main h3{font-weight:600;font-size:19px;line-height:1.3;margin:36px 0 10px;max-width:46em}
main p,main li{max-width:74ch}
main p,main li,main h2,main h3,blockquote{overflow-wrap:break-word}
main ul,main ol{padding-left:1.3em}
main li{margin:3px 0}
main li>ul,main li>ol{margin:3px 0}
main hr{border:0;border-top:1px solid var(--rule);margin:32px 0}
blockquote{margin:16px 0;padding:10px 16px;background:var(--soft);border:1px solid var(--rule);border-radius:4px}
blockquote p{margin:4px 0}
code{font:0.9em "Geist Mono",ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);padding:1px 4px;border-radius:3px;overflow-wrap:anywhere}
.scroll{overflow-x:auto;margin:14px 0 18px}
table{border-collapse:collapse;font-size:14.5px;line-height:1.45;min-width:min(100%,560px)}
th{font-weight:600;text-align:left;vertical-align:bottom;border-bottom:1px solid var(--ink);padding:7px 12px 7px 0}
td{vertical-align:top;border-bottom:1px solid var(--rule);padding:7px 12px 7px 0}
td.n{text-align:right;font-variant-numeric:tabular-nums}
strong{font-weight:600}
footer.band{background:var(--al);font-size:14px;color:var(--mute)}
footer p{max-width:90ch;margin:0 auto}
@media(max-width:900px){.top{grid-template-columns:minmax(0,1fr);grid-template-areas:"t" "f" "r"}}
@media(max-width:600px){
.row,.ax{grid-template-columns:minmax(0,1fr) 5.6em}
.lab{grid-column:1/-1;padding-top:8px}
.ax .lb{display:none}
.trk{height:44px}
.sh small{display:block}
table{font-size:13px}
th,td{padding:6px 8px 6px 0}
.stack thead{display:none}
.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--rule)}
.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8.5em;text-align:start}
.stack td::before{content:attr(data-l);float:inline-start;width:8em;margin-inline-start:-8.5em;color:var(--mute);font-size:12.5px;white-space:normal}
.stack td:empty{display:none}
main h2{font-size:25px}
}
</style></head><body>
<header class="band"><div class="wrap top">
<div class="tt">
<h1>Claude judges grade coding agents with hindsight. Free experiments hidden in the logs catch it.</h1>
<p class="lede">Claude judges (Haiku and Opus) score the same early steps of a frontier coding agent higher when told
the run passed. On matched pairs (same task, same agent configuration), that told-the-ending signal is essentially all
the "early warning" a dashboard of their labels shows. Failure-driver analytics invent causes of their own: long runs
give any label more chances to fire, and behavior that comes after the result is fixed still ranks among the top
drivers. Controls that logs of repeated runs already contain (matched pairs, trajectory twins, branch points, actions
that cannot change the outcome) expose all three without labels or extra rollouts. The judge leak is shown on public
traces from Claude Code, Codex, Cursor and a SWE-agent-style harness, and with twins on a Llama SWE-agent; the other
two drivers on open-weight SWE agents.</p>
<p class="note">__INTRO__</p>
</div>
<div class="rd" aria-label="Key figures">
__READOUTS__
</div>
<figure class="fg" style="margin:0">
<h2>Early-step labels "predict" which run passed only when the judge was told</h2>
<p>AUROC for passing from the judge's label of steps 1-10, over the 228 runs of 114 matched pairs of frontier-agent
runs (each pair one passed and one failed run of the same task by the same agent configuration; Claude Code, Codex,
Cursor and a SWE-agent-style harness on SWE-rebench; Exp 9, pre-registered, five items per judge call). Right: what
the verdict adds (with − as-of), with its 95% pair-bootstrap CI. Haiku's on-track label (yes for 98-100% of runs) is
at chance with or without the verdict and is not shown.</p>
<div class="ax" aria-hidden="true"><div class="lb"></div><div class="ru">__TICKS__</div><div class="hd">Added by verdict</div></div>
__ROWS__
<div class="key"><span><i class="k1"></i>as-of: the judge saw the task and steps 1-10 only</span><span><i class="k2"></i>the judge saw the whole run and its true verdict</span><span>dashed line: 0.5 = chance</span></div>
</figure>
</div></header>
<nav class="sec" aria-label="Sections"><div class="in">__NAV__</div></nav>
<main class="band"><div class="wrap">
__BODY__
</div></main>
<footer class="band"><p>Generated by page/build_page.py from the judgement repository's REPORT.md (SHA-256 of its
text begins __SHA__). The results behind the report's numbers are committed with the scripts that produce them; the
audit trail is in section 9.</p></footer>
</body></html>
"""
out = (PAGE.replace("__INTRO__", html.escape(intro)).replace("__TICKS__", ticks).replace("__READOUTS__", readouts)
       .replace("__ROWS__", "\n".join(row(*r) for r in ROWS)).replace("__NAV__", "".join(nav))
       .replace("__BODY__", body).replace("__SHA__", sha or "unknown"))
(ROOT / "page" / "index.html").write_text(out)
print(f"wrote page/index.html: {len(out):,} bytes, {len(nav)} sections, {body.count('<table')} tables")
