"""Part F of exploration-v2.md: two tests of the proposed causes, and the scoreboard check. EXPLORATORY.

Absences: a regular misses a game between two he played for that team. He is called big from one half of the team's games and the
outcome is measured in the other half, so luck in his rebounds can't pick the games. Fixed effects: team-season (by half),
opponent-season, home. Beside "big rebounder out" stands the number of other regulars out, so it isn't just "a good player is missing".
Intervals redraw franchises and seasons, wider one kept.
Run: python3 v2_causes.py      (about a minute; needs players from 03 and puzzle_rows.parquet from v2_puzzle.py)
"""
import json
import numpy as np
import pandas as pd
import v2_players as P
from v2_base import read, MAIN, LATER, DATA
import v2_puzzle as Z

CUT = {"orb": 8, "drb": 20}


def outcomes():
    """One row per team-game: shooting against the season's average from the same zones, per 100 shots or possessions."""
    t, _ = Z.rows(); out = t[["game_id", "team", "season"]].copy()
    for s, nm in (("", "own"), ("_o", "opp")):
        S = lambda c: t.groupby("season")[c].transform("sum")       # noqa: E731,B023
        extra = sum(t[f"p_{z}{s}"] - t[f"a_{z}{s}"] * S(f"p_{z}{s}") / S(f"a_{z}{s}") for z in Z.Z3); A = sum(t[f"a_{z}{s}"] for z in Z.Z3)
        out[nm + " accuracy, per 100 shots"] = 100 * extra / A.groupby(t.season).transform("mean")
        rim = t[f"p_rim{s}"] - t[f"a_rim{s}"] * S(f"p_rim{s}") / S(f"a_rim{s}")
        out[nm + " finishing at the rim, per 100 rim shots"] = 100 * rim / t[f"a_rim{s}"].groupby(t.season).transform("mean")
        q = sum(S(f"p_{z}{s}") for z in Z.Z3) / sum(S(f"a_{z}{s}") for z in Z.Z3)
        mix = sum(t[f"a_{z}{s}"] * (S(f"p_{z}{s}") / S(f"a_{z}{s}") - q) for z in Z.Z3)
        out[nm + " shot mix, points per 100 poss"] = 100 * mix / t[f"poss{s}"].groupby(t.season).transform("mean")
        out[nm + " share of shots at the rim"] = 100 * t[f"a_rim{s}"] / A
        out[nm + " first chance, per 100 poss"] = 100 * t[f"fp{s}"] / t[f"poss{s}"]
        out[nm + " turnovers, per 100 poss"] = 100 * t[f"tov{s}"] / t[f"poss{s}"]
    out["net rating"] = 100 * (t.pts / t.poss - t.pts_o / t.poss_o)
    return out


def out_of_game(L, G, k, half):
    """Big rebounders and other regulars missing from each team-game, big judged on games of the OTHER half."""
    J = L[L.n % 2 != half]; c = J["share"] * J["ch_" + k]; pos = J[k].groupby(J.pp).sum() / c.groupby(J.pp).sum()
    r = J.assign(c=c).groupby("pst").agg(r=(k, "sum"), c=("c", "sum"), pp=("pp", "first")); rate = 100 * (r.r + 100 * r.pp.map(pos)) / (r.c + 100)
    A = P.absences(L, G); A = A[A.n % 2 == half]; big = A.pst.map(rate).fillna(0).to_numpy() >= CUT[k]; n = G.g.max() + 1
    tall = A.pst.map(L.groupby("pst").pos.agg(lambda v: v.mode().iloc[0])).isin(["C", "PF", "F"]).to_numpy()
    return np.bincount(A.g, big, n), np.bincount(A.g, ~big, n), set(rate.index[rate >= CUT[k]]), np.bincount(A.g, ~big & tall, n)


