"""The study's arithmetic, in one place: the team tables (steps 1 and 2), the slopes, V_O, V_D and R, and the intervals.

The made-up seasons (made_up.py) and the real result (result.py) both run on these same functions, so whatever the
made-up seasons prove about the code is true of the code that gives the real answer.

A table is a dict of arrays shaped (half, team, season):
  P    the percentage;  w  the two shot-mix controls;  Y  the outcomes, in the order of OUT below
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_v] = "1"                                       # one thread per worker
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

DEAD = ("after_dead_ball_turnover", "after_other_dead_ball", "after_made_ft")
OUT = ["y, makes", "z, makes", "y, dead", "z, dead", "rim", "other two", "three", "free throw"]
NK = 4


def read(data, years, garbage="garbage", kind="kind", extra=None):
    """Live misses and possessions of the kept games, garbage time out. garbage: garbage, garbage_file or None."""
    data = Path(data); bad = set(pd.read_csv(data / "built/dropped.csv").game_id)
    out = []
    for nm in ("miss", "poss"):
        t = pd.concat([pd.read_parquet(data / f"built/{nm}_{y}.parquet") for y in years], ignore_index=True)
        t["game_id"] = t.game_id.astype(int); t = t[~t.game_id.isin(bad)]
        if garbage:
            t = t[~t[garbage]]
        if extra:
            t = extra(t)
        out.append(t.reset_index(drop=True))
    out[0]["k"] = out[0][kind]
    return out


def halves(miss, poss):
    """Each team's games in date order: 0 for its 1st, 3rd, 5th..., 1 for its 2nd, 4th... Adds one column per side."""
    g = pd.concat([poss[["season", "game_id", "date", "team"]], poss[["season", "game_id", "date", "opp"]].rename(columns={"opp": "team"})]).drop_duplicates(["game_id", "team"])
    g = g.sort_values(["season", "team", "date", "game_id"]); g["h"] = g.groupby(["season", "team"]).cumcount() % 2
    key = g.set_index(["game_id", "team"]).h
    for t in (miss, poss):
        for side in ("team", "opp"):
            t["h_" + side] = key.reindex(pd.MultiIndex.from_arrays([t.game_id, t[side]])).to_numpy()
    return g


def cube(t, side, col, teams, years, mask=None):
    """Sum of a column (or a count) by half, team and season. side says whose team and whose half."""
    if mask is not None:
        t = t[mask]
    i = np.searchsorted(teams, t[side]); y = np.searchsorted(years, t.season); h = t["h_" + side].to_numpy(int)
    v = None if col is None else t[col].to_numpy(float)
    return np.bincount(h * len(teams) * len(years) + i * len(years) + y, v, 2 * len(teams) * len(years)).reshape(2, len(teams), len(years))


def tables(miss, poss, years, own="own_pts", opp="opp_pts", pts="pts", dead=DEAD):
    """The offense table (our misses) and the defense table (theirs), as in step 2, plus the sums needed for S and d."""
    teams = np.sort(miss.team.unique()); years = np.array(years); r = {}
    ob = miss.oreb.to_numpy(bool); k = miss.k.to_numpy()
    mk, dd = (poss.start_type == "after_made_fg").to_numpy(), poss.start_type.isin(dead).to_numpy()
    for nm, me, foe in (("off", "team", "opp"), ("dfn", "opp", "team")):       # dfn: the misses are the opponents'
        n = cube(miss, me, None, teams, years); no = cube(miss, me, None, teams, years, ob); nd = n - no
        after_loss = cube(miss, me, opp, teams, years, ~ob) / nd                # points of the team that rebounded on defense
        after_win = cube(miss, me, own, teams, years, ob) / no                  # points of the team that rebounded on offense
        # possessions of the team that did not shoot (after the shooters' makes), and of the shooters (after the others' makes)
        per = lambda who, m: cube(poss, who, pts, teams, years, m) / cube(poss, who, None, teams, years, m)
        # offense table: they have the ball when poss.opp is us. Defense table: they are the shooters
        them, us = (per("opp", mk), per("team", mk)), (per("opp", dd), per("team", dd))
        if nm == "off":
            Y = [after_loss - them[0], after_win - them[1], after_loss - us[0], after_win - us[1]]
        else:
            Y = [after_loss - them[1], after_win - them[0], after_loss - us[1], after_win - us[0]]
        won = ob if nm == "off" else ~ob
        Y += [100 * cube(miss, me, None, teams, years, won & (k == j)) / n for j in range(NK)]
        r[nm] = dict(P=100 * (no if nm == "off" else nd) / n, w=[cube(miss, me, None, teams, years, k == j) / n for j in (2, 0)], Y=Y, n=n)
    # sums for S: by shooting team and season, kind of miss, and who rebounded
    s = np.empty((2, len(teams), len(years), NK, 2))                             # [sum of net, count]
    for a, col in enumerate(("net", None)):
        for j in range(NK):
            for b, m in enumerate((ob, ~ob)):
                s[a, :, :, j, b] = cube(miss, "team", col, teams, years, m & (k == j)).sum(0)
    r["S"] = s; r["teams"], r["years"] = teams, years
    r["games"] = pd.concat([poss[["season", "game_id"]].assign(t=poss.team)]).drop_duplicates().groupby("season").size().to_numpy()
    return r


