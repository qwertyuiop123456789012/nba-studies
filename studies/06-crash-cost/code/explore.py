"""EXPLORATORY, all of it, written after the locked result was seen. Tries to break the result, and asks who should go.

python3 explore.py      writes <out>/explore.json
1. total     the whole price (after misses and makes together) against the reward, per jump shot
2. habit     replaces what happened on the play by the players' HABITS: how often the four teammates went in OTHER games, from where they
             stood. A habit can't know that this lane is open. If going only looks good because players pick easy balls, this should show less
3. spots     goers counted by where they started: under 8 feet, 8 to 20, corner (over 20 and near the baseline), top (over 20, the rest)
4. teams     how often each team went, and what 1.85 points a game would mean
"""
import json
import numpy as np
import pandas as pd
import crash as K


def main():
    base = K.study(); d, q, n = base; C = K.controls(d); miss = (d.made == 0).to_numpy(); F = K.Fit(d); res = {}; L = n / (2 * d.game.nunique())
    Y = np.column_stack([d.net, d.second, d.next, d.quick, d.oreb * 100.]); a, b = F(miss, d.n, C, Y), F(~miss, d.n, C, Y); v = K.mix(a, b, q, 1 - q)
    res["per jump shot"] = {"V": K.show(v), "reward": K.show(v, j=1), "price": K.show(v, j=2), "price, first 7 s": K.show(v, j=3)}; rest = (d.next - d.quick).to_numpy(float); ra, rb = F(miss, d.n, C, rest), F(~miss, d.n, C, rest); res["opponents' trip after the first 7 s"] = {"after misses": K.show(ra), "after makes": K.show(rb), "per jump shot": K.show(K.mix(ra, rb, q, 1 - q))}; res["jump shots per team and game"] = round(L, 2); res["V per game"] = [round(x * L, 2) for x in K.show(v)]

    p = pd.read_parquet(K.OUT / "players.parquet").merge(d[["game", "action", "team", "three"]].assign(row=d.index), on=["game", "action"]); p = p[(p.offense == 1) & (p.shooter == 0)].copy()
    p["d0"], p["d1"] = np.hypot(p.x0, p.y0), np.hypot(p.x1, p.y1); p["went"] = K.went(p.d0, p.d1).astype(float)
    p["zone"] = np.select([p.d0 <= 8, p.d0 <= 20, (p.x0 < 9) & (p.y0.abs() > 18)], ["near", "middle", "corner"], "top")
    p["exp"] = p.groupby(pd.cut(p.d0, [0, 4, 6, 8, 10, 12, 15, 18, 21, 24, 27, 30, 35, 99]).astype(str) + p.zone).went.transform("mean"); p["over"] = p.went - p.exp      # going more than others do from the same spot
    g = p.groupby(["player", "game"]).over.agg(["sum", "size"]); t = g.groupby("player").transform("sum"); h = (t - g); p = p.join((h["sum"] / (h["size"] + 60)).rename("habit"), on=["player", "game"])      # other games only, pulled to 0 by 60 shots
    d["habit"] = p.groupby("row").habit.sum(); f = F(miss | ~miss, d.habit, C, d.n); r1, r2 = F(miss, d.habit, C, Y), F(~miss, d.habit, C, Y); rv = K.mix(r1, r2, q, 1 - q); iv = {k: rv[k] / f[k] for k in f}; ir = {k: r1[k] / f[k] for k in f}; im = {k: r2[k] / f[k] for k in f}
    res["habit"] = {"goers moved by one unit of habit": K.show(f), "V, from habits": K.show(iv), "rebounds won per 100 misses, from habits": K.show(ir, j=4, nd=2), "price after makes, from habits": K.show(im, j=2)}

    Z = ["near", "middle", "corner", "top"]; W = p.assign(k=p.went).pivot_table(index="row", columns="zone", values="went", aggfunc="sum", fill_value=0).reindex(columns=Z, fill_value=0).reindex(d.index); S = p.pivot_table(index="row", columns="zone", values="went", aggfunc="size", fill_value=0).reindex(columns=Z, fill_value=0).reindex(d.index)
    X = np.column_stack([C, S[Z[1:]].to_numpy(float)]); a, b = F(miss, W, X, Y), F(~miss, W, X, Y); v = K.mix(a, b, q, 1 - q)
    res["spots"] = {z: {"players standing there": int(S[z].sum()), "share who went": round(W[z].sum() / S[z].sum(), 3), "V": K.show(v, i), "rebounds won per 100 misses": K.show(a, i, 4, 2), "price per jump shot": K.show(v, i, 2)} for i, z in enumerate(Z)}

    # threes only, the corner man: by the side of the floor the shot came from
    ab = json.loads("{}"); t = d.groupby("team").n.agg(["mean", "size"]); log = K.T.tables(K.T._saved("camera_match", "LeagueGameLog", dict(Counter=0, Direction="ASC", LeagueID="00", PlayerOrTeam="T", Season="2015-16", SeasonType="Regular Season", Sorter="DATE", DateFrom="", DateTo="")))["LeagueGameLog"]
    names = log.drop_duplicates("TEAM_ID").set_index("TEAM_ID").TEAM_ABBREVIATION; t.index = t.index.map(names); t = t.sort_values("mean"); res["teams"] = t["mean"].round(3).to_dict()
    res["going by player position in the count"] = {"0": float((d.n == 0).mean()), "1": float((d.n == 1).mean()), "2": float((d.n == 2).mean()), "3+": float((d.n >= 3).mean())}
    (K.OUT / "explore.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


main()
