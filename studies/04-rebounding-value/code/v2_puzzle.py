"""Part C of exploration-v2.md: why teams with a high OREB% do not have better net ratings. EXPLORATORY, not planned.

Run: python3 v2_puzzle.py [draws, default 2000]      Writes ~/nba-reruns/04-rebounding-value/out/v2/puzzle.json
     The first run also saves one row per team and game to puzzle_rows.parquet there. Delete that file to rebuild it.

C1  net rating slope on OREB% and DREB%, cut into parts that add up exactly (see parts())
C2  the same within franchises, between adjacent seasons, and from game to game
C3  the league over time, and an exact Shapley split of the change in scoring (see ppp())
C4  who wins games: rebounding, shooting, turnovers, free throws

Net rating = 100 x (box score points per possession, own minus opponents'), whole games. The two percentages leave
garbage time out, as in the paper. Everything else in C1 to C3 uses whole games, so that points add up.
First chance = everything before the possession's first offensive rebound OF A LIVE MISS. build.py's first_pts stops at any
offensive rebound in the file, also the scorekeeper's "team rebound" after a missed free throw that was not the last of its
trip, so later free throws of the trip were called second chance points. That old version is kept only for comparison.
Turnovers: box() in v2_base.py uses total_turnovers, which is empty for all of 2017-18. Here the column `turnovers`
(charged to players, complete in every season, and what the published check used) stands in.
Intervals: 95%, franchises redrawn and seasons redrawn, wider one kept. Single games have two franchises, so in C4 a game's
weight is the product of its two franchises' weights, which errs on the wide side.
"""
import json
import os
import sys
from itertools import combinations
from math import factorial
from multiprocessing import Pool
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np
import pandas as pd
import v2_base as V
import common as C
import build as bld
from extra import slope_iv

OUT = V.DATA.parent / "out/v2"; ALL = V.MAIN + V.LATER
B = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
Z3 = ["rim", "two", "three"]
bld.COLS = bld.COLS + ["coordinate_x", "coordinate_y"]                # build.py's reader, with two more columns


# ---------- one row per team and game ----------
def first_chance(y):
    """Shots, turnovers and points before each possession's first offensive rebound of a live miss, and build.py's possessions with those points."""
    d = bld.load(V.DATA, y); n = len(d); T = lambda c: (d[c] == True).to_numpy()   # noqa: E712
    text = d.text.fillna(""); game = d.game_id.to_numpy(); team = d.team_id.fillna(-1).to_numpy(int); made = text.str.contains(r"\bmakes\b", regex=True).to_numpy()
    ft = T("is_free_throw") | (made & text.str.contains("makes .*free throw").to_numpy()); fg = (T("is_field_goal") | made) & ~ft & ~T("is_rebound")
    val = d.score_value.fillna(0).to_numpy(float); val = np.where(val > 0, val, np.where(text.str.contains("makes .*three point", regex=True).to_numpy(), 3, 2))
    pts = np.where(T("scoring_play") | made, np.where(ft, 1, val), 0.)
    num = pd.Series(d.possession_number.to_numpy(float)).groupby(game).ffill().fillna(-1).to_numpy()
    start = np.flatnonzero(np.r_[True, (game[1:] != game[:-1]) | (num[1:] != num[:-1])]); pid = np.repeat(np.arange(len(start)), np.diff(np.r_[start, n]))
    off = d.offense_team_id.fillna(-1).to_numpy(int)[start]
    m = pd.read_parquet(V.DATA / f"built/miss_{y}.parquet"); i, r = m.row.to_numpy(), m.reb_row.to_numpy(); assert (team[i] == m.team).all()
    ob = m.oreb.to_numpy() & (pid[i] == pid[r]) & (off[pid[i]] == m.team); first = np.full(len(start), n); np.minimum.at(first, pid[i[ob]], r[ob])
    use = (np.arange(n) < first[pid]) & (team == off[pid]) & (off[pid] > 0) & (num > 0)
    built = pd.read_parquet(V.DATA / f"built/poss_{y}.parquet"); keep = (off > 0) & (num[start] > 0); mine = pts * (team == off[pid])
    assert keep.sum() == len(built) and np.allclose(np.bincount(pid, mine, len(start))[keep], built.pts)
    built["first_new"] = np.bincount(pid, pts * use, len(start))[keep]; built["second_starts"] = (first < n)[keep]
    dist = d.shot_distance.to_numpy(float); ax, ay = np.abs(d.coordinate_x).to_numpy(), np.abs(d.coordinate_y).to_numpy()
    three = text.str.contains(r"three point|\b3-?pt|three-point", case=False, regex=True).to_numpy() | (dist >= 24) | ((y >= 2018) & (dist >= 20) & (ax >= 33) & (ay >= 22))   # last: corner threes, as in v2_price.py
    three = np.where(fg & (pts > 0), pts == 3, three); zone = np.where(three, 2, np.where(dist <= 4, 0, 1))
    t = pd.DataFrame(dict(game_id=game.astype(int), team=team, pid=pid)); cols = {}
    for j, z in enumerate(Z3):
        cols["a_" + z] = fg & (zone == j); cols["p_" + z] = pts * (fg & (zone == j))
    cols |= dict(ft1=pts * ft, oth1=pts * (~ft & ~fg))
    for k, v in cols.items():
        t[k] = v.astype(float)
    g = t[use].groupby(["game_id", "team"])[list(cols)].sum(); lost = t[use & T("is_turnover")].drop_duplicates("pid")
    return g.join(lost.groupby(["game_id", "team"]).size().rename("to1")).fillna(0).reset_index(), built


