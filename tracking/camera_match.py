"""Data check for paper B (docs/rebounding-series-plan.md): how many 2015-16 camera games can be matched to complete play-by-play?

It counts and matches. It never links where players stood to who got a rebound or to points, so it opens no result.

python3 tracking/camera_match.py plays           get NBA.com's play-by-play for every camera game, and check it against the box score
python3 tracking/camera_match.py cameras 12      check the camera files of 12 games spread over the season (0 = all, about 3.8 GB to download)
python3 tracking/camera_match.py fetch 0/3       only download every third camera file, from the first. Run 1/3 and 2/3 beside it to go faster. The same works after cameras 0
python3 tracking/camera_match.py count           the summary

Everything lands in data/tracking/camera_match/, which git ignores.
"""
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracking as T      # noqa: E402

HERE = T.OUT / "camera_match"
BOX = ["PTS", "FGA", "FGM", "FTA", "FTM", "OREB", "DREB"]


def schedule():
    """The camera games with NBA.com's game number and box score."""
    log = T.tables(T._saved("camera_match", "LeagueGameLog", dict(Counter=0, Direction="ASC", LeagueID="00", PlayerOrTeam="T", Season="2015-16", SeasonType="Regular Season", Sorter="DATE", DateFrom="", DateTo="")))["LeagueGameLog"]
    home = log[log.MATCHUP.str.contains(" vs. ")]; away = log[log.MATCHUP.str.contains(" @ ")]
    keep = ["GAME_ID", "GAME_DATE", "TEAM_ABBREVIATION", "TEAM_ID", *BOX]
    g = home[keep].merge(away[["GAME_ID", "TEAM_ABBREVIATION", "TEAM_ID", *BOX]], on="GAME_ID", suffixes=("_H", "_A"))
    cam = T.movement_games()
    m = cam.merge(g, left_on=["GAME_DATE", "HOME", "AWAY"], right_on=["GAME_DATE", "TEAM_ABBREVIATION_H", "TEAM_ABBREVIATION_A"], how="left")
    return m


def plays(gid):
    return pd.DataFrame(T._saved("camera_match", "PlayByPlayV3", dict(GameID=gid, StartPeriod=0, EndPeriod=0))["game"]["actions"])


def clock(s):
    m = s.str.extract(r"PT(\d+)M([\d.]+)S").astype(float)
    return m[0] * 60 + m[1]


def tally(p, team):
    """Box score totals added up from the plays."""
    q = p[p.teamId == team]; shot = q.actionType.isin(["Made Shot", "Missed Shot"]); ft = q.actionType == "Free Throw"; made = q.actionType == "Made Shot"
    ftm = ft & ~q.description.str.startswith("MISS"); three = q.description.str.contains("3PT"); reb = q[(q.actionType == "Rebound") & (q.personId > 0) & (q.personId < 1610612737)]
    last = reb.assign(o=reb.description.str.extract(r"Off:(\d+)")[0].astype(float), d=reb.description.str.extract(r"Def:(\d+)")[0].astype(float)).groupby("personId")[["o", "d"]].max().sum()
    return dict(PTS=int(2 * made.sum() + (made & three).sum() + ftm.sum()), FGA=int(shot.sum()), FGM=int(made.sum()), FTA=int(ft.sum()), FTM=int(ftm.sum()), OREB=int(last.o), DREB=int(last.d))


def check_plays():
    s = schedule(); print(len(s), "camera games,", s.GAME_ID.notna().sum(), "found in the season's game list"); rows = []
    for n, g in enumerate(s[s.GAME_ID.notna()].itertuples()):
        p = plays(g.GAME_ID); r = dict(GAME_ID=g.GAME_ID, plays=len(p))
        for side, team in (("H", g.TEAM_ID_H), ("A", g.TEAM_ID_A)):
            for k, v in tally(p, team).items():
                r[f"{k}_{side}"] = v - getattr(g, f"{k}_{side}")
        rows.append(r)
        if n % 50 == 0:
            print(n, flush=True)
    HERE.mkdir(parents=True, exist_ok=True); pd.DataFrame(rows).to_csv(HERE / "plays.csv", index=False)


HOOPS = np.array([[5.25, 25.0], [88.75, 25.0]])


