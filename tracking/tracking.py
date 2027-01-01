"""Download NBA tracking data into tables. README.md in this folder explains it in plain words.

    python3 tracking/tracking.py list                                  what you can get
    python3 tracking/tracking.py check                                 can this computer reach NBA.com?
    python3 tracking/tracking.py get drives --seasons 2022-23          download one table
    python3 tracking/tracking.py show drives --seasons 2022-23         look at it
    python3 tracking/tracking.py size                                  how much is on this computer
    python3 tracking/tracking.py clear                                 delete it all (it can be downloaded again)

In Python (from the repo folder):
    from tracking.tracking import load
    drives = load("drives", "2022-23", who="team", by="day")

Everything lands in data/tracking/, which git ignores. Each answer from NBA.com is kept, so a
download that stops half way carries on where it left off.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(os.environ.get("NBA_TRACKING_DIR", Path(__file__).resolve().parent.parent / "data" / "tracking"))
PAUSE = 0.8        # seconds between questions to NBA.com, so we don't hammer it
TRIES = 4
CLEAN_FROM = dt.date(2026, 12, 26)   # CLAUDE.md rule 4: games after 2026-12-25 are the clean test
MOVEMENT = "https://github.com/linouk23/NBA-Player-Movements"
COPIES = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"   # a public copy of NBA.com tables

# ---------------------------------------------------------------- what exists

# Settings the season tables share. _fit() trims them to what each question takes.
BLANK = {k: "" for k in (
    "College Conference Country DateFrom DateTo Division DraftPick DraftYear GameScope GameSegment Height ISTRound "
    "Location Outcome PORound PlayerExperience PlayerPosition SeasonSegment StarterBench TeamID VsConference "
    "VsDivision Weight").split()}
BLANK.update(LeagueID="00", PerMode="Totals", LastNGames="0", Month="0", OpponentTeamID="0", Period="0")
PLAIN = {"LeagueID": "00", "PerMode": "Totals"}

FAMILIES = "Transition Isolation PRBallHandler PRRollman Postup Spotup Handoff Cut OffScreen OffRebound Misc".split()
SPLITS = {
    "shots_defender_distance": ("CloseDefDistRange", ["0-2 Feet - Very Tight", "2-4 Feet - Tight", "4-6 Feet - Open", "6+ Feet - Wide Open"]),
    "shots_dribbles": ("DribbleRange", ["0 Dribbles", "1 Dribble", "2 Dribbles", "3-6 Dribbles", "7+ Dribbles"]),
    "shots_touch_time": ("TouchTimeRange", ["Touch < 2 Seconds", "Touch 2-6 Seconds", "Touch 6+ Seconds"]),
    "shots_shot_clock": ("ShotClockRange", ["24-22", "22-18 Very Early", "18-15 Early", "15-7 Average", "7-4 Late", "4-0 Very Late"]),
    "shots_type": ("GeneralRange", ["Overall", "Catch and Shoot", "Pullups", "Less Than 10 ft"]),
}
WHO2, WHO3 = ("player", "team"), ("player", "team", "opponent")


def _catalog():
    c = {}

    def add(name, about, first, kind, who=("player",), endpoint=None, base=None, variants=({},), days=False):
        c[name] = dict(about=about, first=first, kind=kind, who=who, endpoint=endpoint,
                       base=BLANK if base is None else base, variants=list(variants), days=days)

    for name, measure, about in (
        ("speed_distance", "SpeedDistance", "miles run and average speed, on offense and defense"),
        ("touches", "Possessions", "touches, time with the ball, dribbles and seconds per touch"),
        ("passing", "Passing", "passes made and received, potential assists, points from assists"),
        ("drives", "Drives", "drives to the basket, and what came of them"),
        ("rebound_chances", "Rebounding", "rebound chances, contested rebounds, distance from the ball"),
        ("rim_defense", "Defense", "shots at the rim while this defender was near"),
        ("catch_and_shoot", "CatchShoot", "catch-and-shoot shooting"),
        ("pull_ups", "PullUpShot", "pull-up shooting"),
        ("elbow_touches", "ElbowTouch", "touches at the elbow"),
        ("post_touches", "PostTouch", "touches in the post"),
        ("paint_touches", "PaintTouch", "touches in the paint"),
        ("shooting_efficiency", "Efficiency", "points from drives, catch-and-shoot, pull-ups and touches"),
    ):
        add(name, about, 2013, "season", WHO2, "leaguedashptstats", variants=[{"PtMeasureType": measure}], days=True)
    add("defended_shots", "how shooters did against the nearest defender, by shot type", 2013, "season", WHO2,
        {"player": "leaguedashptdefend", "team": "leaguedashptteamdefend"}, days=True,
        variants=[{"DefenseCategory": x} for x in ("Overall", "3 Pointers", "2 Pointers", "Less Than 6Ft", "Less Than 10Ft", "Greater Than 15Ft")])
    for name, (param, values) in SPLITS.items():
        about = {"shots_defender_distance": "shots by how close the nearest defender was", "shots_dribbles": "shots by dribbles before them",
                 "shots_touch_time": "shots by how long the shooter held the ball", "shots_shot_clock": "shots by time left on the shot clock",
                 "shots_type": "all shots, catch-and-shoot, pull-ups, and inside 10 feet"}[name]
        add(name, about, 2013, "season", WHO3,
            {"player": "leaguedashplayerptshot", "team": "leaguedashteamptshot", "opponent": "leaguedashoppptshot"},
            {**BLANK, **{p: "" for p in "CloseDefDistRange DribbleRange GeneralRange ShotClockRange ShotDistRange TouchTimeRange".split()}},
            [{param: v} for v in values], days=True)
    add("hustle", "deflections, contested shots, loose balls, box-outs, screen assists", 2016, "season", WHO2,
        {"player": "leaguehustlestatsplayer", "team": "leaguehustlestatsteam"}, days=True)
    add("matchups", "who guarded whom over a season, and how it went", 2017, "season", endpoint="leagueseasonmatchups",
        base={**PLAIN, "DefPlayerID": "", "DefTeamID": "", "OffPlayerID": "", "OffTeamID": ""})
    add("play_types", "isolation, pick-and-roll, post-up and so on: how often and how well", 2015, "season", WHO2, "synergyplaytypes",
        PLAIN, [{"PlayType": p, "TypeGrouping": g} for p in FAMILIES for g in ("offensive", "defensive")])
    add("gravity", "how much a player pulls defenders toward them", 2025, "season", endpoint="gravityleaders", base={"LeagueID": "00"})
    add("dunks", "every dunk: jump height, hang time, takeoff distance, contest", 2024, "season", endpoint="dunkscoreleaders",
        base={"LeagueID": "00", "PlayerID": "", "TeamID": "", "GameID": ""})
    add("shot_locations", "every shot with its x, y spot on the floor (no defender distance)", 1996, "team", endpoint="shotchartdetail",
        base={k: "" for k in "AheadBehind ClutchTime ContextFilter DateFrom DateTo EndPeriod EndRange GameID GameSegment Location Outcome "
              "PlayerPosition PointDiff Position RangeType RookieYear SeasonSegment StartPeriod StartRange VsConference VsDivision".split()}
        | {"LeagueID": "00", "ContextMeasure": "FGA", "PlayerID": "0", "LastNGames": "0", "Month": "0", "OpponentTeamID": "0", "Period": "0"})
    add("game_tracking", "one row per player per game: speed, distance, touches, passes, contested shots", 2013, "game", endpoint="boxscoreplayertrackv3")
    add("game_hustle", "hustle numbers for every player in every game", 2016, "game", endpoint="boxscorehustlev2")
    add("game_matchups", "who guarded whom in each game", 2017, "game", endpoint="boxscorematchupsv3")
    add("game_defense", "each defender's totals in each game", 2017, "game", endpoint="boxscoredefensivev2")
    for thing, about in (("pass", "who passes to whom"), ("reb", "rebounds by distance, shot type and how contested"),
                         ("shots", "shots by defender, dribbles, touch time and clock")):
        long = {"pass": "passing_network", "reb": "rebound_detail", "shots": "shot_detail"}[thing]
        add(f"team_{long}", f"{about}, for each team", 2013, "team", endpoint=f"teamdashpt{thing}")
        add(f"player_{long}", f"{about}, for each player (slow: hundreds of questions)", 2013, "each_player", endpoint=f"playerdashpt{thing}")
    # Camera numbers, taken from SportsDataverse's public copy of NBA.com. These need no answer from NBA.com itself.
    for name, about, first, tag, file, dated in (
        ("shot_contests", "EVERY SHOT: nearest defender, how far, hand height, shooter's speed, release time, expected FG%", 2026, "nba_stats_game_report_shots", "game_report_shots", True),
        ("game_spotlights", "a few players per game: gravity, leverage, who they guarded", 2026, "nba_stats_game_report_spotlights", "game_report_spotlights", True),
        ("handles", "the best ball-handling moments: only those scoring 60 or more", 2025, "nba_stats_handle_scores", "handle_scores", True),
        ("shot_quality", "how hard a player's shots were, and makes above expected", 2025, "nba_stats_shot_quality", "shot_quality", False),
        ("leverage", "NBA.com's leverage score for each player, split by skill", 2025, "nba_stats_leverage", "leverage", False),
        ("zone_defense", "how often each team plays or faces zone, and how it goes", 2025, "nba_stats_zone_defense", "zone_defense", False),
    ):
        add(name, about, first, "copy", ("team",) if name == "zone_defense" else ("player",), endpoint=f"{tag}/{file}", base={"dated": dated})
    add("movement", "RAW POSITIONS of all ten players and the ball, 25 times a second. Part of 2015-16 only", 2015, "movement")
    return c


CATALOG = _catalog()

# ---------------------------------------------------------------- asking NBA.com


class Stop(Exception):
    """Something to tell the person in plain words."""


_last = [0.0]


def _ask(endpoint, params):
    """One question to NBA.com, politely, with a few tries.

    It goes through nba_api, a community tool that keeps up with how NBA.com wants to be asked.
    """
    from nba_api.stats.library.http import NBAStatsHTTP
    why = ""
    for n in range(TRIES):
        time.sleep(max(0, _last[0] + PAUSE + random.random() * 0.4 - time.time()))
        try:
            r = NBAStatsHTTP().send_api_request(endpoint, dict(params), timeout=30)
            _last[0] = time.time()
            code, text = r._status_code, r.get_response()
            if code == 200 and r.valid_json():
                return r.get_dict()
            if code in (400, 404):
                raise Stop(f"NBA.com refused the question ({code}): {text[:200]!r}. The page may have changed.")
            why = "the answer wasn't data" if code == 200 else f"NBA.com answered {code}"
        except requests.RequestException as e:
            _last[0] = time.time()
            why = type(e).__name__
        if n + 1 < TRIES:
            time.sleep(5 * 2 ** n)
    if why == "NBA.com answered 500":
        raise Stop("NBA.com gave an error for this question (500). It does that when it has no such table, for example for a season before the numbers began.")
    raise Stop(f"NBA.com didn't answer after {TRIES} {'try' if TRIES == 1 else 'tries'} ({why}). It blocks most cloud computers, and any computer that asks too fast. "
               "Wait 15 minutes and run the same command: it carries on where it stopped.")


def tables(answer):
    """Turn any of NBA.com's answer shapes into {name: table}."""
    sets = answer.get("resultSets", answer.get("resultSet"))
    if sets is not None:
        sets = sets if isinstance(sets, list) else [sets]
        return {s["name"]: pd.DataFrame(s["rowSet"], columns=s["headers"]) for s in sets}
    for key in ("leaders", "dunks"):
        if key in answer:
            return {key: pd.DataFrame(answer[key] or [])}
    box = next((v for k, v in answer.items() if k.lower().startswith("boxscore")), None)
    if box is None:
        raise Stop(f"NBA.com sent something this code doesn't know: {sorted(answer)}. The page may have changed.")
    players, teams = [], []
    for side in ("homeTeam", "awayTeam"):
        team = box.get(side) or {}
        top = {"gameId": box.get("gameId"), "side": side[:4],
               **{k: v for k, v in team.items() if not isinstance(v, (list, dict))}}
        teams.append({**top, **(team.get("statistics") or {})})
        for p in team.get("players") or []:
            who = {k: v for k, v in p.items() if not isinstance(v, (list, dict))}
            if "matchups" in p:      # one row for each pair of players
                for m in p["matchups"]:
                    pair = {f"{k}Off": v for k, v in who.items()}
                    pair.update({f"{k}Def": v for k, v in m.items() if not isinstance(v, (list, dict))})
                    players.append({**top, **pair, **(m.get("statistics") or {})})
            else:
                players.append({**top, **who, **(p.get("statistics") or {})})
    # A game NBA.com has nothing for comes back as one nameless row of zeros per team. That is not data.
    players = [p for p in players if p.get("personId") or p.get("personIdOff")]
    return {"PlayerStats": pd.DataFrame(players), "TeamStats": pd.DataFrame(teams if players else [])}