def year_rows(y):
    """Everything about one season, one row per team and game: first chance, misses, possessions, box score."""
    m, _ = V.read([y]); ma, _ = V.read([y], garbage=None); key = ["game_id", "team"]; first, pa = first_chance(y)
    pa["game_id"] = pa.game_id.astype(int); pa = pa[~pa.game_id.isin(set(pd.read_csv(V.DATA / "built/dropped.csv").game_id))].reset_index(drop=True); C.halves(ma, pa)
    rate = m.groupby("k").oreb.mean(); m["exp"] = m.k.map(rate)
    m["foot"] = np.where(m.k == 3, 99, m.dist.fillna(-1).clip(-1, 30).round()) + 100 * m.k; m["exp2"] = m.foot.map(m.groupby("foot").oreb.mean())   # by foot
    a = m.groupby(key).agg(n=("oreb", "size"), o=("oreb", "sum"), x=("exp", "sum"), x2=("exp2", "sum")).join(ma.groupby(key).agg(na=("oreb", "size"), oa=("oreb", "sum")), how="outer")
    q = pa.groupby(key).agg(poss=("pts", "size"), pp=("pts", "sum"), fp=("first_new", "sum"), fp_old=("first_pts", "sum"), starts=("second_starts", "sum"))
    q = q.join(pa[~pa.garbage].groupby(key).agg(live_poss=("pts", "size"), live_fp=("first_new", "sum"), live_fp_old=("first_pts", "sum")))
    r = first.merge(a.reset_index(), on=key).merge(q.reset_index(), on=key).merge(pa[key + ["opp", "h_team"]].drop_duplicates(key).rename(columns={"h_team": "h"}), on=key)
    b = pd.read_parquet(V.DATA / f"tb_{y}.parquet"); b = b[b.season_type == 2]
    names = dict(team_id="team", team_score="pts", field_goals_made="fgm", field_goals_attempted="fga", three_point_field_goals_made="tpm", three_point_field_goals_attempted="tpa", free_throws_made="ftm",
                 free_throws_attempted="fta", offensive_rebounds="orb", defensive_rebounds="drb", turnovers="tov")
    b = b.rename(columns=names)[["game_id", *names.values()]].apply(pd.to_numeric, errors="coerce").drop_duplicates(["game_id", "team"])
    return r.merge(b, on=key).assign(season=y)


def rows():
    f = OUT / "puzzle_rows.parquet"
    if not f.exists():
        with Pool(4) as pool:
            pd.concat(pool.map(year_rows, ALL, chunksize=1), ignore_index=True).to_parquet(f, index=False)
    t = pd.read_parquet(f); own = [c for c in t if c not in ("game_id", "team", "opp", "season", "h")]
    o = t[["game_id", "team", *own]].rename(columns={"team": "opp", **{c: c + "_o" for c in own}})
    return t.merge(o, on=["game_id", "opp"]).fillna({c: 0 for c in own}), own


# ---------- panels: arrays (half, team, season) ----------
def panel(t, own, years):
    """Sums as arrays. Index 0 is the whole season, 1 and 2 the odd and even games."""
    t = t[t.season.isin(years)]; teams = np.sort(t.team.unique()); cols = own + [c + "_o" for c in own]; ix = pd.MultiIndex.from_product([teams, years])
    get = lambda s: s.groupby(["team", "season"])[cols].sum().reindex(ix)
    a = np.stack([get(t), get(t[t.h == 0]), get(t[t.h == 1])]).reshape(3, len(teams), len(years), len(cols))
    assert not np.isnan(a).any()
    return {c: a[..., i] for i, c in enumerate(cols)}