LATE = 5      # scorekeepers often log a shot a few seconds after the ball gets there. At 3 seconds, many good shots were missed


def one_game(g):
    """One row per field goal try: do the cameras cover it, and does the ball reach the rim when the play-by-play says?"""
    path = T.OUT / "tables" / "movement" / f"{g.GAME_DATE}_{g.AWAY}_at_{g.HOME}.parquet"
    d = pd.read_parquet(path); p = plays(g.GAME_ID); s = p[p.actionType.isin(["Made Shot", "Missed Shot"])].copy(); s["sec"] = clock(s.clock)
    f = d.groupby(["PERIOD", "TIME_MS"], sort=True).agg(clock=("GAME_CLOCK", "first"), n=("PLAYER_ID", "size")).reset_index()
    b = d[d.PLAYER_ID == -1].drop_duplicates(["PERIOD", "TIME_MS"]).set_index(["PERIOD", "TIME_MS"])[["X", "Y", "Z"]]
    f = f.join(b, on=["PERIOD", "TIME_MS"]); xy = f[["X", "Y"]].to_numpy(float); near = np.min(np.linalg.norm(xy[:, None] - HOOPS[None], axis=2), axis=1); f["rim"] = (near < 2) & f.Z.between(8.5, 12)
    on = d[d.PLAYER_ID > 0].groupby("PERIOD").PLAYER_ID.unique().to_dict(); rows = []
    for q in s.itertuples():
        x = f[(f.PERIOD == q.period) & f.clock.between(q.sec - 1, q.sec + 3)]; full = x[x.n == 11]
        hit = f[(f.PERIOD == q.period) & f.clock.between(q.sec - 1, q.sec + LATE) & f.rim]
        later = f[(f.PERIOD == q.period) & f.clock.between(q.sec - 9, q.sec - 1)]
        rows.append(dict(GAME_ID=g.GAME_ID, camera_id=d.GAME_ID.iloc[0], period=q.period, sec=q.sec, made=q.actionType == "Made Shot", seconds_seen=full.clock.round(1).nunique() / 10, rim=len(hit) > 0,
                         gap=float(hit.clock.max() - q.sec) if len(hit) else np.nan, shooter=q.personId in on.get(q.period, []), next_seen=later[later.n == 11].clock.round(1).nunique() / 10, time_left=q.sec))
    return pd.DataFrame(rows)


def part(s, share):
    """Share "1/3" is every third game, starting from the second."""
    i, k = map(int, share.split("/")); return s.iloc[i::k]


def fetch(share="0/1"):
    """Download only. A failed download is tried again, and never counted as a broken file here."""
    s = schedule(); s = part(s[s.GAME_ID.notna()], share); lost = []
    for i, g in enumerate(s.itertuples()):
        for wait in (5, 20, 60, None):
            try:
                T.movement(g.GAME_DATE, g.HOME, 1); break
            except Exception as e:      # noqa: BLE001
                why = f"{type(e).__name__}: {str(e)[:150]}"
                if wait is None:
                    lost.append(g.GAME_ID); print(g.GAME_ID, "FAILED", why, flush=True)
                else:
                    time.sleep(wait)
        if i % 20 == 0:
            print(i, "of", len(s), flush=True)
    print("done", len(s) - len(lost), "failed", lost, flush=True)


def check_cameras(n, share="0/1"):
    s = schedule(); s = s[s.GAME_ID.notna()].reset_index(drop=True); pick = s if n == 0 else s.iloc[np.linspace(0, len(s) - 1, n).round().astype(int)]; pick = part(pick, share)
    out = HERE / "cameras"; out.mkdir(parents=True, exist_ok=True)
    for i, g in enumerate(pick.itertuples()):
        f = out / f"{g.GAME_ID}.csv"
        if f.exists():
            continue
        try:
            T.movement(g.GAME_DATE, g.HOME, 1); one_game(g).to_csv(f, index=False); print(i, g.GAME_ID, "ok", flush=True)
        except Exception as e:      # noqa: BLE001  a broken file is one of the things being counted
            (out / f"{g.GAME_ID}.bad").write_text(f"{type(e).__name__}: {e}"); print(i, g.GAME_ID, "BAD", type(e).__name__, str(e)[:120], flush=True)