def slopes(me, other, weights, by, held=False):
    """Split-sample slopes of every outcome on the percentage. weights: draws x (teams or seasons)."""
    res = 0.
    for h in (0, 1):
        X = [me["P"][h]] + ([other["P"][h]] if held else []) + [w[h] for w in me["w"]]
        Z = [me["P"][1 - h]] + ([other["P"][1 - h]] if held else []) + [w[h] for w in me["w"]]
        X, Z, T = (np.stack(v, -1) for v in (X, Z, [y[h] for y in me["Y"]]))
        XT = np.concatenate([X, T], -1); XT = XT - XT.mean((0, 1)); Z = Z - Z.mean((0, 1))
        if by == "team":
            C = np.einsum("fya,fyb->fab", Z, XT)
            mz, mx = np.einsum("bf,fya->bya", weights, Z), np.einsum("bf,fya->bya", weights, XT)
            C = np.einsum("bf,fac->bac", weights, C) - np.einsum("bya,byc->bac", mz, mx) / weights.sum(1)[:, None, None]
        else:
            Zd, Xd = Z - Z.mean(0), XT - XT.mean(0)
            C = np.einsum("by,yac->bac", weights, np.einsum("fya,fyc->yac", Zd, Xd))
        k = X.shape[-1]
        res = res + np.linalg.solve(C[:, :, :k], C[:, :, k:])[:, 0] / 2
    return res                                                 # draws x outcomes


def gain(s, weights, by):
    """S, S_k and the league's DREB%, for each draw, from the sums in tables()['S']."""
    t = np.einsum("bf,afykr->bakr", weights, s) if by == "team" else np.einsum("by,afykr->bakr", weights, s)
    tot = t.sum(2)
    S = tot[:, 0, 0] / tot[:, 1, 0] - tot[:, 0, 1] / tot[:, 1, 1]
    Sk = t[:, 0, :, 0] / t[:, 1, :, 0] - t[:, 0, :, 1] / t[:, 1, :, 1]
    return S, Sk, 100 * tot[:, 1, 1] / tot[:, 1].sum(1)


def values(sO, sD, S, Sk, d):
    """Step 3 for makes and for dead balls, and step 4's split into bounces and trying."""
    r = dict(S=S, d=d)
    for nm, i in (("make", 0), ("dead", 2)):
        r["bO_" + nm], r["cO_" + nm], r["bD_" + nm], r["cD_" + nm] = sO[:, i], sO[:, i + 1], sD[:, i], sD[:, i + 1]
        r["VO_" + nm] = S - d * sO[:, i] + (100 - d) * sO[:, i + 1]
        r["VD_" + nm] = S + d * sD[:, i] - (100 - d) * sD[:, i + 1]
        r["R_" + nm] = r["VO_" + nm] / r["VD_" + nm]; r["gap_" + nm] = r["VO_" + nm] - r["VD_" + nm]
    r["bounceO"], r["bounceD"] = (sO[:, 4:8] * Sk).sum(1), (sD[:, 4:8] * Sk).sum(1)
    r["free"] = r["bounceO"] / r["bounceD"]
    r["tryO"], r["tryD"] = r["VO_make"] - r["bounceO"], r["VD_make"] - r["bounceD"]
    r["try_gap"], r["bounce_gap"] = r["tryO"] - r["tryD"], r["bounceO"] - r["bounceD"]
    r["dead_gap"] = r["R_dead"] - r["R_make"]; r["dead_gap_diff"] = r["gap_dead"] - r["gap_make"]
    for j in range(NK):
        r[f"a{j}"], r[f"g{j}"], r[f"S{j}"] = sO[:, 4 + j], sD[:, 4 + j], Sk[:, j]
    return r