def parts(p, s=""):
    """One side's points per 100 possessions as parts that add up to it, up to a constant for each season.

    First chance: points = shots x points per shot + free throws. A bar is the league mean, d a gap from it.
      accuracy   A_bar x sum(share_bar x d points per shot by zone)      shot mix  A_bar x sum(d share x points per shot_bar)
      turnovers  -(points per shot_bar) x d turnovers                    free throws  d free throw points, less the shots they replace
      leftover   products of two gaps, and points on odd rows of the file
    Second chance: points = misses x share rebounded x points per offensive rebound, cut the same way.
    """
    g = lambda c: p[c + s]; P = g("poss"); mean = lambda v: v.mean(1, keepdims=True)
    a = np.stack([g("a_" + z) for z in Z3], -1); A = a.sum(-1); q = np.stack([g("p_" + z) for z in Z3], -1) / a; sh = a / A[..., None]; A = A / P
    sb, qb, Ab = mean(sh), mean(q), mean(A); e, eb = (sh * q).sum(-1), (sb * qb).sum(-1); To = g("to1") / P; U = 1 - To - A; d = lambda v: v - mean(v)
    r = dict(accuracy=Ab * (sb * d(q)).sum(-1), shot_mix=Ab * (d(sh) * qb).sum(-1), turnovers=-eb * d(To), free_throws=d(g("ft1") / P) - eb * d(U))
    first = (g("fp") / P); r["first_leftover"] = d(first) - sum(r.values())
    m, o, v = g("na") / P, g("oa") / g("na"), (g("pp") - g("fp")) / g("oa"); mb, ob, vb = mean(m), mean(o), mean(v)
    s2 = dict(share=mb * vb * d(o), misses=ob * vb * d(m), value=mb * ob * d(v)); s2["second_leftover"] = d(m * o * v) - sum(s2.values())
    r |= s2; r["not_in_file"] = d((g("pts") - g("pp")) / P)                       # box score points outside the possessions
    return {k: 100 * x for k, x in r.items()}


FIRST = ["accuracy", "shot_mix", "turnovers", "free_throws", "first_leftover"]; SECOND = ["share", "misses", "value", "second_leftover"]


def outcomes(p):
    """All parts of net rating, then sums of them. Defense parts have their sign turned: plus is good for the team."""
    a, b = parts(p), parts(p, "_o"); r = {"own " + k: v for k, v in a.items()} | {"opp " + k: -v for k, v in b.items()}; atoms = list(r)
    r["own first chance, old definition"], r["opp first chance, old definition"] = 100 * p["fp_old"] / p["poss"], -100 * p["fp_old_o"] / p["poss_o"]
    r["own first chance"] = sum(a[k] for k in FIRST); r["own second chance"] = sum(a[k] for k in SECOND)
    r["opp first chance"] = -sum(b[k] for k in FIRST); r["opp second chance"] = -sum(b[k] for k in SECOND)
    r["offense"], r["defense"] = sum(a.values()), -sum(b.values()); r["net"] = 100 * (p["pts"] / p["poss"] - p["pts_o"] / p["poss_o"])
    r["own eFG% (raw)"] = 100 * (p["fgm"] + .5 * p["tpm"]) / p["fga"]; r["own TOV per 100 (raw)"] = 100 * p["tov"] / p["poss"]
    r["opp eFG% (raw)"] = 100 * (p["fgm_o"] + .5 * p["tpm_o"]) / p["fga_o"]; r["opp TOV per 100 (raw)"] = 100 * p["tov_o"] / p["poss_o"]
    return r, atoms


def percents(p, adjust=None):
    """OREB% and DREB%, garbage time out. adjust: take off what the kinds of miss (x) or their distance in feet (x2) predict."""
    e = (lambda s: 0.) if adjust is None else (lambda s: p[adjust + s] / p["n" + s])
    return 100 * np.stack([p["o"] / p["n"] - e(""), 1 - p["o_o"] / p["n_o"] + e("_o")], -1)


def fit(X, Zi, Y, w, v, team_fe):
    """Slopes of Y on X with Zi as instrument. w: team weights, v: season weights. Season effects always, team effects if asked."""
    w, v = w / w.sum(), v / v.sum(); Zd = Zi - np.einsum("t,tsk->sk", w, Zi)
    if team_fe:
        tm = np.einsum("s,tsk->tk", v, Zd); Zd = Zd - tm[:, None]
    ZW = Zd * w[:, None, None] * v[None, :, None]
    return np.linalg.solve(np.einsum("tsa,tsb->ab", ZW, X), np.einsum("tsa,tsb->ab", ZW, Y))


def wide(e, d1, d2):
    a, b = np.nanpercentile(d1, [2.5, 97.5], axis=0), np.nanpercentile(d2, [2.5, 97.5], axis=0); pick = (a[1] - a[0]) >= (b[1] - b[0])
    return np.stack([e, np.where(pick, a[0], b[0]), np.where(pick, a[1], b[1])], -1)


def slopes(X, r, iv=False, team_fe=False, diff=False, when=None, seed=4):
    """Slope of every outcome in r, with intervals. X (3, team, season, k). iv: percentage from the other half of the games."""
    names = list(r); Y = np.stack([r[k] for k in names], -1)
    if diff:
        X, Y = np.diff(X, axis=2), np.diff(Y, axis=2)
    if when is not None:
        X, Y = X[:, :, when], Y[:, :, when]
    T, S = X.shape[1:3]; rng = np.random.default_rng(seed); one, ones = np.ones(T), np.ones(S)
    f = (lambda w, v: (fit(X[1], X[2], Y[1], w, v, team_fe) + fit(X[2], X[1], Y[2], w, v, team_fe)) / 2) if iv else (lambda w, v: fit(X[0], X[0], Y[0], w, v, team_fe))
    e = f(one, ones); d1 = np.array([f(w, ones) for w in rng.multinomial(T, one / T, B).astype(float)])
    d2 = np.array([f(one, v) for v in rng.multinomial(S, ones / S, B).astype(float) if not (team_fe and (v > 0).sum() < 2)])
    z = wide(e, d1, d2)
    return [{n: z[k, j].tolist() for j, n in enumerate(names)} for k in range(X.shape[-1])]


