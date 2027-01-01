"""Secondary checks 2, 3, 4, 6 and 7 of the plan. All descriptive: none can change the verdict. Run through result.py extra."""
import json
import common as C
import numpy as np
import pandas as pd

YEARS = list(range(2007, 2024)); NAMES = ["rim", "other two", "three", "free throw"]


def slope_iv(tab, side, Y, w=None, B=2000):
    """Split-sample slopes of the outcomes Y on one percentage, with the plan's intervals."""
    t = tab[side]; me = dict(P=t["P"], w=t["w"] if w is None else w, Y=Y); F, S = t["P"].shape[1:]; rng = np.random.default_rng(4)
    e = C.slopes(me, None, np.ones((1, F)), "team")[0]
    d = {by: C.slopes(me, None, rng.multinomial(n, np.ones(n) / n, size=B).astype(float), by) for by, n in (("team", F), ("season", S))}; out = []
    for j in range(len(Y)):
        iv = max((np.percentile(v[:, j], [2.5, 97.5]) for v in d.values()), key=lambda z: z[1] - z[0]); out.append(dict(est=float(e[j]), lo=float(iv[0]), hi=float(iv[1])))
    return out


def box(data, years):
    b = pd.concat([pd.read_parquet(data / f"tb_{y}.parquet", columns=["game_id", "season_type", "game_date", "team_id", "team_score", "field_goals_made", "field_goals_attempted", "three_point_field_goals_made", "turnovers"]).assign(season=y) for y in years])
    for c in ("game_id", "team_id", "team_score", "field_goals_made", "field_goals_attempted", "three_point_field_goals_made", "turnovers"):
        b[c] = pd.to_numeric(b[c], errors="coerce")
    bad = set(pd.read_csv(data / "built/dropped.csv").game_id); b = b[(b.season_type == 2) & ~b.game_id.isin(bad)]
    b = b.merge(b[["game_id", "team_id", "team_score", "field_goals_made", "field_goals_attempted", "three_point_field_goals_made", "turnovers"]], on="game_id", suffixes=("", "_o"))
    return b[b.team_id != b.team_id_o].drop_duplicates(["game_id", "team_id"])


def rows(data, years):
    """One row per team and game: live misses and rebounds at each end (garbage time out), possessions, points, shooting."""
    m, p = C.read(data, years); _, pa = C.read(data, years, garbage=None); b = box(data, years); key = ["game_id", "team"]
    a = m.groupby(["game_id", "team"]).oreb.agg(n="size", o="sum").reset_index(); d = m.groupby(["game_id", "opp"]).oreb.agg(nd="size", od="sum").reset_index().rename(columns={"opp": "team"})
    q = pa.groupby(["game_id", "team"]).size().rename("poss").reset_index(); q2 = pa.groupby(["game_id", "opp"]).size().rename("poss_o").reset_index().rename(columns={"opp": "team"})
    t = b.rename(columns={"team_id": "team"}); t["game_id"] = t.game_id.astype(int); t["team"] = t.team.astype(int)
    for x in (a, d, q, q2):
        t = t.merge(x, on=key)
    return t.sort_values(["season", "team", "game_date", "game_id"])


def agg(t):
    g = t.groupby(["season", "team"])[["n", "o", "nd", "od", "poss", "poss_o", "team_score", "team_score_o", "field_goals_made", "field_goals_attempted", "three_point_field_goals_made", "turnovers",
                                       "field_goals_made_o", "field_goals_attempted_o", "three_point_field_goals_made_o", "turnovers_o"]].sum()
    r = pd.DataFrame(dict(oreb=100 * g.o / g.n, dreb=100 - 100 * g.od / g.nd, net=100 * (g.team_score / g.poss - g.team_score_o / g.poss_o),
                          efg=100 * (g.field_goals_made + .5 * g.three_point_field_goals_made) / g.field_goals_attempted, tov=100 * g.turnovers / g.poss,
                          efg_o=100 * (g.field_goals_made_o + .5 * g.three_point_field_goals_made_o) / g.field_goals_attempted_o, tov_o=100 * g.turnovers_o / g.poss_o))
    return (r - r.groupby("season").transform("mean")).reset_index()


def ols(t, y, x, B=2000, seed=9):
    """Least squares inside seasons, with franchises redrawn. Returns estimates, and the ratio of the first two."""
    X, v, f = t[x].to_numpy(float), t[y].to_numpy(float), pd.factorize(t.team)[0]; rng = np.random.default_rng(seed); k = X.shape[1]
    XX = np.stack([X[f == i].T @ X[f == i] for i in range(f.max() + 1)]); Xy = np.stack([X[f == i].T @ v[f == i] for i in range(f.max() + 1)])
    e = np.linalg.solve(XX.sum(0), Xy.sum(0)); w = rng.multinomial(len(XX), np.ones(len(XX)) / len(XX), size=B)
    d = np.linalg.solve(np.einsum("bf,fij->bij", w, XX), np.einsum("bf,fi->bi", w, Xy)[..., None])[..., 0]; out = {}
    for j in range(k):
        out[x[j]] = dict(est=float(e[j]), lo=float(np.percentile(d[:, j], 2.5)), hi=float(np.percentile(d[:, j], 97.5)))
    if k > 1:
        out["ratio"] = dict(est=float(e[0] / e[1]), lo=float(np.percentile(d[:, 0] / d[:, 1], 2.5)), hi=float(np.percentile(d[:, 0] / d[:, 1], 97.5)))
    return out, e


