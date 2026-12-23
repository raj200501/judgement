"""Text formatting shared by the command-line tool and the printed results of the Python API."""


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