def add_up(s, atoms):
    """Largest gap between the sum of the parts' slopes and the net rating slope."""
    return max(abs(sum(q[a][0] for a in atoms) - q["net"][0]) for q in s)


def c1_c2(t, own, years):
    p = panel(t, own, years); r, atoms = outcomes(p); X, A, A2 = percents(p), percents(p, "x"), percents(p, "x2"); out = {}
    gap = np.abs(sum(r[a] for a in atoms) - (r["net"] - r["net"].mean(1, keepdims=True))); out["largest gap, parts against net, any team"] = float(gap.max())
    long = len(years) > 5
    todo = {"both": (X, {}), "OREB% alone": (X[..., :1], {}), "DREB% alone": (X[..., 1:], {}), "both, other half": (X, dict(iv=True)),
            "OREB% alone, other half": (X[..., :1], dict(iv=True)), "DREB% alone, other half": (X[..., 1:], dict(iv=True)),
            "both, kind of miss adjusted": (A, {}), "both, kind of miss adjusted, other half": (A, dict(iv=True)), "both, distance adjusted, other half": (A2, dict(iv=True)),
            "franchise effects": (X, dict(team_fe=True)), "franchise effects, other half": (X, dict(iv=True, team_fe=True)),
            "franchise effects, kind adjusted, other half": (A, dict(iv=True, team_fe=True)),
            "adjacent seasons": (X, dict(diff=True)), "adjacent seasons, other half": (X, dict(diff=True, iv=True))}
    for k, (x, o) in todo.items():
        s = slopes(x, r, **o); out[k] = dict(zip(["DREB%"] if k.startswith("DREB") else ["OREB%", "DREB%"], s)); out[k]["adding-up error"] = add_up(s, atoms)
    out["means"] = {k: float(v) for k, v in dict(misses_per_100=100 * p["na"][0].sum() / p["poss"][0].sum(), points_per_oreb=(p["pp"] - p["fp"])[0].sum() / p["oa"][0].sum(),
                    first_chance_points=100 * p["fp"][0].sum() / p["poss"][0].sum(), first_turnovers=100 * p["to1"][0].sum() / p["poss"][0].sum()).items()}
    x = X[0] - X[0].mean(0); out["means"] |= dict(sd_oreb=float(x[..., 0].std()), sd_dreb=float(x[..., 1].std()), corr_oreb_dreb=float(np.corrcoef(x[..., 0].ravel(), x[..., 1].ravel())[0, 1]))
    return out


# ---------- C2, game to game ----------
def absorb(v, groups, w=None, rounds=60):
    v = v.astype(float).copy()
    for _ in range(rounds):
        for g in groups:
            n = np.bincount(g); v -= np.stack([np.bincount(g, v[:, j]) / n for j in range(v.shape[1])], -1)[g]
    return v


def cluster(X, Y, teams, seasons, seed=4):
    """Least squares with franchises redrawn and seasons redrawn. X and Y already have their effects taken out."""
    rng = np.random.default_rng(seed); est = np.linalg.solve(X.T @ X, X.T @ Y); d = []
    for g in (teams, seasons):
        f = pd.factorize(g)[0]; k = f.max() + 1; XX = np.stack([X[f == i].T @ X[f == i] for i in range(k)]); XY = np.stack([X[f == i].T @ Y[f == i] for i in range(k)])
        w = rng.multinomial(k, np.ones(k) / k, B).astype(float); d.append(np.linalg.solve(np.einsum("bk,kij->bij", w, XX), np.einsum("bk,kij->bij", w, XY)))
    return wide(est, *d)


