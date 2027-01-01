"""EXPLORATORY, asked for by the owner after the locked result was seen. Is going to the glass only worth it for players who run a lot? Does it tire them?

python3 legs.py feet      reads the cameras: how far everyone ran. Writes <out>/legs_shots.parquet and legs_games.parquet. Several minutes
python3 legs.py           writes <out>/legs.json

Written down before it was run:
- Distance is added up from positions 5 times a second, only while the game clock runs, and steps faster than 32 feet a second are thrown out.
- A player's USUAL SPEED is his feet per second in EARLIER games of the season (at least 1,800 seconds on the floor). Runners are above the middle
  player-shot, the others below.
- His LOAD is the feet he ran in the last 180 seconds of game clock before the release, zero while he sat. Only shots with 180 seconds already played
  in the period, so nothing is cut off. Tired is above the middle player-shot.
- Changed after a review: the league's habit in the next line first used the whole half season. Now it uses earlier days only. No verdict changed.
- Who is WILLING: how much more often he went in EARLIER games than others do from the same distance (at least 100 shots). Below the middle is unwilling.
- Each test splits the goers in two kinds and gives each its own slope in the locked model, with the number of each kind among the four teammates held
  fixed. Main numbers: V for each kind, and the difference. The idea says V is lower for the players who don't run much, for tired ones and for unwilling ones.
- THE BILL IN FEET: how much farther a player runs in the 12 seconds after the release if he went, against the same player when he stayed, from a
  similar distance.
- LATER: V stops after one more trip. So also: on each shot, how many times the same four went in the last 180 seconds, and what it goes with for
  the points now (net), holding who is on the floor by their usual speed and load. If going wears them out, this is negative.
"""
import json
import sys
from multiprocessing import Pool
import numpy as np
import pandas as pd
import crash as K

DIR = K.T.OUT / "tables" / "movement"; WINDOW = 180


def one(a):
    f, s = a; d = pd.read_parquet(f, columns=["PERIOD", "TIME_MS", "GAME_CLOCK", "PLAYER_ID", "X", "Y"]); d = d[d.PLAYER_ID > 0].drop_duplicates(["TIME_MS", "PLAYER_ID"]); rows, tot = [], []
    for per, q in d.groupby("PERIOD"):
        w = q.pivot(index="TIME_MS", columns="PLAYER_ID", values=["X", "Y"]); clock = q.groupby("TIME_MS").GAME_CLOCK.first().reindex(w.index).to_numpy(float); t = w.index.to_numpy(float) / 1000
        keep = np.r_[True, np.diff(np.floor(t * 5)) > 0]; t, clock, ids = t[keep], clock[keep], w["X"].columns.to_numpy(); x, y = w["X"].to_numpy(float)[keep], w["Y"].to_numpy(float)[keep]
        dt = np.diff(t); run = (np.diff(clock) < 0) & (np.diff(clock) > -1); step = np.hypot(np.diff(x, axis=0), np.diff(y, axis=0)); seen = np.isfinite(step); near = (dt < .6)[:, None]
        step = np.where(seen & near & (step <= 32 * np.maximum(dt, .04)[:, None]), step, 0.); live = step * run[:, None]; on = (seen & near) * dt[:, None] * run[:, None]
        c, e, every = (np.vstack([np.zeros(len(ids)), v.cumsum(0)]) for v in (live, on, step)); tot += [(i, c[-1, j], e[-1, j]) for j, i in enumerate(ids)]; at = {i: j for j, i in enumerate(ids)}
        u = s[s.period == per]; low = np.minimum.accumulate(np.nan_to_num(clock, nan=720.))
        for r in u.itertuples():
            k = np.searchsorted(t, r.release); z = np.searchsorted(t, r.release + 12)
            if k >= len(t) or r.player not in at:
                continue
            j = at[r.player]; b = np.searchsorted(-low, -(low[k] + WINDOW)); rows.append((r.game, r.action, r.player, c[k, j] - c[b, j], e[k, j] - e[b, j], low[k], every[min(z, len(t) - 1), j] - every[k, j], t[min(z, len(t) - 1)] - t[k]))
    g = s.game.iloc[0]; return rows, [(g, s.date.iloc[0], *v) for v in tot]


