"""Helpers for the figures of a journal-style paper. Version 1.0. Guide: README.md beside this file.

A study's code/figures.py reads saved results, writes them to figures/data/ with table() and values(), and calls build().
The drawings themselves are LaTeX files, figures/<name>.tex. They hold layout only: no result is typed in them.
"""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def num(x, d=1, plus=False):
    """A number as LaTeX prints it, with a real minus sign. Halves round away from zero."""
    s = f"{abs(x) + 1e-9:.{d}f}"; neg = x < 0 and float(s) != 0
    return ("$-$" if neg else "$+$" if plus and float(s) != 0 else "") + s


def span(lo, hi, d=1):
    """An interval in brackets. An end just below zero prints as -0.0, so a reader can see that zero is inside."""
    f = lambda x: "$-$" + num(0, d) if -.5 * 10 ** -d < x < 0 else num(x, d)                          # noqa: E731
    return f"[{f(lo)}, {f(hi)}]"


def interval(v, scale=1):
    """(estimate, low, high) -> the columns x, minus, plus that pgfplots wants for error bars."""
    m, lo, hi = (scale * z for z in v)
    return dict(x=m, minus=m - min(lo, hi), plus=max(lo, hi) - m)


def table(path, rows):
    """rows: a list of dicts with the same keys. Semicolons between columns, so labels may hold commas."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); keys = list(rows[0])
    f = lambda v: f"{v:.5f}" if isinstance(v, float) else str(v)                                     # noqa: E731
    path.write_text("\n".join([";".join(keys)] + [";".join(f(r[k]) for k in keys) for r in rows]) + "\n")


def values(path, d):
    Path(path).write_text("% Written by code/figures.py. Don't edit.\n" + "".join(f"\\setval{{{k}}}{{{v}}}\n" for k, v in d.items()))


def build(study, names):
    """Also saves each drawing by itself as figures/<name>.pdf, for the background papers and for slides."""
    study = Path(study)

    def one(n):
        t = study / f"fig-{n}.tex"
        t.write_text("\\documentclass[11pt,border=2pt,varwidth=8in]{standalone}\n\\input{../_template/journal/journal.tex}\n\\pagestyle{empty}\\begin{document}\n\\Fig{" + n + "}\n\\end{document}\n")
        try:
            r = subprocess.run(["tectonic", str(t)], capture_output=True, text=True)
            if r.returncode:
                return f"{n}: " + "\n".join(x for x in (r.stdout + r.stderr).splitlines() if x.startswith(("!", "l.", "error")))
            t.with_suffix(".pdf").replace(study / "figures" / f"{n}.pdf"); print("drew", n)
        finally:
            t.unlink(missing_ok=True)
    with ThreadPoolExecutor(3) as pool:
        bad = [x for x in pool.map(one, names) if x]
    if bad:
        raise SystemExit("\n".join(bad))
