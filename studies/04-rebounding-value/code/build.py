"""Rebuild every live miss, who got the rebound and what came next, from the raw play-by-play.

Follows "Definitions" and step 1 of the locked plan. Writes two tables per season to <data>/built:
  miss_YYYY   one row per live miss with a rebound
  poss_YYYY   one row per possession
Points are carried in the tables but nothing here adds them up. check_rebounds.py checks the rebounds first.

Five quirks of the files, found by checking against box scores before any points were added up:
  1. 2006-07 to 2011-12: a team rebound by the defense carries the SHOOTING team's id. The play type is right, so it is used.
  2. Mostly 2012-13 to 2016-17: on a tip-in, the offensive rebound is listed after the tip. It is moved back before it.
  3. A few baskets, mostly in 2012-13, sit under another play type. They are read from the text.
  4. More and more long misses do not say "three point" in the text. Any shot from 24 feet or more is a three.
  5. At the buzzer the files log a team rebound that never happened. "No time left" here means a clock of 0, or a team
     rebound that is the last play of a period with 1 second or less left (older seasons round to whole seconds).

Run: python3 build.py ~/nba-reruns/04-rebounding-value/data [first year] [last year]
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

COLS = ["game_id", "season_type", "game_date", "game_play_number", "period_number", "start_quarter_seconds_remaining",
        "home_team_id", "away_team_id", "home_score", "away_score", "team_id", "type_text", "text", "is_field_goal",
        "is_missed_shot", "is_free_throw", "ft_number", "ft_attempts", "ft_kind", "ft_trip_kind", "is_rebound",
        "is_offensive_rebound", "rebound_player_id", "is_turnover", "scoring_play", "score_value", "shot_distance",
        "possession_number", "offense_team_id", "possession_start_type", "seconds_into_possession", "is_garbage_time"]
CUP_FINALS = {"2023-12-09", "2024-12-17", "2025-12-16", "2026-12-11"}       # do not count as regular season games. See drop_games
KINDS = ["rim", "other two", "three", "free throw"]
RIM_WORDS = "Layup|Dunk|Tip|Finger|Alley"


def next_true(flag):
    """For each row, the position of the next later row where flag is true (len(flag) if none)."""
    n = len(flag); at = np.where(flag, np.arange(n), n)
    return np.r_[np.minimum.accumulate(at[::-1])[::-1][1:], n]


def garbage(period, secs, lead):
    """The plan's rule: fourth quarter, 25+ with over 9 minutes left, 20+ with 6 to 9, 15+ with under 6."""
    return (period == 4) & (((secs > 540) & (lead >= 25)) | ((secs <= 540) & (secs >= 360) & (lead >= 20)) | ((secs < 360) & (lead >= 15)))


def load(data, y):
    d = pd.read_parquet(Path(data) / f"pbp_{y}.parquet", columns=COLS)
    d = d[d.season_type == 2]
    g = d.drop_duplicates("game_id"); n = pd.concat([g.home_team_id, g.away_team_id]).value_counts()
    real = set(n[n > 8].index)                                 # drops All-Star games
    d = d[d.home_team_id.isin(real) & d.away_team_id.isin(real)]
    d = d.sort_values(["game_id", "game_play_number"], kind="stable").reset_index(drop=True)
    return d.iloc[tip_order(d)].reset_index(drop=True)


def tip_order(d):
    """Row order with each late tip-in rebound moved to just before its tip."""
    n = len(d); T = lambda c: (d[c] == True).to_numpy()   # noqa: E712
    shot = T("is_field_goal"); ft = T("is_free_throw"); miss = (shot & T("is_missed_shot")) | (ft & d.text.fillna("").str.contains("misses").to_numpy())
    ob = T("is_rebound") & T("is_offensive_rebound"); team = d.team_id.fillna(-1).to_numpy(int)
    game, per, secs = d.game_id.to_numpy(), d.period_number.to_numpy(), d.start_quarter_seconds_remaining.fillna(0).to_numpy(float)
    o = np.arange(n)
    for i in np.flatnonzero(ob[2:]) + 2:                       # left to right, so chains of tips are put right one by one
        a, b, c = o[i - 2], o[i - 1], o[i]
        if miss[a] and shot[b] and not ft[b] and team[a] == team[b] == team[c] and game[a] == game[c] and per[a] == per[c] and abs(secs[b] - secs[c]) <= 1:
            o[i - 1], o[i] = c, b
    return o


