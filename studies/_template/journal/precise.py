"""Runs one of a study's scripts again, unchanged and with the same seeds, and saves its results without rounding.

python3 studies/_template/journal/precise.py studies/06-crash-cost/code/crash.py

The scripts round before they save, and a figure that rounds again can be one off in its last digit. Here their rounding is switched off while
they run. Each results file goes to a folder called full/ beside the old one, which isn't touched. Then every number is compared with the old
file: it must give the old number when rounded to the same decimals. Past seasons only: it refuses any option, so it can't start a locked test.
"""
import os
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_k, "1")                                 # many small jobs: threads only get in each other's way
import builtins
import json
import multiprocessing
import runpy
import sys
from pathlib import Path
import numpy as np
import pandas as pd

WROTE = []; real_round, real_write, real_parquet = builtins.round, Path.write_text, pd.DataFrame.to_parquet


def loose(x, n=None):
    return real_round(x) if n is None else float(x) if isinstance(x, (float, np.floating)) else real_round(x, n)


def write(self, text, *a, **k):
    if self.suffix != ".json":
        raise RuntimeError(f"unexpected file: {self}")
    new = self.parent / "full" / self.name; new.parent.mkdir(exist_ok=True); WROTE.append((self, new)); return real_write(new, text, *a, **k)


def parquet(self, path, *a, **k):
    if not Path(path).exists():
        raise RuntimeError(f"would create {path}")                 # tables already there are left as they are


def leaves(o, at=""):
    for k, v in (o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ()):
        if isinstance(v, (dict, list)):
            yield from leaves(v, f"{at}/{k}")
        else:
            yield f"{at}/{k}", v


if __name__ == "__main__":
    assert len(sys.argv) == 2, "one script, no options"
    script = Path(sys.argv[1]).resolve(); sys.argv = [str(script)]; sys.path.insert(0, str(script.parent)); multiprocessing.set_start_method("fork")
    builtins.round, Path.write_text, pd.DataFrame.to_parquet, pd.DataFrame.round, pd.Series.round = loose, write, parquet, lambda s, *a, **k: s, lambda s, *a, **k: s
    runpy.run_path(str(script), run_name="__main__")
    for old, new in WROTE:
        a, b = (dict(leaves(json.loads(f.read_text()))) for f in (old, new)); assert a.keys() == b.keys(), "not the same results"; bad = []
        for k, v in a.items():
            if isinstance(v, float) and v == v:
                d = len(repr(v).split(".")[1]) if "." in repr(v) else 4; ok = abs(b[k] - v) <= .5001 * 10 ** -min(d, 4) + 1e-12 or any(abs(b[k] - v) <= .5001 * 10 ** -e and abs(real_round(v, e) - v) < 1e-12 for e in (1, 2, 3, 4))
            else:
                ok = v == b[k] or v != v
            bad += [] if ok else [(k, v, b[k])]
        sys.stderr.write(f"{new}: {len(a)} numbers, {len(bad)} differ from the saved file {bad[:5]}\n")
