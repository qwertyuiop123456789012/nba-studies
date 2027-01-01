"""Step 2 of the crash study: what happened after each field goal try, from NBA.com's play-by-play. It never reads player positions.

python3 outcomes.py       writes <out>/after.parquet and prints the checks

A TRIP is a run of plays by one team: its shots, turnovers, free throws and rebounds. It ends when the other team has the ball, when a
shot goes in (after any free throw that belongs to it), or when the period ends. For each try by team O:
  second   points O still scores on the same trip after a miss
  next     points the other team scores on the trip that follows (0 if the period ends first)
  quick    the part of `next` scored in the first 7 seconds of that trip
  oreb     O had the ball again after the miss
  net      second - next. The points of the try itself are never counted
Technical free throws belong to no trip and are left out.
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "tracking"))
import camera_match as C      # noqa: E402

OUT = Path("~/nba-reruns/06-crash-cost").expanduser()


def trips(p, teams):
    """The plays that show who has the ball, with a trip number and the points of each."""
    p = p.reset_index(drop=True); d = p.description.fillna(""); a = p.actionType; own = p.teamId.where(p.teamId > 0, p.personId)
    tech = (a == "Free Throw") & p.subType.str.contains("Technical"); shot = a.isin(["Made Shot", "Missed Shot"]); ft = (a == "Free Throw") & ~tech
    lead = ft & p.subType.str.contains(r"[12] of [23]") & ~p.subType.str.contains("2 of 2|3 of 3")                  # not the last of its trip to the line
    dead = (a == "Rebound") & lead.shift(1, fill_value=False)                                                       # the "team rebound" after it means nothing
    keep = (shot | ft | (a == "Turnover") | (a == "Rebound")) & ~dead & own.isin(teams)
    q = p[keep].assign(own=own[keep], row=np.flatnonzero(keep), sec=C.clock(p.clock)[keep])
    good = (q.actionType == "Made Shot") | ((q.actionType == "Free Throw") & ~q.description.str.startswith("MISS"))
    q["pts"] = np.where(q.actionType == "Made Shot", np.where(q.description.str.contains("3PT"), 3, 2), 1) * good
    nxt = q.shift(-1); same = (nxt.own == q.own) & (nxt.period == q.period)
    andone = (q.actionType == "Made Shot") & (nxt.actionType == "Free Throw") & same & (nxt.subType == "Free Throw 1 of 1")
    q["andone"] = andone; q["ends"] = ~same | ((q.actionType == "Made Shot") & ~andone) | (q.actionType == "Turnover")
    q["trip"] = q.ends.shift(1, fill_value=False).cumsum()
    return q


def one(a):
    gid, home, away, ptsh, ptsa = a; p = C.plays(gid); q = trips(p, (home, away)); T = q.groupby("trip").agg(own=("own", "first"), period=("period", "first"), t0=("sec", "first")); rows = []
    run = {home: 0, away: 0}; before = []
    tech = p[(p.actionType == "Free Throw") & p.subType.str.contains("Technical") & ~p.description.str.startswith("MISS")].groupby("teamId").size()
    for o, v in zip(q.own, q.pts):
        before.append((run[home], run[away])); run[o] += v
    q["bh"], q["ba"] = zip(*before); ends = q.groupby("trip").sec.last()                                             # the next trip starts when this one ends
    Q = dict(tuple(q.groupby("trip")))
    for e in q[q.actionType.isin(["Made Shot", "Missed Shot"])].itertuples():
        mine = Q[e.trip]; rest = mine[mine.row > e.row]; miss = e.actionType == "Missed Shot"; n = Q.get(e.trip + 1); ok = n is not None and n.period.iloc[0] == e.period
        follows = "opponent" if ok and n.own.iloc[0] != e.own else "same team" if ok else "period ends"
        use = n if follows == "opponent" else None; nx = 0 if use is None else use.pts.sum(); qk = 0 if use is None else use.pts[use.sec >= ends[e.trip] - 7].sum()
        first = rest.iloc[0] if len(rest) else None; oreb = bool(miss and first is not None)
        up = (e.bh - e.ba) * (1 if e.own == home else -1)
        rows.append((gid, e.actionNumber, e.own, away if e.own == home else home, e.own == home, e.period, e.sec, int(not miss), bool(e.andone), oreb, rest.pts.sum() if miss else 0, nx, qk, follows, up))
    err = (run[home] + tech.get(home, 0) - ptsh, run[away] + tech.get(away, 0) - ptsa)
    return rows, (gid, *err, len(T), (T.own.shift() == T.own).sum())


if __name__ == "__main__":
    s = C.schedule(); s = s[s.GAME_ID.notna()]
    with Pool(6) as pool:
        r = pool.map(one, list(s[["GAME_ID", "TEAM_ID_H", "TEAM_ID_A", "PTS_H", "PTS_A"]].itertuples(name=None, index=False)))
    d = pd.DataFrame([x for q in r for x in q[0]], columns=["game", "action", "team", "opp", "home", "period", "sec", "made", "andone", "oreb", "second", "next", "quick", "follows", "lead"]); d["net"] = d.second - d.next
    m = d.sec / 60; L = d.lead.abs(); d["garbage"] = (d.period == 4) & (((L >= 25) & (m > 9)) | ((L >= 20) & m.between(6, 9)) | ((L >= 15) & (m < 6)))
    d.to_parquet(OUT / "after.parquet", index=False); g = pd.DataFrame([x[1] for x in r], columns=["game", "h", "a", "trips", "repeat"])
    print("games", len(g), "points add up in", ((g.h == 0) & (g.a == 0)).sum(), "trips per team-game", round(g.trips.mean() / 2, 1), "share of trips that follow one by the same team", round(g["repeat"].sum() / g.trips.sum(), 4))
    k = d[~d.garbage & ~d.andone]; x = k[k.made == 0]; print(k.follows.value_counts(normalize=True).round(4).to_dict())
    print("misses", len(x), "OREB", round(x.oreb.mean(), 4), "swing", round(x.net[x.oreb].mean() - x.net[~x.oreb].mean(), 3), "| points on the next trip after a make", round(k.next[k.made == 1].mean(), 3), "after a defensive rebound", round(x.next[~x.oreb].mean(), 3))
