"""Who was on the floor for every live miss, from substitutions in the play-by-play. One row per miss, with five players a side.

python3 oncourt.py            2012-13 to 2026-27, writes <out>/floor_YYYY.parquet. 2026-27 stops at 2026-12-25 unless --after is given
python3 oncourt.py --after    2026-27 only, all games in the file, for the locked test

A player is on from a substitution in to a substitution out. In a period where he is never substituted, he is on if he appears in a play.
A miss is kept only if exactly five players are found for each team. Every rebound goes to the player the play-by-play names.
Uses study 04's list of live misses (build.py), so a miss means the same thing in both studies.
"""
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "studies/04-rebounding-value/code"))
import build as bld      # noqa: E402

DATA = Path("~/nba-reruns/04-rebounding-value/data").expanduser(); OUT = Path("~/nba-reruns/07-rebound-credit").expanduser()
IDS = ["athlete_id_1", "athlete_id_2", "athlete_id_3"]; LAST_OPEN = "2026-12-25"


def season(a):
    y, after = a; bld.COLS = list(dict.fromkeys(bld.COLS + IDS + ["is_substitution"])); d = bld.load(DATA, y).reset_index(drop=True)
    m = pd.read_parquet(DATA / f"built/miss_{y}.parquet"); g = d.game_id.astype(np.int64).to_numpy(); per = d.period_number.to_numpy(int); m["game_id"] = m.game_id.astype(np.int64)
    assert (g[m.row.to_numpy()] == m.game_id.to_numpy()).all()
    if y == 2027 and not after:
        m = m[m.date <= LAST_OPEN]
    A = np.nan_to_num(d[IDS].to_numpy(float), nan=0).astype(np.int64); sub = (d.is_substitution == True).to_numpy(); team = d.team_id.fillna(0).to_numpy(np.int64)      # noqa: E712
    who = d.rebound_player_id.fillna(0).to_numpy(np.int64); miss_at = {}
    for r in m.row.to_numpy():
        miss_at.setdefault(g[r], set()).add(r)
    floor = {}
    for gm, ix in pd.Series(np.arange(len(d))).groupby(g).indices.items():
        if gm not in miss_at:
            continue
        votes = {}                                                        # which team a player is on: most of his plays
        for k in ix:
            if team[k]:
                for i in (A[k] if sub[k] else A[k, :1]):
                    if i:
                        votes.setdefault(i, Counter())[team[k]] += 1
        club = {i: c.most_common(1)[0][0] for i, c in votes.items()}
        for p in np.unique(per[ix]):
            q = ix[per[ix] == p]; first, seen = {}, set()
            for k in q:
                if sub[k]:
                    for i, on in ((A[k, 0], False), (A[k, 1], True)):     # the first name comes in, the second goes out
                        if i:
                            first.setdefault(i, on)
                else:
                    seen.update(i for i in A[k] if i)
            on = {i for i, v in first.items() if v} | {i for i in seen if i not in first}; on = {i for i in on if i in club}
            for k in q:
                if sub[k]:
                    on.discard(A[k, 1])
                    if A[k, 0] in club:
                        on.add(A[k, 0])
                elif k in miss_at[gm]:
                    floor[k] = [(i, club[i]) for i in on]
    rows = []
    for r in m.itertuples():
        f = floor.get(r.row, []); o = sorted(i for i, c in f if c == r.team); e = sorted(i for i, c in f if c == r.opp); ok = len(o) == 5 and len(e) == 5
        rows.append((*(o if ok else [0] * 5), *(e if ok else [0] * 5), ok, who[int(r.reb_row)] if r.named else 0))
    f = pd.DataFrame(rows, columns=[f"o{i}" for i in range(5)] + [f"d{i}" for i in range(5)] + ["ok", "who"], index=m.index)
    f = pd.concat([m[["season", "game_id", "date", "team", "opp", "period", "secs", "kind", "dist", "oreb", "named", "garbage", "row"]], f], axis=1)
    side = np.where(f.oreb, f[[f"o{i}" for i in range(5)]].eq(f.who, axis=0).any(axis=1), f[[f"d{i}" for i in range(5)]].eq(f.who, axis=0).any(axis=1))
    f["who_on"] = side; OUT.mkdir(parents=True, exist_ok=True); f.to_parquet(OUT / (f"floor_{y}{'_after' if after else ''}.parquet"), index=False); u = f[f.ok]
    return y, len(f), round(f.ok.mean(), 3), round(u.who_on[u.named].mean(), 4)


if __name__ == "__main__":
    after = "--after" in sys.argv
    with Pool(4) as pool:
        for r in pool.imap(season, [(2027, True)] if after else [(y, False) for y in range(2013, 2028)]):
            print("season %d  live misses %d  five and five found %.3f  the named rebounder is one of them %.4f" % r, flush=True)
