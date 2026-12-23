"""Text formatting shared by the command-line tool and the printed results of the Python API."""
from .audit import runs_needed


def p_text(p):
    if p is None or p != p:
        return "p = n/a"
    return "p < 0.0001" if p < 1e-4 else f"p = {p:.2g}"


def ci_text(est, lo, hi, scale=1.0, unit="", digits=3):
    if est is None or est != est:
        return "n/a"
    f = f"{{:+.{digits}f}}"
    tail = f" [{f.format(lo * scale)}, {f.format(hi * scale)}]" if lo == lo and hi == hi else ""
    return f"{f.format(est * scale)}{unit}{tail}"


def verdict(r):
    """FLAGGED if the 95% CI excludes 0, pass if it includes 0, n/a if nothing could be estimated (fewer than 3)."""
    if r["est"] != r["est"]:
        return "n/a (fewer than 3)"
    lo, hi = r["lo"], r["hi"]
    return "FLAGGED" if (lo == lo and lo > 0) or (hi == hi and hi < 0) else "pass"


def verdict_text(r, changed="runs changed"):
    """The verdict as the tables print it. The verdict uses the 95% CI alone; when the CI excludes 0 but the sign-flip
    p is 0.05 or more, the text says so and how many runs changed: "FLAGGED (CI excludes 0; p = 0.12; 4 of 48 runs
    changed)". `changed` names what n_changed counts ("pairs differ" for twins)."""
    v = verdict(r)
    p = r.get("p")
    if v == "FLAGGED" and p is not None and p == p and p >= 0.05:
        return f"FLAGGED (CI excludes 0; {p_text(p)}; {r.get('n_changed')} of {r['n']} {changed})"
    return v


def equivalence_text(r, margin):
    """The result of the equivalence test of a factual label (see audit.paired_effect), as the tables print it."""
    if r["lo90"] != r["lo90"]:
        return "n/a"
    bound = r.get("exact_bound")
    if bound is None or bound != bound:
        result = "within the margin" if r["equivalent"] else "not shown"
        return f"90% CI [{r['lo90']:+.3f}, {r['hi90']:+.3f}], {result}"
    k = int(r["n_changed"])
    changed = f"{k} of {int(r['n'])} runs changed"
    if r["equivalent"]:
        return f"{changed}; an exact bound excludes shifts above {bound:.3f}, within the margin"
    need = runs_needed(k, margin)
    runs = "unchanged runs" if k == 0 else "runs"
    pre = "" if k == 0 else f"with {k} changed, "
    tail = f" ({pre}needs >= {need} {runs} at +/-{margin:g})" if need else ""
    return f"not shown: {changed}; an exact bound excludes only shifts above {bound:.3f}{tail}"