def feet():
    s = pd.read_parquet(K.OUT / "shots.parquet"); s = K.jumpers(s)[["game", "action", "date", "period", "release"]]; p = pd.read_parquet(K.OUT / "players.parquet", columns=["game", "action", "player", "offense", "shooter"]); p = p[(p.offense == 1) & (p.shooter == 0)].merge(s, on=["game", "action"])
    import camera_match as C
    G = C.schedule(); G = G[G.GAME_ID.notna()].set_index("GAME_ID"); jobs = []
    for g, x in p.groupby("game"):
        r = G.loc[g]; f = DIR / f"{r.GAME_DATE}_{r.AWAY}_at_{r.HOME}.parquet"
        if f.exists():
            jobs.append((f, x))
    with Pool(8) as pool:
        r = pool.map(one, jobs, chunksize=4)
    pd.DataFrame([v for a in r for v in a[0]], columns=["game", "action", "player", "load", "on", "clock", "after", "after_s"]).to_parquet(K.OUT / "legs_shots.parquet"); pd.DataFrame([v for a in r for v in a[1]], columns=["game", "date", "player", "feet", "secs"]).groupby(["game", "date", "player"], as_index=False).sum().to_parquet(K.OUT / "legs_games.parquet"); print("games", len(jobs))


def load():
    """One row per teammate and shot, with usual speed, load and willingness. Nothing from the same day or later."""
    d, q, _ = K.study(); p = pd.read_parquet(K.OUT / "players.parquet"); p = p[(p.offense == 1) & (p.shooter == 0)].merge(d[["game", "action", "date", "team", "period"]].assign(row=d.index), on=["game", "action"])
    p["d0"], p["d1"] = np.hypot(p.x0, p.y0), np.hypot(p.x1, p.y1); p["went"] = K.went(p.d0, p.d1).astype(float); p["day"] = pd.to_datetime(p.date)
    g = pd.read_parquet(K.OUT / "legs_games.parquet"); g["day"] = pd.to_datetime(g.date); g = g.sort_values("day"); c = g.groupby("player")[["feet", "secs"]].cumsum() - g[["feet", "secs"]]; g["speed"] = np.where(c.secs >= 1800, c.feet / c.secs.clip(lower=1), np.nan); p = p.merge(g[["game", "player", "speed"]], on=["game", "player"], how="left")
    b = pd.cut(p.d0, [0, 4, 6, 8, 10, 12, 15, 18, 21, 24, 27, 30, 35, 99]); p["bin"] = b.cat.codes
    z = p.groupby(["bin", "day"]).went.agg(["sum", "size"]).reset_index().sort_values("day"); y = z.groupby("bin")[["sum", "size"]].cumsum() - z[["sum", "size"]]; z["usual"] = np.where(y["size"] >= 50, y["sum"] / y["size"].clip(lower=1), np.nan); p = p.merge(z[["bin", "day", "usual"]], on=["bin", "day"], how="left"); p["over"] = p.went - p.usual      # the league's habit from that distance, earlier days only
    h = p.groupby(["player", "game", "day"]).over.agg(**{"sum": "sum", "size": "count"}).reset_index().sort_values("day"); c = h.groupby("player")[["sum", "size"]].cumsum() - h[["sum", "size"]]; h["will"] = np.where(c["size"] >= 100, c["sum"] / c["size"].clip(lower=1), np.nan)
    p = p.merge(h[["game", "player", "will"]], on=["game", "player"], how="left").merge(pd.read_parquet(K.OUT / "legs_shots.parquet"), on=["game", "action", "player"], how="left"); p.loc[p.clock > 720 - WINDOW, "load"] = np.nan; p.loc[p.period > 4, "load"] = np.nan
    return d, q, p


def split(d, q, p, c):
    """V for goers above and below the middle of column c, each with its own slope. Goers without a rating get a third."""
    kind = np.where(p[c].isna(), 2, (p[c] > p[c].median()).astype(int)); N = np.column_stack([np.bincount(p.row, p.went * (kind == k), len(d)) for k in (0, 1, 2)]); M = np.column_stack([np.bincount(p.row, kind == k, len(d)) for k in (1, 2)]).astype(float)
    C = K.controls(d, pd.DataFrame(M, columns=["m1", "m2"])); miss = (d.made == 0).to_numpy(); F = K.Fit(d); Y = np.column_stack([d.net, d.second, d.next, d.quick, d.oreb * 100.]); a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = K.mix(a, b, q, 1 - q)
    f = lambda v, a, i: {"V": K.show(v, i, 0), "second chances": K.show(v, i, 1), "price, whole trip": K.show(v, i, 2), "price, first 7 s": K.show(v, i, 3), "rebounds per 100 misses": K.show(a, i, 4, 2)}     # noqa: E731
    gap = lambda z: {k: z[k][:, [0]] - z[k][:, [1]] if k != "est" else z[k][[0]] - z[k][[1]] for k in z}     # noqa: E731
    m = p.assign(k=kind); return {"middle": round(float(p[c].median()), 3), "low": f(v, a, 0), "high": f(v, a, 1), "low minus high": f(gap(v), gap(a), 0), "share who went, low and high": [round(float(m[m.k == k].went.mean()), 3) for k in (0, 1)], "start distance, low and high": [round(float(m[m.k == k].d0.mean()), 1) for k in (0, 1)], "goers, low, high, no rating": [int(N[:, k].sum()) for k in (0, 1, 2)]}