def count():
    """The summary. A game is complete if its plays add up to the box score for both teams, by the rule of study 04 and exactly."""
    s = schedule(); p = pd.read_csv(HERE / "plays.csv", dtype={"GAME_ID": str}); off = lambda ks, lim: (p[[f"{k}_{x}" for k in ks for x in "HA"]].abs() <= lim).all(axis=1)
    print("camera files", len(s), "| in the season's game list", s.GAME_ID.notna().sum(), "| not found:", s[s.GAME_ID.isna()][["GAME_DATE", "AWAY", "HOME"]].agg(" ".join, axis=1).tolist())
    ok = off(["PTS"], 2) & off(["OREB"], 2); print("play-by-play within 2 points and 2 offensive rebounds (study 04's rule):", ok.sum(), "of", len(p)); print("every total exact:", off(BOX, 0).sum())
    for k in BOX:
        print(f"  {k}: exact in {off([k], 0).sum()}, worst miss {int(p[[k + '_H', k + '_A']].abs().max().max())}")
    m = s[s.GAME_ID.isin(p.GAME_ID)]; good = m[m.GAME_ID.isin(p.GAME_ID[ok])]
    live = lambda x: (good[f"FGA_{x}"] - good[f"FGM_{x}"]).sum()
    print("in the complete games: missed field goals", int(live("H") + live("A")), "| made", int((good.FGM_H + good.FGM_A).sum()), "| teams", len(set(good.HOME) | set(good.AWAY)), "| from", good.GAME_DATE.min(), "to", good.GAME_DATE.max())
    n = pd.concat([good.HOME, good.AWAY]).value_counts(); print("games per team: fewest", n.min(), n.idxmin(), "| most", n.max(), n.idxmax())
    files = sorted((HERE / "cameras").glob("*.csv")); bad = sorted((HERE / "cameras").glob("*.bad"))
    if files:
        c = pd.concat([pd.read_csv(f, dtype={"GAME_ID": str}) for f in files]); full = (c.seconds_seen >= 3) & c.rim & c.shooter
        print("camera files opened", len(files) + len(bad), "| unreadable", len(bad), "| wrong game inside", c[c.GAME_ID.astype(int) != c.camera_id.astype(int)].GAME_ID.nunique())
        print(f"shots {len(c)}: all ten players and ball seen around the shot {100 * (c.seconds_seen >= 3).mean():.1f}%, ball found at the rim {100 * c.rim.mean():.1f}%, shooter on the floor {100 * c.shooter.mean():.1f}%, all three {100 * full.mean():.1f}%")
        print("  all three, by result of the shot:", (100 * full.groupby(c.made).mean()).round(1).rename({True: "made", False: "missed"}).to_dict(), "| next 8 seconds seen as well (6 or more):", f"{100 * (full & (c.next_seen >= 6))[c.time_left > 10].mean():.1f}%")
        g = full.groupby(c.GAME_ID).mean(); print(f"  by game: worst {100 * g.min():.0f}%, middle {100 * g.median():.0f}%, games under 70%: {(g < .7).sum()}")
        both = c.GAME_ID.isin(p.GAME_ID[ok]); after = c.next_seen >= 6
        print("USABLE: games", c[both].GAME_ID.nunique(), "| shots seen in full:", int((full & both & ~c.made).sum()), "missed,", int((full & both & c.made).sum()), "made | and the next 8 seconds too:", int((full & after & both & ~c.made).sum()), "missed,", int((full & after & both & c.made).sum()), "made")
        print("  why the rest are lost: players or ball not seen", int((c.seconds_seen < 3).sum()), "| ball never found at the rim (blocks and air balls are here too)", int(((c.seconds_seen >= 3) & ~c.rim).sum()), "| shooter not listed", int((full.eq(False) & (c.seconds_seen >= 3) & c.rim).sum()))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "plays":
        check_plays()
    elif what == "cameras":
        check_cameras(int(sys.argv[2]) if len(sys.argv) > 2 else 12, *sys.argv[3:4])
    elif what == "fetch":
        fetch(*sys.argv[2:3])
    elif what == "count":
        count()
    else:
        print(__doc__)
