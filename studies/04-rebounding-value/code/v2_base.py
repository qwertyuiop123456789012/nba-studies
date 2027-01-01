"""Shared loader and helpers for the exploratory work behind paper version 2. See exploration-v2.md.

Uses the tables build.py made. Refuses 2026-27. Same drops and same garbage-time rule as the main result.
  MAIN 2006-07 to 2022-23, LATER 2023-24 to 2025-26. A season is named by the year it ends.
Run alone to check it against the published numbers: python3 v2_base.py <data>
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common                                                   # noqa: E402

DATA = Path("~/nba-reruns/04-rebounding-value/data").expanduser()
MAIN, LATER = list(range(2007, 2024)), [2024, 2025, 2026]
KINDS = ["rim", "other two", "three", "free throw"]


def read(years, garbage="garbage", data=DATA):
    """Live misses and possessions, dropped games out, garbage time out unless garbage=None."""
    assert max(years) <= 2026, "2026-27 is not used in this work"
    return common.read(data, years, garbage=garbage)


def box(years, data=DATA):
    """One row per team and game from the box scores, with the opponent's columns as opp_*. Regular season only."""
    assert max(years) <= 2026
    from build import CUP_FINALS
    c = {"field_goals_made": "fgm", "field_goals_attempted": "fga", "three_point_field_goals_made": "tpm", "three_point_field_goals_attempted": "tpa",
         "free_throws_made": "ftm", "free_throws_attempted": "fta", "offensive_rebounds": "orb", "defensive_rebounds": "drb", "total_turnovers": "tov", "team_score": "pts"}
    out = []
    for y in years:
        t = pd.read_parquet(data / f"tb_{y}.parquet"); t = t[t.season_type == 2]
        n = t.team_id.value_counts(); t = t[t.team_id.isin(n[n > 8].index)]
        t = t.assign(date=t.game_date.astype(str).str[:10]); t = t[~t.date.isin(CUP_FINALS)]
        for k in c:
            t[k] = pd.to_numeric(t[k], errors="coerce")
        t = t.rename(columns=c)[["game_id", "season", "date", "team_id", "team_home_away", *c.values()]]
        o = t[["game_id", "team_id", *c.values()]].rename(columns={"team_id": "opp", **{v: "opp_" + v for v in c.values()}})
        m = t.merge(o, on="game_id"); out.append(m[m.team_id != m.opp])
    return pd.concat(out, ignore_index=True).rename(columns={"team_id": "team"})


def ci(stat, frame, B=1000, seed=4, team="team", season="season"):
    """Estimate and 95% interval of stat(frame) (a number or a 1-d array). Redraws franchises and seasons. The wider wins.

    Redrawn groups are stacked, so stat must not rely on a team or season appearing once.
    Drawn franchises get a new label in the column _team, and drawn seasons in _season, for fixed effects.
    """
    est = np.atleast_1d(np.asarray(stat(frame.assign(_team=frame[team], _season=frame[season])), float)); rng = np.random.default_rng(seed); iv = []
    for col in (team, season):
        parts = {k: v for k, v in frame.groupby(col)}; keys = list(parts); d = []
        for _ in range(B):
            f = pd.concat([parts[keys[i]].assign(_new=j) for j, i in enumerate(rng.integers(0, len(keys), len(keys)))], ignore_index=True)
            f["_team"], f["_season"] = (f._new, f[season]) if col == team else (f[team], f._new)
            d.append(np.atleast_1d(stat(f)))
        iv.append(np.nanpercentile(np.asarray(d, float), [2.5, 97.5], axis=0))
    w = np.where((iv[0][1] - iv[0][0]) >= (iv[1][1] - iv[1][0]), 0, 1)
    return [(float(e), float(iv[w[i]][0][i]), float(iv[w[i]][1][i])) for i, e in enumerate(est)]


if __name__ == "__main__":
    data = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DATA
    m, p = read(MAIN, data=data)
    print("live misses", len(m), "(1,761,486)   games", m.game_id.nunique(), "(19,586)   possessions", len(p), "(3,576,131)")
    print("swing", round(m.net[m.oreb].mean() - m.net[~m.oreb].mean(), 4), "(1.207)   OREB%", round(100 * m.oreb.mean(), 2))
    b = box(MAIN + LATER, data); print("box rows", len(b), "missing", int(b[["fgm", "orb", "drb", "tov"]].isna().any(axis=1).sum()))