def extra(data, out):
    r = {}; m, p = C.read(data, YEARS); C.halves(m, p); full = C.tables(m, p, YEARS); quick = C.tables(m, p, YEARS, opp="opp_quick", pts="quick")
    for side, nm in (("off", "b_O"), ("dfn", "b_D")):                                                     # 2. fast breaks and the rest
        q, a = quick[side]["Y"][0], full[side]["Y"][0]; e = slope_iv(full, side, [q, a - q, a]); r["2 " + nm] = dict(fast=e[0], rest=e[1], all=e[2])
    first = C.cube(p, "team", "first_pts", full["teams"], full["years"]) / C.cube(p, "team", None, full["teams"], full["years"])          # 3. the roster price
    r["3 roster price"] = dict(no_controls=slope_iv(full, "off", [first], w=[])[0], shot_mix_held=slope_iv(full, "off", [first])[0])
    s = full["S"]; F = 30; w = np.random.default_rng(4).multinomial(F, np.ones(F) / F, size=2000).astype(float); one = np.ones((1, F)); c = lambda v: dict(est=float(v[0][0]), lo=float(np.percentile(v[1], 2.5)), hi=float(np.percentile(v[1], 97.5)))   # 4. S
    mix = s[1].sum((0, 1, 3)) / s[1].sum(); by = {}
    for a, y in enumerate(full["years"]):
        by[int(y)] = c([C.gain(s[:, :, a:a + 1], z, "team")[0] for z in (one, w)])
    r["4 S by season"] = by; r["4 S kinds held fixed"] = c([C.gain(s, z, "team")[1] @ mix for z in (one, w)]); r["4 S_k"] = {n: c([C.gain(s, z, "team")[1][:, j] for z in (one, w)]) for j, n in enumerate(NAMES)}
    t0 = rows(data, YEARS); a0 = agg(t0); assert len(a0) == 510                                          # 6. net rating
    r["6 net rating"] = dict(rebounding_only=ols(a0, "net", ["oreb", "dreb"])[0], shooting_and_turnovers_held=ols(a0, "net", ["oreb", "dreb", "efg", "efg_o", "tov", "tov_o"])[0])
    R = json.load(open(out / "main.json"))["R_make"]["est"]; W = json.load(open(out / "graph.json"))["implied_weight"]; weights = {"R": R, "1 to 1": 1., "the owner's line": W}     # 7. the future
    def split(t):
        k = t.groupby(["season", "team"]).cumcount(); n = t.groupby(["season", "team"]).game_id.transform("size"); return agg(t[k < n // 2]).merge(agg(t[k >= n // 2])[["season", "team", "net"]], on=["season", "team"], suffixes=("", "_later"))
    old, new = split(t0), split(rows(data, [2024, 2025, 2026])); hold = ["efg", "efg_o", "tov", "tov_o"]; err = {}
    for nm, wt in weights.items():
        for z in (old, new):
            z["score"] = (wt * z.oreb + z.dreb) / (wt + 1)
        _, e = ols(old, "net_later", ["score"] + hold); err[nm] = (new.net_later - new[["score"] + hold].to_numpy() @ e).to_numpy() ** 2; r[f"7 future, {nm}"] = dict(rmse=float(np.sqrt(err[nm].mean())), coefficient=float(e[0]))
    _, e = ols(old, "net_later", hold); err["none"] = (new.net_later - new[hold].to_numpy() @ e).to_numpy() ** 2; r["7 future, no rebounding"] = dict(rmse=float(np.sqrt(err["none"].mean())))
    f = pd.factorize(new.team)[0]; ww = np.random.default_rng(10).multinomial(30, np.ones(30) / 30, size=4000)[:, f]
    for x, y in (("R", "1 to 1"), ("R", "the owner's line"), ("1 to 1", "the owner's line"), ("R", "none")):
        d = np.sqrt((ww * err[x]).sum(1) / ww.sum(1)) - np.sqrt((ww * err[y]).sum(1) / ww.sum(1)); r[f"7 {x} minus {y}, error"] = dict(est=float(np.sqrt(err[x].mean()) - np.sqrt(err[y].mean())), lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)))
    for k, v in r.items():
        print(k, json.dumps(v, default=lambda q: round(float(q), 4)) if k[0] != "4" else {a: (round(b["est"], 3), round(b["lo"], 3), round(b["hi"], 3)) if isinstance(b, dict) else round(b, 3) for a, b in v.items()})
    return r