def _saved(folder, endpoint, params, keep_empty=True):
    """The answer from disk if we have it, otherwise from NBA.com."""
    key = hashlib.sha1(json.dumps([endpoint, params], sort_keys=True).encode()).hexdigest()[:16]
    path = OUT / "raw" / folder / f"{endpoint}-{key}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    answer = _ask(endpoint, params)
    if keep_empty or any(len(t) for t in tables(answer).values()):
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_bytes(gzip.compress(json.dumps({**answer, "_asked": params, "_when": dt.datetime.now().isoformat(timespec="seconds")}).encode()))
        part.replace(path)
    return answer


# ---------------------------------------------------------------- seasons, days and the clean test


def start_year(season):
    m = re.fullmatch(r"(\d{4})-(\d{2})", season)
    if not m or (int(m[1]) + 1) % 100 != int(m[2]):
        raise Stop(f"Write a season like 2022-23, not {season!r}.")
    return int(m[1])


def seasons(text):
    """'2022-23', '2019-20,2022-23' or '2013-14:2022-23'."""
    out = []
    for part in ([text] if isinstance(text, str) else text):
        for bit in part.split(","):
            a, _, b = bit.strip().partition(":")
            out += [f"{y}-{(y + 1) % 100:02d}" for y in range(start_year(a), start_year(b or a) + 1)]
    return out