def bill(d, p):
    """Extra feet in 12 seconds for going, each player against himself, by where he started. Interval redraws games."""
    u = p[p.after_s.between(11.8, 13) & (p.after > 0)].copy(); u["far"] = pd.cut(u.d0, [0, 8, 14, 20, 26, 99], labels=False); k = u.groupby(["player", "far"]).ngroup().to_numpy(); n = np.bincount(k); x = u.went.to_numpy(float); y = u.after.to_numpy(float); g = pd.factorize(u.game)[0]; out = {}
    for nm, z in (("all", np.ones(len(u), bool)), ("started over 20 feet away", (u.d0 > 20).to_numpy())):
        xx, yy, kk = x[z], y[z], k[z]; m = np.maximum(np.bincount(kk, minlength=len(n)), 1); xx = xx - (np.bincount(kk, xx, len(n)) / m)[kk]; yy = yy - (np.bincount(kk, yy, len(n)) / m)[kk]; G = g.max() + 1; a, b = np.bincount(g[z], xx * yy, G), np.bincount(g[z], xx * xx, G); w = np.random.default_rng(6).multinomial(G, np.ones(G) / G, 2000); out[nm] = [round(float(v), 1) for v in (a.sum() / b.sum(), *np.percentile((w @ a) / (w @ b), [2.5, 97.5]))]
    return out | {"feet in those 12 s, stayed and went": u.groupby("went").after.mean().round(1).tolist(), "player-shots": len(u)}


def later(d, q, p):
    """Recent goes by the same four (last 180 s, same period), and the points on this shot."""
    s = p[["game", "team", "period", "player", "row", "went", "clock"]]
    s = s.sort_values("clock", ascending=False); R, H = np.zeros(len(d)), np.zeros(len(d))
    for _, x in s.groupby(["game", "period", "player"]):
        t, w, r = x.clock.to_numpy(), x.went.to_numpy(), x.row.to_numpy(); m = (t[None, :] > t[:, None]) & (t[None, :] <= t[:, None] + WINDOW); R[r] += m @ w; H[r] += m.sum(1)
    m = p.groupby("row").agg(load=("load", "mean"), speed=("speed", "mean"), will=("will", "mean"), clock=("clock", "first"), ok=("load", lambda v: v.notna().all())); m = m.reindex(d.index); ok = (m.ok == True).to_numpy() & m[["speed", "will"]].notna().all(axis=1).to_numpy()     # noqa: E712
    e = d[ok].reset_index(drop=True); X = m[ok][["load", "speed", "will"]].reset_index(drop=True).assign(shots=H[ok], n=e.n); C = K.controls(e, X); miss = (e.made == 0).to_numpy(); F = K.Fit(e); Y = np.column_stack([e.net, e.next, e.oreb * 100.]); a, b = F(miss, R[ok], C, Y), F(~miss, R[ok], C, Y); v = K.mix(a, b, q, 1 - q)
    return {"shots": int(ok.sum()), "recent goes, mean": round(float(R[ok].mean()), 2), "net points now, per recent go": K.show(v), "opponents' next trip, per recent go": K.show(v, 0, 1), "rebounds per 100 misses, per recent go": K.show(a, 0, 2, 2)}


def job(k):
    d, q, p = load(); return bill(d, p) if k == "bill" else later(d, q, p) if k == "later" else split(d, q, p, k)


if __name__ == "__main__" and sys.argv[1:] == ["feet"]:
    feet()
elif __name__ == "__main__":
    ks = ["speed", "load", "will", "bill", "later"]
    with Pool(4) as pool:
        res = dict(zip(ks, pool.map(job, ks, chunksize=1)))
    (K.OUT / "legs.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res))
