"""EXPLORATORY, asked for by the owner after the locked result was seen. Does going to the glass cost more against a good transition offense?

python3 transition.py     writes <out>/transition.json

Written down before it was run:
- An opponent's TRANSITION number is its points in the first 7 seconds per trip, on trips that start after a defensive rebound or a made
  basket. It uses only games before the shot's date: all of 2014-15 and the earlier games of 2015-16, pooled trip by trip. It comes from
  ESPN's play-by-play, built by study 04, not from the camera games.
- It is put in steps of one standard deviation among the 30 teams' numbers, and joins the locked model twice: alone, and times the number who went.
- The idea says: against better transition teams the PRICE of one more goer is higher, and V is lower. Main number: the change in the price
  in the first 7 seconds, because the whole-trip price is too noisy to show anything but a huge change. All are reported.
- Added after the first run: intervals also redraw whole opponents, because 30 teams carry the ratings. They got a little wider.
- Checks: last season only, this season only, after defensive rebounds only, the best and worst third, holding the opponent's other scoring fixed,
  and (LATER GAMES INCLUDED, so a description only) the whole of 2015-16 without the game itself.
"""
import json
from multiprocessing import Pool
import numpy as np
import pandas as pd
import crash as K
from pathlib import Path

B4 = Path("~/nba-reruns/04-rebounding-value/data").expanduser(); STARTS = ["after_def_rebound", "after_made_fg"]


def ids():
    """ESPN's team number to NBA.com's, by the last word of the name."""
    log = K.T.tables(K.T._saved("camera_match", "LeagueGameLog", dict(Counter=0, Direction="ASC", LeagueID="00", PlayerOrTeam="T", Season="2015-16", SeasonType="Regular Season", Sorter="DATE", DateFrom="", DateTo="")))["LeagueGameLog"]
    a = log.drop_duplicates("TEAM_ID").set_index(log.drop_duplicates("TEAM_ID").TEAM_NAME.str.split().str[-1]).TEAM_ID
    t = pd.read_parquet(B4 / "tb_2016.parquet").drop_duplicates("team_id"); m = {int(i): int(a[n.split()[-1]]) for i, n in zip(t.team_id, t.team_display_name) if n.split()[-1] in a.index}; assert len(set(m.values())) == 30; return m, log.drop_duplicates("TEAM_ID").set_index("TEAM_ID").TEAM_ABBREVIATION


def table():
    m, names = ids(); p = pd.concat([pd.read_parquet(B4 / f"built/poss_{y}.parquet") for y in (2015, 2016)]); p = p[~p.garbage & p.team.isin(m)]; p["team"] = p.team.map(m); p["date"] = pd.to_datetime(p.date); p["slow"] = p.pts - p.quick
    return p[p.start_type.isin(STARTS)], names


def rate(p, d, what="quick", seasons=(2015, 2016), starts=STARTS, later=False):
    """Each shot's opponent: points per trip over the games allowed. In steps of one standard deviation."""
    q = p[p.season.isin(seasons) & p.start_type.isin(starts)]; g = q.groupby(["team", "date"])[what].agg(["sum", "size"]).reset_index().sort_values("date"); day = pd.to_datetime(d.date); out = np.full(len(d), np.nan)
    for t, x in g.groupby("team"):
        u = (d.opp == t).to_numpy(); s, n, dt = x["sum"].to_numpy(float), x["size"].to_numpy(float), x.date.to_numpy()
        if later:
            same = np.array([dt == v for v in day[u].to_numpy()]); out[u] = (s.sum() - same @ s) / (n.sum() - same @ n)
        else:
            k = np.searchsorted(dt, day[u].to_numpy(), side="left"); cs, cn = np.r_[0, s.cumsum()], np.r_[0, n.cumsum()]; v = np.where(cn[k] >= 200, cs[k] / np.maximum(cn[k], 1), np.nan); out[u] = v
    sd = pd.Series(out).groupby(d.opp.to_numpy()).mean().std(); return (out - np.nanmean(out)) / sd, sd


class Fit(K.Fit):
    """The locked study's fit, with whole OPPONENTS redrawn as a third way, since the rating belongs to them. show() gives the widest of the three."""
    def __init__(self, d, B=2000):
        super().__init__(d, B=B); self.other = K.Fit(d.assign(team=d.opp), B=B)

    def __call__(self, *a):
        out = super().__call__(*a); self.other.w = {"team": self.other.w["team"]} | {"game": self.other.w["game"][:20]}; out["opp"] = self.other(*a)["team"]; return out