def last_day(season, clean_test, today=None):
    """The last day we may ask for in this season, or None if it is over and nothing is off limits."""
    today = today or dt.date.today()
    y = start_year(season)
    yesterday = today - dt.timedelta(days=1)
    if y < CLEAN_FROM.year:
        return None
    if y == CLEAN_FROM.year and not clean_test:
        return min(yesterday, CLEAN_FROM - dt.timedelta(days=1))
    if y > CLEAN_FROM.year and not clean_test:
        raise Stop(f"{season} is after the clean-test line (2026-12-25). Add --clean-test only for a final, locked test.")
    return yesterday if yesterday < dt.date(y + 1, 7, 15) else None


def _us(day):
    return day.strftime("%m/%d/%Y")


def games(season, kind, clean_test):
    """Every finished game in a season: GAME_ID and GAME_DATE."""
    end = last_day(season, clean_test)
    params = {"Counter": "0", "DateFrom": "", "DateTo": _us(end) if end else "", "Direction": "ASC", "LeagueID": "00",
              "PlayerOrTeam": "T", "Season": season, "SeasonType": kind, "Sorter": "DATE"}
    t = tables(_saved(f"games/{season}", "leaguegamelog", params, keep_empty=False))["LeagueGameLog"]
    t["GAME_DATE"] = pd.to_datetime(t.GAME_DATE).dt.date
    if end:
        t = t[t.GAME_DATE <= end]
    return t