def one(years, L, G, O, D):
    res = {}; G = G[G.season.isin(years)]; L = L[L.season.isin(years)]
    X = G.merge(O.drop(columns="season"), on=["game_id", "team"], how="left"); names = [c for c in O if c not in ("game_id", "team", "season")]
    for k in P.SIDES:
        rows, mates = [], []
        for h in (0, 1):
            big, oth, who, tall = out_of_game(L, G, k, h); d = X[X.n % 2 == h].copy(); d["big"], d["oth"], d["tall"], d["h"] = big[d.g], oth[d.g], tall[d.g], h; rows.append(d)
            m = L[(L.n % 2 == h) & ~L.pst.isin(who) & (L.fga > 0)].copy(); m["big"], m["oth"], m["h"] = big[m.g], oth[m.g], h; mates.append(m)
        d = pd.concat(rows, ignore_index=True); r = {"team-games with one out": int((d.big > 0).sum()), "team-games": len(d)}
        for nm in names + ["y_orb", "y_drb"]:
            e = d[d[nm].notna()]; V = P.demean(e[["big", "oth", nm, "home"]].to_numpy(float), e.ts.to_numpy() * 2 + e.h.to_numpy(), e.os.to_numpy()); V = P.partial(V, V[:, 3])
            f = D.fit(V[:, 2], V[:, :2], V[:, :2], e.team.to_numpy(), e.season.to_numpy())
            r[nm] = {"big rebounder out": P.show(f), "another regular out": P.show(f, lambda x: x[..., 1]), "difference": P.show(f, lambda x: x[..., 0] - x[..., 1])}
            W = P.demean(np.column_stack([e.big, e.tall, e.oth - e.tall, e[nm], e.home]).astype(float), e.ts.to_numpy() * 2 + e.h.to_numpy(), e.os.to_numpy()); W = P.partial(W, W[:, 4])
            f = D.fit(W[:, 3], W[:, :3], W[:, :3], e.team.to_numpy(), e.season.to_numpy())      # added after a reviewer's question, after the results above were seen
            r[nm] |= {"another big man out": P.show(f, lambda x: x[..., 1]), "a guard or wing out": P.show(f, lambda x: x[..., 2]), "big rebounder minus another big man": P.show(f, lambda x: x[..., 0] - x[..., 1])}
        # teammates against their own usual shooting: points from field goals per 100 shots, weighted by shots
        m = pd.concat(mates, ignore_index=True).merge(G[["g", "os", "home"]], on="g"); w = m.fga.to_numpy(float)
        V = np.column_stack([m.big, m.oth, 100 * m.fgp / m.fga, m.home]).astype(float); ix = [m.pst.to_numpy() * 2 + m.h.to_numpy(), m.os.to_numpy()]
        for _ in range(40):
            for i in map(P.codes, ix):
                cw = np.bincount(i, w)
                for j in range(4):
                    V[:, j] -= (np.bincount(i, w * V[:, j]) / cw)[i]
        s = np.sqrt(w)[:, None]; V = P.partial(V * s, (V * s)[:, 3]); f = D.fit(V[:, 2], V[:, :2], V[:, :2], m.team.to_numpy(), m.season.to_numpy())
        r["teammates' own shooting, per 100 shots"] = {"big rebounder out": P.show(f), "another regular out": P.show(f, lambda x: x[..., 1]), "difference": P.show(f, lambda x: x[..., 0] - x[..., 1])}
        res[k] = r
    return res




def scoreboard(years, draws=2000):
    """F5. Net rating slopes on the two percentages, with the percentages counted only in some misses."""
    parts = []
    for y in years:
        m, _ = read([y]); d = Z.bld.load(DATA, y); lead = (d.home_score - d.away_score).abs().to_numpy()[m.row.to_numpy()]
        parts.append(m[["season", "team", "opp", "oreb", "period"]].assign(lead=lead))
    m = pd.concat(parts); t, own = Z.rows(); pan = Z.panel(t, own, years); net = Z.outcomes(pan)[0]["net"][0]; teams = np.sort(t[t.season.isin(years)].team.unique())
    ix = pd.MultiIndex.from_product([teams, years]); rng = np.random.default_rng(4); out = {}
    for nm, f in (("all", m.lead >= 0), ("lead within 5", m.lead <= 5), ("lead within 10", m.lead <= 10), ("first quarter", m.period == 1)):
        a = m[f].groupby(["team", "season"]).oreb.mean().reindex(ix).to_numpy(); b = 1 - m[f].groupby(["opp", "season"]).oreb.mean().reindex(ix).to_numpy()
        X = 100 * np.stack([a, b], -1).reshape(len(teams), len(years), 2); T, S = X.shape[:2]; go = lambda w, v: Z.fit(X, X, net[..., None], w, v, False)[:, 0]     # noqa: E731,B023
        one_, ones = np.ones(T), np.ones(S); e = go(one_, ones)
        c = Z.wide(e, np.array([go(w, ones) for w in rng.multinomial(T, one_ / T, draws).astype(float)]), np.array([go(one_, v) for v in rng.multinomial(S, ones / S, draws).astype(float)]))
        out[nm] = {"share of misses": round(float(f.mean()), 3), "OREB%": c[0].round(3).tolist(), "DREB%": c[1].round(3).tolist()}
    return out


if __name__ == "__main__":
    G, L = P.load(); use = ["game_id", "team_id", "athlete_id", "field_goals_made", "field_goals_attempted", "three_point_field_goals_made"]
    S = pd.concat([pd.read_parquet(P.PLAYERS / f"player_{y}.parquet", columns=use) for y in range(2013, 2027)]); S.columns = ["game_id", "team", "pid", "fgm", "fga", "tpm"]
    S = S.drop_duplicates(["game_id", "team", "pid"]); S["fgp"] = 2 * S.fgm + S.tpm; L = L.merge(S, on=["game_id", "team", "pid"], how="left").sort_values("g").reset_index(drop=True); O = outcomes(); res = {}
    for nm, ys in P.YEARS.items():
        g = G[G.season.isin(ys)]; res[nm] = one(ys, L, G, O, P.Draws(g.team.to_numpy(), g.season.to_numpy()))
    res["scoreboard, main"], res["scoreboard, later"] = scoreboard(MAIN), scoreboard(LATER)
    (P.OUT / "causes.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1).replace("[\n     ", "[").replace(",\n     ", ","))
