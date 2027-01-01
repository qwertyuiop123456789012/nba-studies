"""Step 3 of the crash study: what one more player going to the glass is worth, and what it costs.

python3 crash.py --power    made-up results only: real shots matched to results drawn from OTHER shots, so no real link is ever seen
python3 crash.py            the real thing. Only after ../plan.md is locked

A player WENT TO THE GLASS if, when the ball reached the rim, he was within 8 feet of it, or had come at least 5 feet closer since the
release and was within 18 feet. The shooter is not counted, so a shot has 0 to 4 who went.
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from draw_marks import jumpers, OUT, ROOT

sys.path.insert(0, str(ROOT / "tracking"))
import tracking as T      # noqa: E402

HERE = Path(__file__).resolve().parents[1]


def went(d0, d1, near=8, gain=5, far=18):
    return (d1 <= near) | ((d0 - d1 >= gain) & (d1 <= far))


def bigs():
    """Who is a big man: any listing with center in it, or plain forward-center."""
    f = pd.concat([pd.read_parquet(x) for x in (T.OUT / "tables" / "movement").glob("*_players.parquet")]).drop_duplicates("PLAYER_ID")
    return set(f.PLAYER_ID[f.POSITION.fillna("").str.contains("C")])


def shots(**rule):
    """One row per shot in the study: positions and situation. No results."""
    s = jumpers(pd.read_parquet(OUT / "shots.parquet")); p = pd.read_parquet(OUT / "players.parquet"); p = p.merge(s[["game", "action"]], on=["game", "action"])
    p["d0"], p["dm"], p["d1"] = np.hypot(p.x0, p.y0), np.hypot(p.xm, p.ym), np.hypot(p.x1, p.y1); p["went"] = went(p.d0, p.d1, **rule); p["big"] = p.player.isin(bigs()); p["early"] = p.d0 - p.dm >= 2.5
    p["back"] = (p.d1 - p.d0 >= 5) & (p.d1 > 25); p["ran"] = p.went & (p.d0 > 8); p["went_big"] = p.went & p.big
    # speed towards the basket over the 0.4 seconds before the release (feet a second; 0 if not seen), and whether the way in is clear
    p["speed"] = ((np.hypot(p.xb, p.yb) - p.d0) / .4).fillna(0).clip(-20, 20); p = p.sort_values(["game", "action", "offense"], kind="stable").reset_index(drop=True); n = len(p) // 10
    x, y, off, d0 = (p[c].to_numpy().reshape(n, 10) for c in ("x0", "y0", "offense", "d0")); assert (off.sum(1) == 5).all() and (off[:, :5] == 0).all(); clear = np.zeros((n, 10))
    for i in range(5, 10):                                                # a defender is in the way if he is nearer the basket and within 4 feet of the straight line to it
        ux, uy = x[:, [i]] / d0[:, [i]], y[:, [i]] / d0[:, [i]]; along = x[:, :5] * ux + y[:, :5] * uy; side = np.abs(x[:, :5] * uy - y[:, :5] * ux); clear[:, i] = ~((along > 0) & (along < d0[:, [i]]) & (side <= 4)).any(1)
    p["clear"] = clear.ravel()
    k = ["game", "action"]; mate = p[(p.offense == 1) & (p.shooter == 0)]; opp = p[p.offense == 0]; o = mate.groupby(k).agg(n=("went", "sum"), early=("early", "sum"), bigs_o=("big", "sum"), back=("back", "sum"), ran=("ran", "sum"), n_big=("went_big", "sum"), n8=("d0", lambda v: (v <= 8).sum()))
    o = o.join(opp.groupby(k).agg(bigs_d=("big", "sum"), opp_near=("d1", lambda v: (v <= 8).sum())))
    for nm, q, m in (("o", mate, 4), ("d", opp, 5)):
        w = q.sort_values([*k, "d0"]); w["i"] = w.groupby(k).cumcount(); 
        for v, c in (("d0", nm), ("speed", "speed"), ("clear", "clear")) if nm == "o" else (("d0", nm),):
            z = w.pivot(index=k, columns="i", values=v); z.columns = [f"{c}{i}" for i in range(m)]; o = o.join(z)
    return s.merge(o.reset_index(), on=k)


def study(**rule):
    """The shots, with results beside them, and the share of all such shots that miss. Exclusions as in the plan."""
    s = shots(**rule); a = pd.read_parquet(OUT / "after.parquet"); fine = ~a.garbage & ~a.andone & (a.sec >= 24)
    every = pd.read_parquet(OUT / "shots.parquet")[["game", "action", "listed"]].merge(a[fine], on=["game", "action"]); every = every[every.listed.between(15, 30)]
    d = s.drop(columns=["team", "period", "sec"]).merge(a[fine], on=["game", "action"]); return d.reset_index(drop=True), 1 - every.made.mean(), len(every)


def controls(d, extra=None):
    c = {"one": np.ones(len(d)), "distance": d.distance, "side": d.sy.abs(), "deep": d.sx, "three": d.three, "home": d.home, "lead": d.lead.clip(-25, 25), "lead2": d.lead.clip(-25, 25) ** 2, "left": d.sec / 720,
         "bigs_o": d.bigs_o, "bigs_d": d.bigs_d, "n8": d.n8, "flight": d.flight}
    c.update({k: d[k] for k in ["o0", "o1", "o2", "o3", "d0", "d1", "d2", "d3", "d4", *[f"{a}{i}" for a in ("speed", "clear") for i in range(4)]]}); X = pd.DataFrame(c).astype(float)
    sc = pd.cut(d.shot_clock.fillna(-1), [-2, -.5, 4, 7, 10, 14, 18, 25], labels=False)
    X = pd.concat([X] + [pd.get_dummies(v, prefix=nm, drop_first=True).astype(float) for nm, v in (("off", d.team), ("def", d.opp), ("per", d.period.clip(upper=5)), ("clock", sc))] + ([extra] if extra is not None else []), axis=1)
    X = X.to_numpy(); X[:, 1:] = (X[:, 1:] - X[:, 1:].mean(0)) / np.maximum(X[:, 1:].std(0), 1e-9); return X[:, np.r_[True, X[:, 1:].std(0) > 0]]


class Fit:
    """Slopes on `n` (one or more columns), in every redraw of games and of shooting teams. The same redraws for every fit."""
    def __init__(self, d, B=2000, seed=6):
        self.g, self.u = pd.factorize(d.game); self.t, tu = pd.factorize(d.team); r = np.random.default_rng(seed); self.w = {}
        for k, m in (("game", len(self.u)), ("team", len(tu))):
            self.w[k] = np.stack([np.bincount(r.integers(0, m, m), minlength=m) for _ in range(B)]).astype(float)

    def __call__(self, use, N, C, Y):
        N = np.asarray(N, float).reshape(len(use), -1)[use]; Y = np.asarray(Y, float).reshape(len(use), -1)[use]; Z = np.column_stack([N, C[use]]); p = N.shape[1]
        out = {"est": np.linalg.lstsq(Z, Y, rcond=None)[0][:p]}; ridge = 1e-6 * np.eye(Z.shape[1]) * len(Z)
        for k, i in (("game", self.g[use]), ("team", self.t[use])):
            m = self.w[k].shape[1]; order = np.argsort(i, kind="stable"); cut = np.searchsorted(i[order], np.arange(m + 1)); Zs, Ys = Z[order], Y[order]
            A = np.stack([Zs[a:b].T @ Zs[a:b] for a, b in zip(cut, cut[1:])]).reshape(m, -1); b_ = np.stack([Zs[a:b].T @ Ys[a:b] for a, b in zip(cut, cut[1:])]).reshape(m, -1); res = []
            for w in np.array_split(self.w[k], 20):
                res.append(np.linalg.solve((w @ A).reshape(len(w), Z.shape[1], -1) + ridge, (w @ b_).reshape(len(w), Z.shape[1], -1))[:, :p])
            out[k] = np.concatenate(res)
        return out


def mix(a, b, wa, wb):
    return {k: wa * a[k] + wb * b[k] for k in a}


def show(r, i=0, j=0, nd=4):
    iv = [np.percentile(r[k][:, i, j], [2.5, 97.5]) for k in ("game", "team")]; lo, hi = max(iv, key=lambda v: v[1] - v[0]); return [round(float(x), nd) for x in (r["est"][i, j], lo, hi)]


def power(runs=200):
    """Results shuffled among makes and among misses, so the true value of going is zero. The spread of what comes back is the noise."""
    d, q, n = study(); C = controls(d); miss = (d.made == 0).to_numpy(); r = np.random.default_rng(1); y = d.net.to_numpy(float); got = []
    print("shots in the study", len(d), "of", n, "| misses", miss.sum(), "makes", (~miss).sum(), "| share missed in all", round(q, 4), "| who went, 0 to 4:", d.n.value_counts(normalize=True).sort_index().round(3).to_dict())
    H = {}
    for k, u in (("miss", miss), ("make", ~miss)):
        e = d.n[u] - C[u] @ np.linalg.lstsq(C[u], d.n[u], rcond=None)[0]; H[k] = (e / (e @ e)).to_numpy(); print(k, "sd of who went", round(d.n[u].std(), 3), "after controls", round(e.std(), 3))
    for _ in range(runs * 10):
        a, b = H["miss"] @ r.permutation(y[miss]), H["make"] @ r.permutation(y[~miss]); got.append((q * a + (1 - q) * b, a, b))
    g = np.array(got); se = g.std(0); print("noise (sd) in: value per shot, on misses, on makes", se.round(4), "| found 80% of the time if the truth is", (2.8 * se).round(4))
    F = Fit(d, B=500); wide = []
    for _ in range(5):
        z = y.copy(); z[miss] = r.permutation(y[miss]); z[~miss] = r.permutation(y[~miss]); m = mix(F(miss, d.n, C, z), F(~miss, d.n, C, z), q, 1 - q); s = show(m); wide.append((s[2] - s[1]) / 3.92)
    print("the same noise as the redraws see it", np.round(wide, 4))


def dummies(v, least=300):
    """One column per player on the floor, for players seen on at least `least` shots."""
    m = pd.get_dummies(v.stack()).groupby(level=0).max(); return m.loc[:, m.sum() >= least].astype(float)


def main(what="n", rule=None, extra=None, keep=None, B=2000, full=False, data=None):
    """V and its parts. `what` is the column counted as going."""
    d, q, n = data if data is not None else study(**(rule or {}))
    if keep is not None:
        k = keep(d); d = d[k].reset_index(drop=True); q = 1 - d.made.mean() if n is None else q
    C = controls(d, None if extra is None else extra(d)); miss = (d.made == 0).to_numpy(); F = Fit(d, B=B); N = d[what]; Y = np.column_stack([d.net, d.oreb * 100., d.second, d.next, d.quick, np.where(d.oreb, 0, d.next), np.where(d.oreb, d.next, 0)])
    a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = mix(a, b, q, 1 - q); nd = 4
    r = {"V": show(v), "misses: net": show(a), "makes: net": show(b), "misses: rebounds won per 100": show(a, j=1, nd=2), "misses: second-chance points": show(a, j=2), "misses: opponent's next trip": show(a, j=3), "makes: opponent's next trip": show(b, j=3),
         "misses: opponent, first 7 s": show(a, j=4), "makes: opponent, first 7 s": show(b, j=4), "shots": [int(miss.sum()), int((~miss).sum())], "q": round(float(q), 4), "mean who went": round(float(N.mean()), 3)}
    if full:                                                              # balance: does the same number go on makes and misses?
        g = F(np.ones(len(d), bool), d.made, C, N); r["balance: more who went on makes"] = show(g); db = (d.made == 0) & ~d.oreb; f = F(db.to_numpy(), N, C, d.next); r["after a defensive rebound: opponent's next trip"] = show(f)
        r["price after a make minus after a defensive rebound"] = show({k: b[k][:, [0]][:, :, [3]] - f[k] if k != "est" else b[k][:, [3]] - f[k] for k in b}); S = 1.16
        r["tipping point per 100, near end and V"] = [round(100 * r["V"][1] / (q * S), 2), round(100 * r["V"][0] / (q * S), 2)]
    return r


def ladder(d, q):
    """0 to 1, 1 to 2, and 2 to 3 or more goers: three steps in place of one slope."""
    C = controls(d); miss = (d.made == 0).to_numpy(); F = Fit(d); N = np.column_stack([d.n >= 1, d.n >= 2, d.n >= 3]).astype(float); Y = np.column_stack([d.net, d.oreb * 100., d.next]); a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = mix(a, b, q, 1 - q)
    return {s: {"V": show(v, i), "rebounds": show(a, i, 1, 2), "price after makes": show(b, i, 2)} for i, s in enumerate(("0 to 1", "1 to 2", "2 to 3+"))}


def groups(d, q):
    """Raw averages by number who went, for the picture. No controls."""
    g = d.assign(k=d.n.clip(upper=3)).groupby(["made", "k"]).agg(shots=("net", "size"), oreb=("oreb", "mean"), next=("next", "mean"), net=("net", "mean")).round(4); return {f"{'make' if a else 'miss'} {b}": v for (a, b), v in g.to_dict("index").items()}


def everyone(loose):
    """The study's data with the last 24 seconds or garbage time put back."""
    s = shots(); a = pd.read_parquet(OUT / "after.parquet"); fine = ~a.andone & ((a.sec >= 24) | (loose == "end")) & (~a.garbage | (loose == "garbage")); e = pd.read_parquet(OUT / "shots.parquet")[["game", "action", "listed"]].merge(a[fine], on=["game", "action"]); e = e[e.listed.between(15, 30)]
    return s.drop(columns=["team", "period", "sec"]).merge(a[fine], on=["game", "action"]).reset_index(drop=True), 1 - e.made.mean(), len(e)