# ---------------------------------------------------------------- building a table


def _fit(endpoint, params):
    """Only the settings this question takes, blank where we have none. NBA.com can refuse extra or missing ones."""
    if endpoint not in _takes:
        import inspect
        import nba_api.stats.endpoints as known
        for c in vars(known).values():
            if inspect.isclass(c) and getattr(c, "endpoint", None) == endpoint:
                needed = [k for k, q in inspect.signature(c.__init__).parameters.items() if q.default is q.empty and k != "self"]
                _takes[endpoint] = c(**{k: "" for k in needed}, get_request=False).parameters
    takes = _takes[endpoint]
    lost = {k: v for k, v in params.items() if k not in takes and v not in ("", "0")}
    if lost:
        raise Stop(f"{endpoint} doesn't take {lost}. The installed nba_api may be too old or too new.")
    full = {k: params.get(k, "" if v is None else v) for k, v in takes.items()}
    return {k: v for k, v in full.items() if not (takes[k] is None and v == "")}


_takes = {}


def questions(name, season, who, by, kind, clean_test):
    """Every question needed for one table: (endpoint, params, labels to add to the rows)."""
    return [(e, _fit(e, p), labels) for e, p, labels in _questions(name, season, who, by, kind, clean_test)]


def _exists(name, season, who, by):
    """Stop with a plain reason if there is no such table."""
    d = CATALOG[name]
    y = start_year(season)
    if d["first"] and y < d["first"]:
        raise Stop(f"{name} starts in {d['first']}-{(d['first'] + 1) % 100:02d}, so {season} doesn't exist.")
    if who not in d["who"]:
        raise Stop(f"{name} comes by {' or '.join(d['who'])}, not by {who}.")
    if by == "day" and not d["days"]:
        raise Stop(f"{name} can't be split by day. See `list` for the ones that can.")


