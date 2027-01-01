"""Exploratory: every live missed field goal by where it was taken, for the court map in paper version 2.

Attaches shot coordinates to the misses build.py found. The hoop is at (25, 0) in the file's raw coordinates, in feet, which
is checked here against the distance written in the play text. Garbage time and dropped games out. 2026-27 is not opened.
Writes <out>/v2/courtmap.parquet: counts of misses and offensive rebounds in one-foot squares, by season.

Run: python3 v2_courtmap.py ~/nba-reruns/04-rebounding-value/data ~/nba-reruns/04-rebounding-value/out
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd
import build
from v2_base import LATER, MAIN, read


def one(args):
    data, y = args
    m, _ = read([y], data=data); m = m[m.kind != 3]
    build.COLS = list(dict.fromkeys(build.COLS + ["coordinate_x_raw", "coordinate_y_raw"]))
    d = build.load(data, y); r = d.iloc[m.row.to_numpy()]
    assert (r.game_id.to_numpy() == m.game_id.to_numpy()).all() and (r.team_id.to_numpy() == m.team.to_numpy()).all()
    x, up = r.coordinate_x_raw.to_numpy(float) - 25, r.coordinate_y_raw.to_numpy(float)
    ok = (np.abs(x) <= 25) & (up >= -5.5) & (up <= 47)
    said = pd.to_numeric(r.text.str.extract(r"(\d+)[- ](?:foot|ft)")[0], errors="coerce").to_numpy()
    gap = np.nanmedian(np.abs(np.hypot(x, up) - said)[ok])
    g = pd.DataFrame(dict(season=y, x=np.rint(x), y=np.rint(up), o=m.oreb.to_numpy(int)))[ok]
    return g.groupby(["season", "x", "y"]).o.agg(n="size", o="sum").reset_index(), (y, len(m), int(ok.sum()), round(float(gap), 2))


if __name__ == "__main__":
    data, out = (Path(a).expanduser() for a in sys.argv[1:3]); (out / "v2").mkdir(exist_ok=True)
    with Pool(3) as pool:
        r = pool.map(one, [(data, y) for y in MAIN + LATER], chunksize=1)
    pd.concat([a for a, _ in r]).to_parquet(out / "v2/courtmap.parquet", index=False)
    print(pd.DataFrame([b for _, b in r], columns=["season", "missed shots", "on the map", "median gap to text, feet"]).to_string(index=False))