def locked():
    plan = json.loads((HERE / "study.json").read_text())["locked_plans"]; assert plan, "lock the plan first"
    base = study(); d, q, _ = base; res = {}
    def put(k, v):
        res[k] = v; print("\n" + k); print(json.dumps(v, indent=1) if not isinstance(v, dict) or "V" not in v else "\n".join(f"  {a}: {b}" for a, b in v.items()), flush=True)
    put("MAIN", main(data=base, full=True)); put("early version", main("early", data=base)); put("raw averages", groups(d, q)); put("steps", ladder(d, q))
    p = pd.read_parquet(OUT / "players.parquet").merge(d[["game", "action"]].assign(row=d.index), on=["game", "action"]); p["i"] = p.groupby(["row", "offense"]).cumcount()
    who = {s: p[p.offense == s].pivot(index="row", columns="i", values="player") for s in (1, 0)}; B = 2000
    put("a separate average for each player", main(data=base, B=B, extra=lambda x: pd.concat([dummies(who[1]).add_prefix("o"), dummies(who[0]).add_prefix("d")], axis=1).reindex(x.index, fill_value=0)))
    put("a separate average for each team in each game", by_game(d, q))
    for nm, r in (("near 6 feet", dict(near=6)), ("near 10 feet", dict(near=10)), ("4 feet gained", dict(gain=4)), ("6 feet gained", dict(gain=6))):
        put("rule: " + nm, main(rule=r, B=B))
    put("only players who ran in", main("ran", data=base, B=B)); put("players who ran back", main("back", data=base, B=B))
    for nm, f in (("threes", lambda x: x.three), ("long twos", lambda x: ~x.three)):
        a = pd.read_parquet(OUT / "after.parquet"); e = pd.read_parquet(OUT / "shots.parquet")[["game", "action", "listed", "three"]].merge(a[~a.garbage & ~a.andone & (a.sec >= 24)], on=["game", "action"]); e = e[e.listed.between(15, 30)]; qq = 1 - e.made[f(e)].mean()
        put(nm, main(data=(d, qq, 1), keep=f, B=B))
    put("centers and everyone else", by_size(d, q)); put("last 24 seconds put back", main(data=everyone("end"), B=B)); put("garbage time put back", main(data=everyone("garbage"), B=B))
    (OUT / "crash.json").write_text(json.dumps(res, indent=1))