def _questions(name, season, who, by, kind, clean_test):
    _exists(name, season, who, by)
    d = CATALOG[name]
    end = last_day(season, clean_test)
    endpoint = d["endpoint"][who] if isinstance(d["endpoint"], dict) else d["endpoint"]
    base = dict(d["base"])
    if endpoint == "synergyplaytypes":
        base["SeasonYear"] = season
    elif d["kind"] != "game":
        base["Season"] = season
    if d["kind"] != "game":
        base["SeasonType"] = kind
    if endpoint == "leaguedashptstats":
        base["PlayerOrTeam"] = who.title()
    if endpoint == "synergyplaytypes":
        base["PlayerOrTeam"] = who[0].upper()
    if end and d["kind"] != "game":
        if "DateTo" in base:
            base["DateTo"] = _us(end)
        elif not clean_test:
            raise Stop(f"{name} for {season} can't be cut off at 2026-12-25, so it would mix in clean-test games. "
                       "Use an earlier season, or add --clean-test for a final, locked test.")

    if d["kind"] == "game":
        g = games(season, kind, clean_test).drop_duplicates("GAME_ID")
        return [(endpoint, {"GameID": i}, {"GAME_DATE": str(day)}) for i, day in zip(g.GAME_ID, g.GAME_DATE)]
    if d["kind"] == "team":
        ids = sorted(games(season, kind, clean_test).TEAM_ID.unique())
        return [(endpoint, {**base, "TeamID": str(t)}, {}) for t in ids]
    if d["kind"] == "each_player":
        p = build("speed_distance", season, "player", "season", kind, clean_test)
        return [(endpoint, {**base, "PlayerID": str(i), "TeamID": "0"}, {}) for i in sorted(p.PLAYER_ID.unique())]
    variants = d["variants"]
    out = [(endpoint, {**base, **v}, {_label(k): x for k, x in v.items() if len(variants) > 1}) for v in variants]
    if by == "day":
        days = sorted(games(season, kind, clean_test).GAME_DATE.unique())
        out = [(e, {**p, "DateFrom": _us(day), "DateTo": _us(day)}, {"GAME_DATE": str(day), **lab}) for day in days for e, p, lab in out]
    return out


def _label(param):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", param).upper()     # DribbleRange -> DRIBBLE_RANGE


def table_path(name, season, who, by, kind, clean_test, part=None):
    bits = [name, part, who if len(CATALOG[name]["who"]) > 1 else None, season, kind.lower().replace(" ", "-"), "by-day" if by == "day" else None]
    end = last_day(season, clean_test)
    if end:
        bits.append(f"to-{end}")
    return OUT / "tables" / ("_".join(b for b in bits if b) + ".parquet")


def build(name, season, who="player", by="season", kind="Regular Season", clean_test=False, part=None, limit=None, say=lambda *_: None):
    """Get one table, from disk if it is already there."""
    first = table_path(name, season, who, by, kind, clean_test, part)
    if first.exists() and not limit:
        return pd.read_parquet(first)
    if CATALOG[name]["kind"] == "copy":
        t = copied(name, season, who, by, kind, clean_test, say)
        first.parent.mkdir(parents=True, exist_ok=True)
        t.to_parquet(first, index=False)
        say(f"  saved {first} ({len(t):,} rows)")
        return t
    qs = questions(name, season, who, by, kind, clean_test)
    if not qs:
        raise Stop(f"No {kind.lower()} games found for {season}.")
    if limit:
        qs = qs[:limit]
    say(f"{name}, {season}: {len(qs)} questions to NBA.com, about {len(qs) * 1.5 / 60:.0f} min or more" if len(qs) > 40 else f"{name}, {season}: asking NBA.com")
    end = last_day(season, clean_test)
    # In a season still going, days and games already saved are reused, and only new ones are asked for. Totals are asked again.
    folder = f"{name}/{season}" + (f"-to-{end}" if end and by != "day" and CATALOG[name]["kind"] != "game" else "")
    found, empty = {}, 0
    for n, (endpoint, params, labels) in enumerate(qs, 1):
        answer = _saved(folder, endpoint, params, keep_empty=end is None)
        got = tables(answer)
        empty += not any(len(t) for t in got.values())
        for key, t in got.items():
            if len(t):
                for col, value in reversed(list(labels.items())):
                    if col not in t.columns:
                        t.insert(0, col, value)
                found.setdefault(key, []).append(t)
        if n % 50 == 0:
            say(f"  {n} of {len(qs)}")
    if not found:
        raise Stop(f"NBA.com has no {name} for {season} {kind.lower()}.")
    if empty:
        say(f"  WARNING: {empty} of {len(qs)} answers were empty, so this table has gaps")
    out = {}
    for key, bits in found.items():
        t = pd.concat([b.astype(object) for b in bits], ignore_index=True).infer_objects()
        t.insert(0, "SEASON", season)
        for c in t.columns[t.dtypes == object]:            # a column with mixed kinds can't be saved
            if t[c].map(type).nunique() > 1:
                t[c] = t[c].map(lambda v: None if v is None or v != v else str(v))
        out[key] = t.drop_duplicates(ignore_index=True)
    if part is None:
        part_used = "PlayerStats" if "PlayerStats" in out else next(iter(out))
    elif part in out:
        part_used = part
    else:
        raise Stop(f"{name} has these parts: {', '.join(out)}")
    if not limit:
        for key, t in out.items():
            path = table_path(name, season, who, by, kind, clean_test, key)
            path.parent.mkdir(parents=True, exist_ok=True)
            t.to_parquet(path, index=False)
            say(f"  saved {path} ({len(t):,} rows)")
        if len(out) > 1:
            say(f"  {name} has {len(out)} parts: {', '.join(out)}. Pick one with --part.")
        out[part_used].to_parquet(first, index=False)
        if end:                                            # drop yesterday's version of the same tables
            for path in [table_path(name, season, who, by, kind, clean_test, key) for key in [None, *out]]:
                stem = path.stem.split("_to-")[0]
                for old in path.parent.glob(f"{stem}_to-*.parquet"):
                    if old != path and re.fullmatch(re.escape(stem) + r"_to-\d{4}-\d\d-\d\d", old.stem) and old.stem < path.stem:
                        old.unlink()
    return out[part_used]


