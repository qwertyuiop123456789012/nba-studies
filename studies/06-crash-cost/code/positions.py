"""Step 1 of the crash study: for every field goal try the cameras saw, find when it left the hand and when it reached the rim,
and where all ten players were at both moments. NO OUTCOMES: this file never writes who got the rebound or any points after a shot.

python3 positions.py          all games, 4 at a time. Needs the camera games: python3 tracking/camera_match.py fetch
Writes <out>/shots.parquet (one row per shot) and <out>/players.parquet (ten rows per shot).

Coordinates are in feet from the basket being shot at. x runs towards the other basket, y across the floor.
"""
import sys
from types import SimpleNamespace
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tracking"))
import camera_match as C      # noqa: E402
import tracking as T          # noqa: E402

OUT = Path("~/nba-reruns/06-crash-cost").expanduser()
HOOPS = C.HOOPS                    # both baskets, in the cameras' own coordinates


def one(g):
    path = T.OUT / "tables" / "movement" / f"{g.GAME_DATE}_{g.AWAY}_at_{g.HOME}.parquet"
    d = pd.read_parquet(path, columns=["PERIOD", "TIME_MS", "GAME_CLOCK", "SHOT_CLOCK", "TEAM_ID", "PLAYER_ID", "X", "Y", "Z"])
    p = C.plays(g.GAME_ID); p = p.assign(sec=C.clock(p.clock), order=np.arange(len(p))); s = p[p.actionType.isin(["Made Shot", "Missed Shot"])]
    team = d[d.PLAYER_ID > 0].drop_duplicates("PLAYER_ID").set_index("PLAYER_ID").TEAM_ID.to_dict(); shots, people = [], []
    for per, f in d.groupby("PERIOD"):
        q = s[s.period == per]
        if not len(q):
            continue
        b = f[f.PLAYER_ID == -1].drop_duplicates("TIME_MS").set_index("TIME_MS"); t = b.index.to_numpy(float) / 1000; clk = b.GAME_CLOCK.to_numpy(float); sc = b.SHOT_CLOCK.to_numpy(float)
        ball = b[["X", "Y", "Z"]].to_numpy(float); P = f[f.PLAYER_ID > 0].drop_duplicates(["TIME_MS", "PLAYER_ID"]).pivot(index="TIME_MS", columns="PLAYER_ID", values=["X", "Y"]).reindex(b.index)
        ids = P["X"].columns.to_numpy(); xy = np.stack([P["X"].to_numpy(float), P["Y"].to_numpy(float)], 2); tm = np.array([team[i] for i in ids])
        hd = np.linalg.norm(ball[:, None, :2] - HOOPS[None], axis=2); hoop = hd.argmin(1); near = (hd.min(1) < 1.6) & (ball[:, 2] > 9) & (ball[:, 2] < 12.5)
        start = np.flatnonzero(near & ~np.r_[False, near[:-1]])                       # each time the ball arrives at a rim
        start = start[np.r_[True, np.diff(t[start]) > .8]] if len(start) else start    # a ball bouncing on the rim arrives once
        for e in q.itertuples():
            row = dict(game=g.GAME_ID, date=g.GAME_DATE, action=e.actionNumber, order=e.order, period=per, sec=e.sec, team=e.teamId, shooter=e.personId, listed=float(e.shotDistance), three="3PT" in e.description, status="no rim")
            if e.personId not in ids:
                row["status"] = "shooter not seen"; shots.append(row); continue
            j = int(np.flatnonzero(ids == e.personId)[0]); best = None
            for k in start[(clk[start] >= e.sec - 1.5) & (clk[start] <= e.sec + 6)]:
                lo = np.searchsorted(t, t[k] - 3); w = np.arange(lo, k); gap = np.linalg.norm(ball[w, :2] - xy[w, j], axis=1)
                held = np.flatnonzero((gap < 2.5) & (ball[w, 2] < 11))                # last frame with the ball at the shooter
                if not len(held):
                    continue
                r = w[held[-1]]; far = float(np.linalg.norm(xy[r, j] - HOOPS[hoop[k]])); off = abs(far - e.shotDistance)
                if best is None or off < best[0]:
                    best = (off, r, k, far)
            if best is None:
                shots.append(row); continue
            off, r, k, far = best; h = HOOPS[hoop[k]]; way = 1 if hoop[k] == 0 else -1
            seen = np.flatnonzero(np.isfinite(xy[r]).all(1) & np.isfinite(xy[k]).all(1)); mine = tm[seen] == e.teamId
            row.update(release=t[r], flight=t[k] - t[r], distance=far, clock=clk[r], late=clk[k] - e.sec, shot_clock=sc[r], frames=(k - r + 1) / max((t[k] - t[r]) * 25, 1), sx=(xy[r, j, 0] - h[0]) * way, sy=(xy[r, j, 1] - h[1]) * way,
                       status="ok" if mine.sum() == 5 and (~mine).sum() == 5 else "not ten players")
            shots.append(row)
            if row["status"] == "ok":
                m = np.searchsorted(t, t[r] + .6); m = min(m, len(t) - 1); b4 = max(np.searchsorted(t, t[r] - .4), 0); b4 = b4 if t[r] - t[b4] < .6 else r      # a gap in the pictures: no speed
                for i in seen:
                    z = [((xy[a, i] - h) * way) for a in (r, m, k, b4)]
                    people.append((g.GAME_ID, e.actionNumber, int(ids[i]), int(tm[i] == e.teamId), int(i == j), *z[0], *z[1], *z[2], *z[3]))
    return shots, people


def main():
    s = C.schedule(); bad = {f.stem for f in (C.HERE / "cameras").glob("*.bad")}; s = s[s.GAME_ID.notna() & ~s.GAME_ID.isin(bad)]
    with Pool(4) as pool:
        r = pool.map(one, [SimpleNamespace(**x) for x in s[["GAME_ID", "GAME_DATE", "HOME", "AWAY"]].to_dict("records")], chunksize=4)
    OUT.mkdir(parents=True, exist_ok=True)
    a = pd.DataFrame([x for q in r for x in q[0]]); a.to_parquet(OUT / "shots.parquet", index=False)
    pd.DataFrame([x for q in r for x in q[1]], columns=["game", "action", "player", "offense", "shooter", "x0", "y0", "xm", "ym", "x1", "y1", "xb", "yb"]).to_parquet(OUT / "players.parquet", index=False)
    print(len(s), "games,", len(a), "field goal tries"); print(a.status.value_counts().to_string())


if __name__ == "__main__":
    main()