def fieller(a, b, cov, t):
    """Fieller's interval for a / b. None if it isn't one finite stretch."""
    A = b * b - t * t * cov[1, 1]; H = a * b - t * t * cov[0, 1]; C = a * a - t * t * cov[0, 0]
    D = H * H - A * C
    return None if A <= 0 or D < 0 else ((H - np.sqrt(D)) / A, (H + np.sqrt(D)) / A)


T975 = {n: float(stats.t.ppf(.975, n - 1)) for n in range(2, 31)}      # for Fieller, by the number of groups redrawn


def estimate(tab, B=2000, seed=4, held=False, gainer=None):
    """Point estimates, and draws two ways: the franchises redrawn, and the seasons redrawn. Every step redone in each draw."""
    F, Y = tab["off"]["P"].shape[1:]; rng = np.random.default_rng(seed); gainer = gainer or (lambda w, by: gain(tab["S"], w, by))
    def run(w, by):
        S, Sk, d = gainer(w, by)
        return values(slopes(tab["off"], tab["dfn"], w, by, held), slopes(tab["dfn"], tab["off"], w, by, held), S, Sk, d)
    est = {k: float(v[0]) for k, v in run(np.ones((1, F)), "team").items()}
    draws = {by: run(rng.multinomial(n, np.ones(n) / n, size=B).astype(float), by) for by, n in (("team", F), ("season", Y))}
    return est, draws


def interval(draws, key):
    """The plan's rule: 95% interval each way of redrawing, and the wider one decides."""
    iv = {by: np.percentile(v[key], [2.5, 97.5]) for by, v in draws.items()}
    w = max(iv, key=lambda b: iv[b][1] - iv[b][0])
    return iv[w], w


def verdict(lo, hi, centre=1., low=.67, high=1.5):
    if hi < centre:
        return "less"
    if lo > centre:
        return "more"
    return "same" if centre == 1. and lo > low and hi < high else "can't tell"


def decide(est, draws):
    """Every decision rule for RV1, in the plan's order. Returns the final answer and what it rests on."""
    neg = max(float((v["VD_make"] <= 0).mean()) for v in draws.values())
    key, dkey, gkey, c = ("gap_make", "gap_dead", "dead_gap_diff", 0.) if neg > .025 else ("R_make", "R_dead", "dead_gap", 1.)
    iv, which = interval(draws, key); dv, _ = interval(draws, dkey); gv, _ = interval(draws, gkey)
    v, vd = verdict(*iv, centre=c), verdict(*dv, centre=c); beyond = gv[0] > 0 or gv[1] < 0
    return dict(answer="depends" if beyond and v != vd else v, main=v, dead=vd, beyond_luck=beyond, interval=iv, decided_by=which, dead_interval=dv, dead_gap=gv, negative_VD=neg, uses="difference" if neg > .025 else "ratio")


def adjust(X, n):
    """Step 5: offense and defense of all teams at once. rate of i against j = league + offense of i - defense of j."""
    T = len(X); league = X.sum() / n.sum(); E = X - n * league
    A = np.block([[np.diag(n.sum(1)), -n], [-n.T, np.diag(n.sum(0))]]).astype(float)
    s = np.linalg.lstsq(A, np.r_[E.sum(1), -E.sum(0)], rcond=None)[0] * 100
    return s[:T], s[T:]


def link(o, d, z, B=2000, seed=5):
    """RV2: slope of d on o, with z standing in for o. Shapes (way round, team, season). Slope, draws both ways."""
    T, Y = o.shape[1:]; rng = np.random.default_rng(seed)
    def cov(w, a, b):
        w = w[:, None, :, None]
        return (w * a * b).sum(2) / T - (w * a).sum(2) / T * (w * b).sum(2) / T
    f = lambda w: cov(w, z, d).mean((1, 2)) / cov(w, z, o).mean((1, 2))
    one = np.ones((1, T)); cd, co = cov(one, z, d)[0].mean(0), cov(one, z, o)[0].mean(0)
    w = rng.multinomial(Y, np.ones(Y) / Y, size=B)
    return cd.sum() / co.sum(), dict(team=f(rng.multinomial(T, np.ones(T) / T, size=B).astype(float)), season=(w @ cd) / (w @ co))