# ---------------------------------------------------------------- camera numbers, from a public copy


def _copy(file, season):
    """One season's file from the public copy. Its files are named by the year the season ends."""
    url = f"{COPIES}/{file}_{start_year(season) + 1}.parquet"
    why = ""
    for n in range(TRIES):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 404:
                raise Stop(f"The public copy has no {file.split('/')[1]} file for {season}.")
            if r.status_code == 200:
                return pd.read_parquet(io.BytesIO(r.content))
            why = f"it answered {r.status_code}"
        except requests.RequestException as e:
            why = type(e).__name__
        if n + 1 < TRIES:
            time.sleep(5 * 2 ** n)
    raise Stop(f"Couldn't download {url} ({why}). Try again later.")


def copied(name, season, who, by, kind, clean_test, say=lambda *_: None):
    """A camera table. Tables with a game on each row stop at the clean-test line. Season totals can't, so they are refused."""
    _exists(name, season, who, by)
    d, end, wanted = CATALOG[name], last_day(season, clean_test), kind.lower().replace(" ", "-")
    dated = d["base"]["dated"]
    if end and not dated and not clean_test:
        raise Stop(f"{name} for {season} can't be cut off at 2026-12-25, so it would mix in clean-test games. "
                   "Use an earlier season, or add --clean-test for a final, locked test.")
    say(f"{name}, {season}: downloading the public copy")
    t = _copy(d["endpoint"], season)
    if dated:
        g = _copy("nba_stats_schedules/nba_schedule", season)
        g = g[(g.season_type == wanted) & g.home_wl.notna()]
        g = g.assign(GAME_ID=g.game_id.astype(str).str.zfill(10), GAME_DATE=pd.to_datetime(g.game_date).dt.date)
        if end:
            g = g[g.GAME_DATE <= end]
        day = dict(zip(g.GAME_ID, g.GAME_DATE.astype(str)))
        t = t.assign(game_id=t.game_id.astype(str).str.zfill(10))
        t = t[t.game_id.isin(day)]
        t = t.drop(columns=["game_date"], errors="ignore")
        t.insert(0, "GAME_DATE", t.game_id.map(day))
        missing = len(day) - t.game_id.nunique()
        if len(t) and missing:
            say(f"  NOTE: {missing} of {len(day)} finished games have no rows here")
    else:
        t = t[t.season_type == wanted]
    if not len(t):
        raise Stop(f"The public copy has no {name} for {season} {kind.lower()}.")
    t = t.drop(columns=["season", "season_type"], errors="ignore")
    t.insert(0, "SEASON", season)
    return t.drop_duplicates(ignore_index=True)


# ---------------------------------------------------------------- raw movement, 2015-16


def _git(*args):
    r = subprocess.run(["git", *args], capture_output=True)
    if r.returncode:
        raise Stop(f"git couldn't get the movement files: {r.stderr.decode()[-300:]}")
    return r.stdout