def show(r, i=0, j=0, nd=4):
    iv = [np.percentile(r[k][:, i, j], [2.5, 97.5]) for k in ("game", "team", "opp")]; lo, hi = max(iv, key=lambda v: v[1] - v[0]); return [round(float(x), nd) for x in (r["est"][i, j], lo, hi)]


def run(d, q, T, extra=None, B=2000):
    ok = ~np.isnan(T); d = d[ok].reset_index(drop=True); T = T[ok]; add = {"T": T}; cols = [d.n, d.n * T]
    if extra is not None:
        add["X"] = extra[ok]; cols.append(d.n * extra[ok])
    C = K.controls(d, pd.DataFrame(add)); miss = (d.made == 0).to_numpy(); F = Fit(d, B=B); N = np.column_stack(cols); Y = np.column_stack([d.net, d.second, d.next, d.quick, d.oreb * 100.]); a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = K.mix(a, b, q, 1 - q)
    f = lambda i: {"price, first 7 s": show(v, i, 3), "price, whole trip": show(v, i, 2), "V": show(v, i, 0), "second chances": show(v, i, 1), "rebounds per 100 misses": show(a, i, 4, 2), "price after misses, first 7 s": show(a, i, 3), "price after makes, first 7 s": show(b, i, 3)}     # noqa: E731
    return {"shots": len(d), "average opponent": f(0), "change per step of transition": f(1)}


def thirds(d, q, T):
    ok = ~np.isnan(T); d = d[ok].reset_index(drop=True); g = pd.qcut(T[ok], 3, labels=False); C = K.controls(d, pd.DataFrame({"m": g == 1, "h": g == 2}).astype(float)); miss = (d.made == 0).to_numpy(); F = Fit(d); N = np.column_stack([d.n * (g == i) for i in range(3)]); Y = np.column_stack([d.net, d.second, d.next, d.quick]); a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = K.mix(a, b, q, 1 - q)
    r = {nm: {"V": show(v, i, 0), "price, whole trip": show(v, i, 2), "price, first 7 s": show(v, i, 3), "went per shot": round(float(d.n[g == i].mean()), 3)} for i, nm in enumerate(("worst third", "middle", "best third"))}
    gap = {k: (v[k][:, [2]] - v[k][:, [0]]) if k != "est" else v[k][[2]] - v[k][[0]] for k in v}; r["best minus worst"] = {n: show(gap, 0, j) for n, j in (("V", 0), ("price, whole trip", 2), ("price, first 7 s", 3))}; return r


def job(k):
    d, q, _ = K.study(); p, names = table(); T, sd = rate(p, d)
    if k == "ratings":
        by = pd.Series(T).groupby(d.opp).mean().rename(index=names).sort_values().round(2); return {"one step, points per trip": round(float(sd), 4), "shots without a rating": int(np.isnan(T).sum()), "teams": by.to_dict()}
    if k == "opponents' points per step, no controls: first 7 s, whole trip":
        return [round(float(np.polyfit(T, d[c], 1)[0]), 4) for c in ("quick", "next")]
    if k == "change in players who went, per step":
        M = np.column_stack([np.ones(len(d)), d[["distance", "three", "home", "n8", "sec"]].astype(float), pd.get_dummies(d.team, drop_first=True).astype(float)]); return show(Fit(d)(np.ones(len(d), bool), T, M, d.n))
    if k == "thirds":
        return thirds(d, q, T)
    return run(d, q, T, rate(p, d, "slow")[0]) if k == "holding the opponent's other scoring" else run(d, q, rate(p, d, **RUNS[k])[0])


RUNS = {"MAIN": {}, "last season only": dict(seasons=(2015,)), "this season only, 200+ trips": dict(seasons=(2016,)), "after defensive rebounds only": dict(starts=STARTS[:1]), "whole of 2015-16, LATER GAMES INCLUDED": dict(seasons=(2016,), later=True)}

if __name__ == "__main__":
    ks = ["ratings", "opponents' points per step, no controls: first 7 s, whole trip", "change in players who went, per step", "thirds", "holding the opponent's other scoring", *RUNS]
    with Pool(4) as pool:
        res = dict(zip(ks, pool.map(job, ks, chunksize=1)))
    (K.OUT / "transition.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