def season(args):
    data, y = args
    d = load(data, y); n = len(d); T = lambda c: (d[c] == True).to_numpy()   # noqa: E712
    text, kind_text = d.text.fillna(""), d.type_text.fillna("")
    game, per = d.game_id.to_numpy(), d.period_number.to_numpy()
    secs = d.start_quarter_seconds_remaining.fillna(0).to_numpy(float)
    team = d.team_id.fillna(-1).to_numpy(int); home, away = d.home_team_id.to_numpy(int), d.away_team_id.to_numpy(int)
    other = np.where(team == home, away, home)
    made = text.str.contains(r"\bmakes\b", regex=True).to_numpy()
    ft = T("is_free_throw") | (made & text.str.contains("makes .*free throw").to_numpy())
    reb = T("is_rebound")                                      # a few rows are a rebound and a basket in one: they count as both
    fg = (T("is_field_goal") | made) & ~ft & ~reb
    miss_word = text.str.contains("misses").to_numpy()
    last_ft = ft & (d.ft_kind == "regular").to_numpy() & (d.ft_number == d.ft_attempts).to_numpy() & (d.ft_trip_kind != "away_from_play").to_numpy()
    live = (fg & T("is_missed_shot")) | (last_ft & miss_word)
    # the first rebound after the miss, before any other shot, free throw, turnover or change of period
    new = np.r_[True, (game[1:] != game[:-1]) | (per[1:] != per[:-1])]
    stop = fg | ft | T("is_turnover") | new
    nr, ns = next_true(reb), next_true(stop)
    m = np.flatnonzero(live & (nr < ns)); r = nr[m]
    named = d.rebound_player_id.notna().to_numpy()
    over = np.r_[new[1:], True] | np.r_[kind_text.str.contains("End Period|End Game").to_numpy()[1:], True]      # last play of its period
    buzzer = ~named & ((secs <= 0) | ((secs <= 1) & over))
    keep = ~buzzer[r] & (team[m] > 0) & (team[r] > 0) & ((team[r] == team[m]) | (team[r] == other[m]))
    lost = dict(season=y, live=int(live.sum()), no_rebound=int((live & ~(nr < ns)).sum()), no_time_left=int((~keep).sum()))
    m, r = m[keep], r[keep]
    says_off = T("is_offensive_rebound")
    oreb = np.where(named[r], team[r] == team[m], says_off[r])
    # points so far, by side, after each row
    val = d.score_value.fillna(0).to_numpy(float)
    val = np.where(val > 0, val, np.where(text.str.contains("makes .*three point", regex=True).to_numpy(), 3, 2))
    pts = np.where(T("scoring_play") | made, np.where(ft, 1, val), 0.)
    ph, pa = np.cumsum(pts * (team == home)), np.cumsum(pts * (team == away))
    upto = lambda c, i: np.where(i > 0, c[np.maximum(i - 1, 0)], 0.)          # points before row i
    # possessions: runs of the file's possession number inside a game
    num = d.possession_number.to_numpy(float); num = pd.Series(num).groupby(game).ffill().fillna(-1).to_numpy()
    start = np.flatnonzero(np.r_[True, (game[1:] != game[:-1]) | (num[1:] != num[:-1])])
    end = np.r_[start[1:], n] - 1
    pid = np.repeat(np.arange(len(start)), end - start + 1)
    off = d.offense_team_id.fillna(-1).to_numpy(int)[start]
    own = lambda i, j, t: np.where(t == home[i], ph[j] - upto(ph, i), pa[j] - upto(pa, i))     # points of team t in rows i..j
    # what followed each miss
    P = pid[r]; opp = other[m]
    late = ~oreb & (off[P] != opp) & (P + 1 < len(start))      # quirk 1: the other team's possession starts on a later row
    Q = np.minimum(P + 1, len(start) - 1); late &= (game[start[Q]] == game[r]) & (per[end[Q]] == per[r]) & (off[Q] == opp)
    P = np.where(late, Q, P); e1 = end[P]
    nxt = np.minimum(P + 1, len(start) - 1); s2 = start[nxt]
    ok2 = (P + 1 < len(start)) & (game[s2] == game[r]) & (per[end[nxt]] == per[r]) & (off[nxt] != off[P])
    last = np.where(oreb, np.where(ok2, end[nxt], e1), e1)
    own_pts = own(r, e1, team[m]); opp_pts = own(r, e1, opp)
    net = own(r, last, team[m]) - own(r, last, opp)
    # early points: scored in the first 7 seconds of the possession
    el = d.seconds_into_possession.to_numpy(float); quick = pts * (el <= 7)
    qh, qa = np.cumsum(quick * (team == home)), np.cumsum(quick * (team == away))
    ownq = lambda i, j, t: np.where(t == home[i], qh[j] - upto(qh, i), qa[j] - upto(qa, i))
    # lead before each row, from the running points rebuilt here
    lead = np.abs((ph - np.repeat(upto(ph, np.flatnonzero(np.r_[True, game[1:] != game[:-1]])), np.diff(np.r_[np.flatnonzero(np.r_[True, game[1:] != game[:-1]]), n])))
                  - (pa - np.repeat(upto(pa, np.flatnonzero(np.r_[True, game[1:] != game[:-1]])), np.diff(np.r_[np.flatnonzero(np.r_[True, game[1:] != game[:-1]]), n]))))
    before = np.where(np.r_[True, game[1:] != game[:-1]], 0, np.r_[0, lead[:-1]])
    gt, gt_file = garbage(per, secs, before), T("is_garbage_time")
    three = text.str.contains("three point", case=False).to_numpy() | text.str.contains(r"\b3-?pt|three-point", case=False, regex=True).to_numpy()
    dist = d.shot_distance.to_numpy(float); three |= fg & (dist >= 24)          # the line is 22 to 23.75 feet away, so 24 or more is a three
    word = kind_text.str.contains(RIM_WORDS, case=False).to_numpy()
    kind = np.where(ft, 3, np.where(three, 2, np.where(dist <= 4, 0, 1)))
    kind_w = np.where(ft, 3, np.where(three, 2, np.where(word, 0, 1)))
    date = d.game_date.astype(str).str[:10].to_numpy()
    miss = pd.DataFrame(dict(season=y, game_id=game[m], date=date[m], team=team[m], opp=opp, period=per[m], secs=secs[m], kind=kind[m], kind_words=kind_w[m],
                             dist=dist[m], oreb=oreb, named=named[r], garbage=gt[m], garbage_file=gt_file[m], own_pts=own_pts, opp_pts=opp_pts,
                             opp_quick=ownq(r, e1, opp), net=net, row=m, reb_row=r, team_dreb=~oreb & ~named[r], right_side=off[P] == np.where(oreb, team[m], opp)))
    # possessions
    firstO = next_true(reb & T("is_offensive_rebound")); fo = np.minimum(np.where(reb[start] & T("is_offensive_rebound")[start], start, firstO[start]), end + 1)
    from_team_reb = np.zeros(len(start), bool); from_team_reb[P[~oreb & ~named[r]]] = True      # began with a team rebound by the defense
    poss = pd.DataFrame(dict(season=y, game_id=game[start], date=date[start], team=off, opp=np.where(off == home[start], away[start], home[start]), period=per[start],
                             secs=secs[start], start_type=d.possession_start_type.fillna("none").to_numpy()[start], garbage=gt[start], garbage_file=gt_file[start],
                             pts=own(start, end, off), quick=ownq(start, end, off), first_pts=np.where(fo > start, own(start, np.maximum(fo - 1, start), off), 0.),
                             from_team_reb=from_team_reb))
    poss = poss[(poss.team > 0) & (num[start] > 0)]
    final = pd.DataFrame(dict(game_id=game, home=home, away=away, ph=pts * (team == home), pa=pts * (team == away), sh=d.home_score, sa=d.away_score)).groupby("game_id").agg(
        home=("home", "first"), away=("away", "first"), ph=("ph", "sum"), pa=("pa", "sum"), sh=("sh", "max"), sa=("sa", "max")).reset_index()
    final["season"] = y; final["date"] = final.game_id.map(dict(zip(game, date)))
    # every player-credited offensive rebound in the file, to set beside the box score
    pr = pd.DataFrame(dict(game_id=game, team=team))[reb & says_off & named].groupby(["game_id", "team"]).size().rename("pbp_oreb").reset_index()
    if y == 2027:                                              # plan: from 2026-27 only rebounds and misses are read
        miss = miss.drop(columns=["own_pts", "opp_pts", "opp_quick", "net"]); poss = poss.drop(columns=["pts", "quick", "first_pts"])
    out = Path(data) / "built"; out.mkdir(exist_ok=True)
    for nm, t in (("miss", miss), ("poss", poss), ("game", final), ("credited", pr)):
        t.to_parquet(out / f"{nm}_{y}.parquet", index=False)
    return lost


if __name__ == "__main__":
    data = Path(sys.argv[1]).expanduser(); a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (2007, 2023)
    with Pool(5) as pool:
        r = pd.DataFrame(pool.map(season, [(str(data), y) for y in range(a, b + 1)], chunksize=1))
    print("Live misses, and those left out (no rebound before play moved on, or a team rebound with no time left)"); print(r.to_string(index=False))