def movement_games():
    """The movement games that exist: date, teams and where the file is."""
    repo = OUT / "raw" / "movement-list"
    if not (repo / "HEAD").exists():
        _git("clone", "-q", "--bare", "--depth", "1", "--filter=blob:none", MOVEMENT, str(repo))
    rows = []
    for line in _git("-C", str(repo), "ls-tree", "-r", "--name-only", "HEAD").decode().splitlines():
        m = re.search(r"(\d\d)\.(\d\d)\.(\d{4})\.([A-Z]{2,3})\.at\.([A-Z]{2,3})\.7z$", line)
        if m:
            rows.append(dict(GAME_DATE=f"{m[3]}-{m[1]}-{m[2]}", AWAY=m[4], HOME=m[5], FILE=line))
    t = pd.DataFrame(rows).sort_values(["GAME_DATE", "HOME", "FILE"])
    return t.drop_duplicates(["GAME_DATE", "AWAY", "HOME"]).reset_index(drop=True)


def read_movement(raw):
    """One game's file -> (positions, players). Overlapping plays repeat moments, so repeats go."""
    game = json.loads(raw)
    people, seen, rows = {}, set(), []
    for e in game["events"]:
        for side in ("home", "visitor"):
            for p in e[side]["players"]:
                people[p["playerid"]] = dict(GAME_ID=game["gameid"], PLAYER_ID=p["playerid"], PLAYER_NAME=f"{p['firstname']} {p['lastname']}",
                                             TEAM_ID=e[side]["teamid"], TEAM=e[side]["abbreviation"], SIDE=side, JERSEY=p["jersey"], POSITION=p["position"])
        for period, ms, clock, shot, _, spots in e["moments"]:
            if (period, ms) in seen:
                continue
            seen.add((period, ms))
            rows += [(int(e["eventId"]), period, ms, clock, shot, *s) for s in spots]
    t = pd.DataFrame(rows, columns=["EVENT_ID", "PERIOD", "TIME_MS", "GAME_CLOCK", "SHOT_CLOCK", "TEAM_ID", "PLAYER_ID", "X", "Y", "Z"])
    t.insert(0, "GAME_ID", game["gameid"])
    return t.sort_values(["PERIOD", "TIME_MS"], kind="stable", ignore_index=True), pd.DataFrame(list(people.values()))


def movement(date=None, team=None, limit=1, say=lambda *_: None):
    """Download raw movement for some games. Each game is its own file, because each is large."""
    import py7zr
    t = movement_games()
    if date:
        t = t[t.GAME_DATE == date]
    if team:
        t = t[(t.HOME == team.upper()) | (t.AWAY == team.upper())]
    if not len(t):
        raise Stop("No movement file for that. The files cover part of 2015-16 only. Team codes look like GSW.")
    say(f"{len(t)} games match, getting {min(limit or len(t), len(t))}")
    done, repo = [], OUT / "raw" / "movement-list"
    for g in t.head(limit or len(t)).itertuples():
        path = OUT / "tables" / "movement" / f"{g.GAME_DATE}_{g.AWAY}_at_{g.HOME}.parquet"
        if not path.exists():
            with tempfile.TemporaryDirectory() as tmp:
                zipped = Path(tmp) / "game.7z"
                zipped.write_bytes(_git("-C", str(repo), "show", f"HEAD:{g.FILE}"))
                (Path(tmp) / "x").mkdir()
                with py7zr.SevenZipFile(zipped) as z:
                    z.extractall(Path(tmp) / "x")
                files = list((Path(tmp) / "x").rglob("*.json"))
                if len(files) != 1:
                    raise Stop(f"{g.FILE} should hold one game but holds {len(files)}.")
                spots, people = read_movement(files[0].read_bytes())
            path.parent.mkdir(parents=True, exist_ok=True)
            people.to_parquet(path.with_name(path.stem + "_players.parquet"), index=False)
            spots.to_parquet(path, index=False)
        say(f"  {path}")
        done.append(path)
    return done


# ---------------------------------------------------------------- keeping this computer light


def size():
    """{dataset: megabytes on this computer}, for downloaded answers and finished tables together."""
    out = {}
    for path in OUT.rglob("*"):
        if path.is_file():
            bits = path.relative_to(OUT).parts
            top = bits[1] if len(bits) > 2 else path.name
            name = next((n for n in sorted(CATALOG, key=len, reverse=True) if top.startswith(n)), "other")
            out[name] = out.get(name, 0) + path.stat().st_size / 1e6
    return out