def games_within(t, years):
    t = t[t.season.isin(years) & (t.na > 0) & (t.na_o > 0) & (t.n > 0) & (t.n_o > 0)]; f = lambda s: pd.factorize(t[s].astype(str) + "_" + t.season.astype(str))[0]
    fg1 = lambda s: t[[f"a_{z}{s}" for z in Z3]].sum(axis=1); pt1 = lambda s: t[[f"p_{z}{s}" for z in Z3]].sum(axis=1)
    y = {"own first chance": 100 * t.fp / t.poss, "own first chance, old definition": 100 * t.fp_old / t.poss, "own points per first shot x100": 100 * pt1("") / fg1(""), "own first turnovers per 100": 100 * t.to1 / t.poss,
         "own second chance": 100 * (t.pp - t.fp) / t.poss, "opp first chance (plus = they score less)": -100 * t.fp_o / t.poss_o,
         "opp second chance (plus = they score less)": -100 * (t.pp_o - t.fp_o) / t.poss_o, "net": 100 * (t.pts / t.poss - t.pts_o / t.poss_o)}
    Y = absorb(np.stack(list(y.values()), -1), [f("team"), f("opp")]); out = {}
    raw = np.stack([100 * t.oa / t.na, 100 - 100 * t.oa_o / t.na_o], -1); adj = np.stack([100 * (t.o - t.x) / t.n, -100 * (t.o_o - t.x_o) / t.n_o], -1)
    for nm, x in (("OREB% and DREB%", raw), ("kind of miss adjusted", adj)):
        z = cluster(absorb(x, [f("team"), f("opp")]), Y, t.team, t.season); out[nm] = {k: {n: z[i, j].tolist() for j, n in enumerate(y)} for i, k in enumerate(["OREB%", "DREB%"])}
    out["rows"] = len(t)
    return out


# ---------- the published roster price, both ways ----------
def roster_price(t, years):
    """The method of extra.py, item 3: garbage time out, percentage from the other half, OREB% alone. Old and new first chance."""
    m, p = V.read(years); C.halves(m, p); full = C.tables(m, p, years); g = t[t.season.isin(years)].assign(h_team=t.h); k = lambda c: C.cube(g, "team", c, full["teams"], full["years"]); out = {}
    for nm, c in (("old definition", "live_fp_old"), ("live misses only", "live_fp")):
        y = [100 * k(c) / k("live_poss")]; out[nm] = {a: [q[0][b] for b in ("est", "lo", "hi")] for a, q in (("nothing held", slope_iv(full, "off", y, w=[])), ("shot mix held", slope_iv(full, "off", y)))}
        out[nm]["first chance points per possession"] = float(k(c).sum() / k("live_poss").sum())
    return out


# ---------- C3 ----------
def ppp(e, mu, t, f, phi, k, o):
    """Points per possession, exact. Possessions = shots - offensive rebounds + turnovers + k x free throws tried.
    Per possession, shots a = (1 - t) / (1 - o x mu + k x phi) and points = a x (2 e + f), where
    e eFG, mu live misses per shot, t turnovers per possession, f free throws made per shot, phi tried per shot, o OREB%.
    k is solved from the counted possessions, so nothing is left over: whatever the formula misses sits in k."""
    return (1 - t) / (1 - o * mu + k * phi) * (2 * e + f)


FACTORS = {"eFG%": [0], "misses left per shot at that eFG%": [1], "turnovers": [2], "free throws": [3, 4], "possessions not explained (k)": [5], "OREB%": [6]}


def league(s):
    """The inputs of ppp() from season sums (dict of arrays)."""
    sh = s["fga"]; e = (s["fgm"] + .5 * s["tpm"]) / sh; k = (s["poss"] - sh + s["oa"] - s["tov"]) / s["fta"]
    return np.stack([e, s["na"] / sh, s["tov"] / s["poss"], s["ftm"] / sh, s["fta"] / sh, k, s["oa"] / s["na"]])


def shapley(names, worth):
    """Average added worth of each name over every order. worth(frozenset) may be an array."""
    n = len(names); c = {frozenset(q): worth(frozenset(q)) for k in range(n + 1) for q in combinations(names, k)}
    return {a: sum(factorial(len(q)) * factorial(n - len(q) - 1) / factorial(n) * (c[q | {a}] - c[q]) for q in c if a not in q) for a in names}


def change(a, b):
    """100 x points per possession from inputs a to inputs b, split over FACTORS."""
    def worth(on):
        x = a.copy()
        for f in on:
            x[FACTORS[f]] = b[FACTORS[f]]
        return 100 * ppp(*x)
    return shapley(list(FACTORS), worth)