def by_game(d, q):
    C = controls(d)[:, 1:]; C = C[:, :-1]; key = pd.factorize(d.game + d.team.astype(str))[0]; miss = (d.made == 0).to_numpy(); F = Fit(d, B=2000); out = []
    for u in (miss, ~miss):
        V = np.column_stack([d.n, C, d.net]).astype(float)[u]; k = key[u]; c = np.maximum(np.bincount(k), 1); V = V - np.stack([np.bincount(k, V[:, j]) / c for j in range(V.shape[1])], 1)[k]
        full = np.zeros((len(d), V.shape[1])); full[u] = V; X = full[:, 1:-1]; X = X[:, X[u].std(0) > 1e-6]; out.append(F(u, full[:, 0], X, full[:, -1]))
    return {"V": show(mix(out[0], out[1], q, 1 - q)), "misses: net": show(out[0]), "makes: net": show(out[1])}


def by_size(d, q):
    C = controls(d); miss = (d.made == 0).to_numpy(); F = Fit(d, B=2000); N = np.column_stack([d.n_big, d.n - d.n_big]); Y = np.column_stack([d.net, d.oreb * 100., d.next]); a, b = F(miss, N, C, Y), F(~miss, N, C, Y); v = mix(a, b, q, 1 - q)
    return {s: {"V": show(v, i), "rebounds": show(a, i, 1, 2), "price after makes": show(b, i, 2)} for i, s in enumerate(("a center goes", "anyone else goes"))}


if __name__ == "__main__":
    power() if "--power" in sys.argv else locked()