def clear(name=None):
    """Delete downloaded data: one dataset, or everything. Returns the megabytes freed."""
    import shutil
    before = sum(size().values())
    for folder in ("raw", "tables"):
        for path in (OUT / folder).glob("*"):
            mine = next((n for n in sorted(CATALOG, key=len, reverse=True) if path.name.startswith(n)), None)
            if name in (None, mine):
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    return before - sum(size().values())


# ---------------------------------------------------------------- for use in studies


def load(name, season, who=None, by="season", playoffs=False, part=None, clean_test=False, say=print):
    """A table as a pandas DataFrame. Downloads it the first time. `season` can be a range like '2013-14:2022-23'."""
    if name not in CATALOG:
        raise Stop(f"No dataset called {name!r}. Run `python3 tracking/tracking.py list`.")
    if name == "movement":
        raise Stop("Use movement() for raw positions: it is one file per game.")
    kind = "Playoffs" if playoffs else "Regular Season"
    return pd.concat([build(name, s, who or CATALOG[name]["who"][0], by, kind, clean_test, part, say=say) for s in seasons(season)], ignore_index=True)


def main():
    a = argparse.ArgumentParser(description="Download NBA tracking data.")
    a.add_argument("do", choices=("list", "check", "get", "show", "size", "clear"))
    a.add_argument("name", nargs="?", help="a name from `list`")
    a.add_argument("--seasons", default="2022-23", help="2022-23, or 2019-20,2022-23, or 2013-14:2022-23")
    a.add_argument("--who", choices=WHO3)
    a.add_argument("--by", choices=("season", "day"), default="season")
    a.add_argument("--playoffs", action="store_true")
    a.add_argument("--part", help="for tables that come in parts")
    a.add_argument("--limit", type=int, help="only the first few questions, as a trial. Nothing is saved as a table. For movement: how many games (0 = all)")
    a.add_argument("--date", help="movement: 2016-01-01")
    a.add_argument("--team", help="movement: GSW")
    a.add_argument("--csv", help="also write the table to this CSV file")
    a.add_argument("--clean-test", action="store_true", help="allow games after 2026-12-25. Only for a final, locked test")
    o = a.parse_args()
    if o.do == "list":
        print(f"{'name':26}{'from':9}{'by':29}what it is")
        for n, d in CATALOG.items():
            first = f"{d['first']}-{(d['first'] + 1) % 100:02d}" if d["first"] else "unsure"
            how = "/".join(d["who"]) + (" or day" if d["days"] else "") if d["kind"] == "season" else "/".join(d["who"]) if d["kind"] == "copy" else d["kind"].replace("each_", "")
            print(f"{n:26}{first:9}{how:29}{d['about']}")
        return
    if o.do == "check":
        globals()["TRIES"] = 1
        t = build("speed_distance", "2022-23", "team", say=print)
        ok = len(t) == 30 and t.DIST_MILES.between(1000, 2000).all()
        print("NBA.com works from this computer." if ok else f"NBA.com answered, but the numbers look wrong ({len(t)} teams).")
        sys.exit(not ok)
    if o.name and o.name not in CATALOG:
        raise Stop(f"No dataset called {o.name!r}. Run `python3 tracking/tracking.py list` to see the names.")
    if o.do == "size":
        for n, mb in sorted(size().items(), key=lambda x: -x[1]):
            print(f"{mb:9.1f} MB  {n}")
        print(f"{sum(size().values()):9.1f} MB  in all, in {OUT}")
        return
    if o.do == "clear":
        print(f"Freed {clear(o.name):.1f} MB. Run `get` again whenever you want it back.")
        return
    if o.name not in CATALOG:
        raise Stop("Which one? Run `python3 tracking/tracking.py list` to see the names.")
    if o.name == "movement":
        paths = movement(o.date, o.team, 1 if o.limit is None else o.limit, say=print)
        t = pd.read_parquet(paths[0]) if o.do == "show" else None
    else:
        kind = "Playoffs" if o.playoffs else "Regular Season"
        t = pd.concat([build(o.name, s, o.who or CATALOG[o.name]["who"][0], o.by, kind, o.clean_test, o.part, o.limit, say=print)
                       for s in seasons(o.seasons)], ignore_index=True)
    if t is not None:
        if o.csv:
            t.to_csv(o.csv, index=False)
            print(f"wrote {o.csv}")
        if o.do == "show" or o.limit:
            print(f"{len(t):,} rows, {len(t.columns)} columns: {', '.join(t.columns)}")
            print(t.head(8).to_string(max_cols=12))


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        sys.exit("Stopped. Run the same command to carry on.")