def c3(t, own):
    p = panel(t, own, ALL); s0 = {k: v[0] for k, v in p.items()}; T, S = s0["poss"].shape; rng = np.random.default_rng(4); W = np.vstack([np.ones(T), rng.multinomial(T, np.ones(T) / T, B)])
    s = {k: W @ s0[k] for k in own}; x = league(s); out = {}                                      # (input, draw, season), draw 0 is the data
    band = lambda v: [float(v[0]), *map(float, np.nanpercentile(v[1:], [2.5, 97.5]))]
    lines = {"OREB%, garbage time out": 100 * s["o"] / s["n"], "OREB%": 100 * x[6], "eFG%": 100 * x[0], "TOV per 100": 100 * x[2], "FTM per 100 FGA": 100 * x[3], "three-point share": 100 * s["tpa"] / s["fga"],
             "points per 100": 100 * s["pts"] / s["poss"], "possessions per game": s["poss"] / (W @ (p["poss"][0] * 0 + t.groupby(["team", "season"]).size().unstack()[ALL].to_numpy())),
             "second chance points per 100": 100 * (s["pp"] - s["fp"]) / s["poss"], "points per offensive rebound": (s["pp"] - s["fp"]) / s["oa"], "k": x[5]}
    out["series"] = {k: {y: float(v[0, i]) for i, y in enumerate(ALL)} for k, v in lines.items()}
    out["formula against actual, largest gap"] = float(np.abs(100 * ppp(*x)[0] - 100 * s["pts"][0] / s["poss"][0]).max())
    for a, b in ((2007, 2021), (2021, 2026), (2007, 2026), (2021, 2023), (2023, 2026)):
        q = change(x[:, :, a - 2007], x[:, :, b - 2007]); tot = sum(q.values()); out[f"change {a} to {b}"] = {k: band(v) for k, v in q.items()} | {"total": band(tot), "OREB% share of the change": band(q["OREB%"] / tot)}
        out[f"change {a} to {b}"]["change in OREB%, points"] = band(100 * (x[6, :, b - 2007] - x[6, :, a - 2007]))
    # spread of teams with luck taken out: covariance of the two halves of the season
    o = percents(p)
    def spread(k, w):
        a, b = o[1, ..., k], o[2, ..., k]; w = w / w.sum(-1, keepdims=True)
        return w @ (a * b) - (w @ a) * (w @ b)
    for k, nm in enumerate(["OREB%", "DREB%"]):
        c = spread(k, W); out[f"true sd by season, {nm}"] = {y: band(np.sqrt(np.maximum(c[:, i], 0))) for i, y in enumerate(ALL)}
        sd = lambda ys: np.sqrt(np.maximum(c[:, [y - 2007 for y in ys]].mean(1), 0)); eras = {"2007-2013": range(2007, 2014), "2014-2021": range(2014, 2022), "2022-2026": range(2022, 2027), "2019-2021": range(2019, 2022), "2024-2026": range(2024, 2027)}
        out[f"true sd by era, {nm}"] = {e: band(sd(y)) for e, y in eras.items()} | {"2024-2026 minus 2019-2021": band(sd(range(2024, 2027)) - sd(range(2019, 2022))), "2022-2026 minus 2014-2021": band(sd(range(2022, 2027)) - sd(range(2014, 2022)))}
    sdy, lg = np.sqrt(np.maximum(spread(0, W), 0)), 100 * x[6]; dev = lambda v: v - v.mean(1, keepdims=True); tie = lambda u, v: (dev(u) * dev(v)).sum(1) / (dev(v) ** 2).sum(1)
    pick = rng.integers(0, S, (B, S)); out["true sd of OREB% per point of league OREB%, 20 seasons"] = wide(tie(sdy, lg)[:1], tie(sdy, lg)[1:, None], tie(sdy[0][pick], lg[0][pick])[:, None]).tolist()[0]
    rel = lambda ys: np.sqrt(np.maximum(spread(0, W)[:, [y - 2007 for y in ys]].mean(1), 0)) / (100 * x[6][:, [y - 2007 for y in ys]].mean(1)); out["true sd as a share of the league OREB%"] = {e: band(rel(y)) for e, y in eras.items()}
    r, _ = outcomes(p); X = o; keep = {k: r[k] for k in ("net", "offense", "defense", "own first chance", "own second chance", "own share", "opp first chance")}; yr = np.array(ALL[1:])
    for nm, w in (("changes ending 2008-2021", yr <= 2021), ("changes ending 2022-2026", yr >= 2022)):
        for iv in (False, True):
            out[nm + (", other half" if iv else "")] = dict(zip(["OREB%", "DREB%"], slopes(X, keep, diff=True, iv=iv, when=w)))
    dx, dn = np.diff(X[0, ..., 0], axis=1), np.diff(r["net"][0], axis=1); dx, dn = dx - dx.mean(0), dn - dn.mean(0); top = {}
    for nm, w in (("2008-2021", yr <= 2021), ("2022-2026", yr >= 2022)):                          # the five biggest risers each season
        pick = np.argsort(np.argsort(-dx, axis=0), axis=0) < 5; m = (pick * w); k = lambda v, W: (W @ (v * m).sum(1)) / (W @ m.sum(1)); top[nm] = dict(rise=band(k(dx, W)), net=band(k(dn, W)), better=band(k((dn > 0) * 1., W)))
    out["five biggest risers in OREB% each season"] = top
    return out


# ---------- C4 ----------
NAMES = ["eFG%", "TOV%", "OREB%", "FT rate"]


def lmg(S, y=4):
    """Shapley share of R2 from covariance matrices (draw, 5, 5), the outcome last."""
    def r2(on):
        if not on:
            return np.zeros(len(S))
        i = [NAMES.index(a) for a in sorted(on)]; b = np.linalg.solve(S[:, i][:, :, i], S[:, i, y][..., None])[..., 0]
        return (b * S[:, i, y]).sum(1) / S[:, y, y]
    q = shapley(NAMES, r2); tot = sum(q.values())
    return {k: v / tot for k, v in q.items()} | {"R2": tot}


