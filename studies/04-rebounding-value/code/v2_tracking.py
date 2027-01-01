"""Exploratory part E: are the defensive rebounds a team doesn't keep the uncontested ones? Predictions are in exploration-v2.md.

Uses two NBA.com tables fetched with the repo's tracking tool, 2013-14 to 2022-23 (the cameras changed after that):
  python3 tracking/tracking.py get rebound_chances --seasons 2013-14:2022-23;  python3 tracking/tracking.py get hustle --seasons 2016-17:2022-23
Each player's contested and uncontested rebounding rates come from LAST season only. They are weighted by the minutes played for this season's team.
  "teams"  one row per team-season, season effects.  "games"  one row per team-game, team-season and opponent-season effects.
Rates are pulled towards the league average by 100 chances' worth, as in v2_players.py. No season is used before it could be known.

Run: python3 v2_tracking.py <folder with player_YYYY.parquet> <out>        writes <out>/v2/tracking.json
"""
import json
import sys
import unicodedata
from pathlib import Path
import numpy as np
import pandas as pd
from v2_base import box

ROOT = Path(__file__).resolve().parents[3]; YEARS = range(2014, 2024); B = 2000


def key(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(".", "").replace("'", "").replace("-", " ")
    return " ".join(w for w in s.split() if w not in ("jr", "sr", "ii", "iii", "iv"))


def track(name, y):
    return pd.read_parquet(ROOT / f"data/tracking/tables/{name}_player_{y - 1}-{y % 100:02d}_regular-season.parquet")


def rates(per_game):
    """Last season's rates, per 100 chances on court, minus that season's league average (minutes weighted)."""
    out = []
    for y in YEARS:
        t = track("rebound_chances", y); t["k"] = t.PLAYER_NAME.map(key); t = t[~t.k.duplicated(keep=False)].set_index("k")
        if y >= 2018:
            h = track("hustle", y); h["k"] = h.PLAYER_NAME.map(key); h = h[~h.k.duplicated(keep=False)].set_index("k"); t["BOX"] = h.DEF_BOXOUTS.reindex(t.index)
        else:
            t["BOX"] = np.nan
        n = t.MIN / 48 * per_game[y]; r = pd.DataFrame(index=t.index)
        for c, s in (("dc", "DREB_CONTEST"), ("du", "DREB_UNCONTEST"), ("oc", "OREB_CONTEST"), ("ou", "OREB_UNCONTEST"), ("box", "BOX")):
            m = t[s].sum() / max(n[t[s].notna()].sum(), 1); r[c] = 100 * (t[s] - m * n) / (n + 100)
            if c == "box":
                r[c] = r[c] / np.sqrt(np.average(r[c].fillna(0) ** 2, weights=n))        # box-outs in player sd's: the league's counting changed every year
        out.append(r.assign(season=y + 1).reset_index())
    return pd.concat(out)


def fit(d, y, xs, groups):
    """Slopes with the listed effects taken out once, then franchises and seasons redrawn. The wider interval is kept."""
    d = d.dropna(subset=[y, *xs]).copy(); M = d[[y, *xs]].to_numpy(float)
    for _ in range(30 if len(groups) > 1 else 1):
        for g in groups:
            c = pd.factorize(pd.MultiIndex.from_frame(d[g]) if len(g) > 1 else d[g[0]])[0]; n = np.bincount(c)
            M = M - np.stack([np.bincount(c, M[:, j]) / n for j in range(M.shape[1])], 1)[c]
    b0 = np.linalg.lstsq(M[:, 1:], M[:, 0], rcond=None)[0]; rng = np.random.default_rng(4); iv = []
    for col in ("team", "season"):
        c, u = pd.factorize(d[col]); S = np.stack([M[c == j].T @ M[c == j] for j in range(len(u))])
        T = np.einsum("bj,jkl->bkl", rng.multinomial(len(u), np.ones(len(u)) / len(u), size=B).astype(float), S); iv.append(np.linalg.solve(T[:, 1:, 1:], T[:, 1:, :1])[..., 0])
    def show(v, dr):
        q = [np.percentile(x, [2.5, 97.5]) for x in dr]; q = max(q, key=lambda a: a[1] - a[0]); return [float(v), float(q[0]), float(q[1])]
    r = {x: show(b0[j], [i[:, j] for i in iv]) for j, x in enumerate(xs)}; r["first minus second"] = show(b0[0] - b0[1], [i[:, 0] - i[:, 1] for i in iv]) if len(xs) > 1 else None; r["rows"] = len(d)
    return r


if __name__ == "__main__":
    folder, out = (Path(a).expanduser() for a in sys.argv[1:3])
    b = box(range(2014, 2024)); b["game_id"] = b.game_id.astype(int); b["dc"], b["oc"] = b.drb + b.opp_orb, b.orb + b.opp_drb; b["D"], b["O"] = 100 * b.drb / b.dc, 100 * b.orb / b.oc
    per = b.groupby("season").dc.mean(); R = rates(per)
    p = pd.concat([pd.read_parquet(folder / f"player_{y}.parquet", columns=["game_id", "season", "season_type", "athlete_display_name", "team_id", "minutes"]) for y in range(2015, 2024)])
    p = p[p.season_type == 2].rename(columns={"team_id": "team"}); p["m"] = pd.to_numeric(p.minutes, errors="coerce").fillna(0); p = p[p.m > 0]; p["game_id"] = p.game_id.astype(int); p["k"] = p.athlete_display_name.map(key)
    p = p.merge(R, on=["season", "k"], how="left"); X = ["dc", "du", "oc", "ou", "box"]; known = float(p.m[p.dc.notna()].sum() / p.m.sum())
    for x in X:
        p[x] = p[x].fillna(0) * p.m                             # no rate last season: league average
    p.loc[p.season < 2019, "box"] = np.nan
    names = dict(zip(X, ["contested D", "uncontested D", "contested O", "uncontested O", "box-outs"]))
    def add(g, by):
        s = g.groupby(by)[[*X, "m"]].sum(min_count=1); s[X] = 5 * s[X].div(s.m, axis=0); return s[X].rename(columns=names).reset_index()
    games = b.merge(add(p, ["season", "game_id", "team"]), on=["season", "game_id", "team"]); games["home"] = (games.team_home_away == "home").astype(float)
    t = b.groupby(["season", "team"])[["drb", "dc", "orb", "oc"]].sum().rename(columns={"dc": "ndc", "oc": "noc"}).reset_index(); t["D"], t["O"] = 100 * t.drb / t.ndc, 100 * t.orb / t.noc
    teams = t.merge(add(p, ["season", "team"]), on=["season", "team"]); teams["whole D"] = teams["contested D"] + teams["uncontested D"]; games["whole D"] = games["contested D"] + games["uncontested D"]
    tot = pd.concat([track("rebound_chances", y).assign(season=y) for y in YEARS]).groupby("season")[["DREB", "DREB_CONTEST", "OREB", "OREB_CONTEST"]].sum()
    share = {s: dict(all=float(tot[s + "_CONTEST"].sum() / tot[s].sum()), by_season=(tot[s + "_CONTEST"] / tot[s]).round(4).to_dict()) for s in ("DREB", "OREB")}
    r = dict(contested_share=share, minutes_with_a_rate_last_season=known, teams={}, games={})
    for nm, d, fe in (("teams", teams, [["season"]]), ("games", games, [["season", "team"], ["season", "opp"]])):
        h = ["home"] if nm == "games" else []
        r[nm]["E2 defense"] = fit(d, "D", ["contested D", "uncontested D", *h], fe); r[nm]["E3 offense"] = fit(d, "O", ["contested O", "uncontested O", *h], fe)
        r[nm]["E4 box-outs, individual rates held"] = fit(d, "D", ["box-outs", "whole D", *h], fe); r[nm]["whole D alone"] = fit(d, "D", ["whole D", *h], fe)
        r[nm]["sd"] = d[["contested D", "uncontested D", "contested O", "uncontested O"]].std().round(2).to_dict()
    r["games"]["E2 by season (looked at afterwards)"] = {int(y): fit(d, "D", ["contested D", "uncontested D", "home"], [["season", "team"], ["season", "opp"]]) for y, d in games.groupby("season")}
    for nm, ok in (("2015-2021", games.season < 2022), ("2022-2023", games.season >= 2022)):
        r["games"]["E2 " + nm + " (looked at afterwards)"] = fit(games[ok], "D", ["contested D", "uncontested D", "home"], [["season", "team"], ["season", "opp"]])
    (out / "v2/tracking.json").write_text(json.dumps(r, indent=1, default=float)); print(json.dumps(r, indent=1, default=float))