def reg(S):
    b = np.linalg.solve(S[:, :4, :4], S[:, :4, 4:])[..., 0]; sd = np.sqrt(np.einsum("bii->bi", S))
    return {f"{n}: per point": b[:, i] for i, n in enumerate(NAMES)} | {f"{n}: per sd": b[:, i] * sd[:, i] for i, n in enumerate(NAMES)} | {f"{n}: sd": sd[:, i] for i, n in enumerate(NAMES)} | {f"{n}: share of R2": v for n, v in lmg(S).items()}


def c4(t, own, years):
    g = t[t.season.isin(years) & (t.team < t.opp)].reset_index(drop=True); rng = np.random.default_rng(4); out = {}
    margin = (g.pts - g.pts_o).to_numpy(float); e = lambda s: 100 * (g["fgm" + s] + .5 * g["tpm" + s]) / g["fga" + s]; q = lambda c, d: (100 * g[c] / g[d] - 100 * g[c + "_o"] / g[d + "_o"]).to_numpy(float)
    D = np.stack([(e("") - e("_o")).to_numpy(float), q("tov", "poss"), q("oa", "na"), q("ftm", "fga"), margin], -1)
    teams = np.sort(t.team.unique()); a, b, ys = np.searchsorted(teams, g.team), np.searchsorted(teams, g.opp), g.season.to_numpy() - years[0]; T, S = len(teams), len(years)
    w1 = rng.multinomial(T, np.ones(T) / T, B).astype(float); w2 = rng.multinomial(S, np.ones(S) / S, B).astype(float)
    def redraw(F):                                                                                # weighted means of the columns of F, three ways
        cell = np.zeros((T * T, F.shape[1])); np.add.at(cell, a * T + b, F); n = np.bincount(a * T + b, minlength=T * T).astype(float); W = np.einsum("bi,bj->bij", w1, w1).reshape(B, -1)
        by = np.zeros((S, F.shape[1])); np.add.at(by, ys, F); m = np.bincount(ys, minlength=S).astype(float)
        return F.mean(0)[None], (W @ cell) / (W @ n)[:, None], (w2 @ by) / (w2 @ m)[:, None]
    def show(fn, F):
        r = [fn(x) for x in redraw(F)]; return {k: wide(r[0][k][0], r[1][k], r[2][k]).tolist() for k in r[0]}
    diffs = {"eFG%": D[:, 0], "turnovers (fewer per 100)": -D[:, 1], "rebounding share (OREB% + DREB%)": D[:, 2], "FT rate": D[:, 3], "raw total rebounds": (g.orb + g.drb - g.orb_o - g.drb_o).to_numpy(float),
             "raw offensive rebounds": (g.orb - g.orb_o).to_numpy(float), "raw defensive rebounds": (g.drb - g.drb_o).to_numpy(float), "missed fewer live shots": (g.na_o - g.na).to_numpy(float)}
    win = (margin > 0).astype(float); names = list(diffs); F = np.concatenate([np.stack([(np.sign(v) == np.sign(margin)) * (v != 0), v != 0], -1) for v in diffs.values()], -1).astype(float)
    out["better side wins, share"] = show(lambda x: {n: x[:, 2 * i] / x[:, 2 * i + 1] for i, n in enumerate(names)} | {n + ": ties": 1 - x[:, 2 * i + 1] for i, n in enumerate(names)}, F)
    pr = (("eFG%", "rebounding share (OREB% + DREB%)"), ("raw total rebounds", "rebounding share (OREB% + DREB%)")); F = []
    ok = np.sign(diffs[names[0]]) * np.sign(D[:, 2]) < 0; F += [ok * (np.sign(D[:, 2]) == np.sign(margin)), ok]                      # better rebounding, worse shooting
    for lim in (2, 1):
        c = (np.abs(D[:, 0]) < lim) & (D[:, 2] != 0); F += [c * (np.sign(D[:, 2]) == np.sign(margin)), c]
    c = np.sign(diffs["raw total rebounds"]) * np.sign(D[:, 2]) < 0; F += [c * (np.sign(D[:, 2]) == np.sign(margin)), c]
    out["better rebounding share wins when"] = show(lambda x: {n: x[:, 2 * i] / x[:, 2 * i + 1] for i, n in enumerate(["it shot worse", "eFG% within 2 points", "eFG% within 1 point", "raw total rebounds point the other way"])} | {"share of games: it shot worse": x[:, 1], "share of games: within 2": x[:, 3], "share of games: raw points the other way": x[:, 7]}, np.stack(F, -1).astype(float))
    # Games are listed one way round, but which side comes first carries no meaning: no intercept, squares and products about zero
    M = lambda x: x.reshape(-1, 5, 5); out["margin on the four differences, games"] = show(lambda x: reg(M(x)), np.einsum("gi,gj->gij", D, D).reshape(len(D), -1))
    out["rebounding share alone, per point"] = show(lambda x: {"slope": x[:, 0] / x[:, 1], "correlation": x[:, 0] / np.sqrt(x[:, 1] * x[:, 2]), "correlation with eFG% gap": x[:, 3] / np.sqrt(x[:, 1] * x[:, 4])}, np.stack([D[:, 2] * margin, D[:, 2] ** 2, margin ** 2, D[:, 2] * D[:, 0], D[:, 0] ** 2], -1))
    # team-seasons: the same four gaps, net rating as the outcome
    p = {k: v[0] for k, v in panel(t, own, years).items()}; f = lambda c, d: 100 * p[c] / p[d] - 100 * p[c + "_o"] / p[d + "_o"]
    ef = lambda s: 100 * (p["fgm" + s] + .5 * p["tpm" + s]) / p["fga" + s]; Q = np.stack([ef("") - ef("_o"), f("tov", "poss"), f("oa", "na"), f("ftm", "fga"), 100 * (p["pts"] / p["poss"] - p["pts_o"] / p["poss_o"])], -1)
    def cov(w, v):
        w, v = w / w.sum(-1, keepdims=True), v / v.sum(-1, keepdims=True); m = np.einsum("bt,tsi->bsi", w, Q)
        return np.einsum("bs,bt,tsi,tsj->bij", v, w, Q, Q, optimize=True) - np.einsum("bs,bsi,bsj->bij", v, m, m)
    boot = lambda fn: (lambda r: {k: wide(r[0][k][0], r[1][k], r[2][k]).tolist() for k in r[0]})([fn(cov(np.ones((1, T)), np.ones((1, S)))), fn(cov(w1, np.ones((B, S)))), fn(cov(np.ones((B, T)), w2))])
    out["net rating on the four differences, team-seasons"] = boot(reg)
    # wins
    u = t[t.season.isin(years)]; z = u.assign(w=(u.pts > u.pts_o) * 1., m=u.pts - u.pts_o).groupby(["team", "season"])[["w", "m", "na"]].mean(); arr = lambda c: z[c].unstack().to_numpy()
    Q = np.stack([82 * arr("w"), arr("m")], -1); sl = boot(lambda c: {"wins per 82 for a point of margin": c[:, 0, 1] / c[:, 1, 1]}); out |= sl
    m, _ = V.read(years); swing = lambda f: f.net[f.oreb].mean() - f.net[~f.oreb].mean(); s = m.assign(one=1).groupby(["team", "season", "oreb"]).net.agg(["sum", "size"]).unstack(); k = lambda c, o: s[(c, o)].unstack().to_numpy()
    sw = lambda w, v: np.einsum("bt,ts,bs->b", w, k("sum", True), v) / np.einsum("bt,ts,bs->b", w, k("size", True), v) - np.einsum("bt,ts,bs->b", w, k("sum", False), v) / np.einsum("bt,ts,bs->b", w, k("size", False), v)
    ws = lambda c: c[:, 0, 1] / c[:, 1, 1]; O = lambda n, k_: np.ones((n, k_)); c0 = [(O(1, T), O(1, S)), (w1, O(B, S)), (O(B, T), w2)]; val = [(sw(*x), ws(cov(*x))) for x in c0]
    out["points for one rebound (S)"] = wide(val[0][0][0], val[1][0], val[2][0]).tolist(); out["wins per 82 for one more rebound a game"] = wide((val[0][0] * val[0][1])[0], val[1][0] * val[1][1], val[2][0] * val[2][1]).tolist()
    out["live misses per team per game"] = float(arr("na").mean()); out["sd of season margin"] = float((Q[..., 1] - Q[..., 1].mean(0)).std()); out["games"] = len(g); out["raw rebound gap, sd per game"] = float(np.sqrt((diffs["raw total rebounds"] ** 2).mean()))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); t, own = rows(); res = {}
    fc = sum(t["p_" + z] for z in Z3) + t.ft1 + t.oth1; res["checks"] = dict(rows=len(t), team_seasons=int(t.groupby(["team", "season"]).ngroups), first_chance_points_off=int((np.abs(fc - t.fp) > .01).sum()),
        live_offensive_rebounds=float(t.oa.sum()), possessions_with_a_second_chance=float(t.starts.sum()), three_tries_first_chance=float(t.a_three.sum()), three_tries_box=float(t.tpa.sum()), possession_points=float(t.pp.sum()), box_points=float(t.pts.sum()), box_formula_off=int((2 * t.fgm + t.tpm + t.ftm != t.pts).sum()), missing=int(t.isna().sum().sum()))
    print(res["checks"], flush=True)
    for nm, y in (("main", V.MAIN), ("later", V.LATER)):
        res[nm] = dict(C1_C2=c1_c2(t, own, y), C2_games=games_within(t, y), roster_price=roster_price(t, y), C4=c4(t, own, y)); print(nm, "done", flush=True)
    res["C3"] = c3(t, own); (OUT / "puzzle.json").write_text(json.dumps(res, indent=1)); print("wrote", OUT / "puzzle.json")
