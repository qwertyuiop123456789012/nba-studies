"""Exploratory part A of paper version 2: what a missed shot and a rebound are worth. See exploration-v2.md, questions A1 to A4.

A1  the swing split into parts, and what second chances add to a possession
A2  shots by where they were taken, with the chance of a rebound counted
A3  points per possession by how the possession began
A4  the swing by quarter, score, clock and season

Same games, same live misses and same garbage-time rule as the main result. Seasons 2006-07 to 2025-26 only.
Every season is boiled down to sums by team (the shooting team, or the team with the ball), and every number is worked out
from those sums. 95% intervals redraw the 30 franchises and, separately, the seasons. The wider one is kept, as in v2_base.ci.

Run: python3 v2_price.py [draws, 2000 if left out]
Writes ~/nba-reruns/04-rebounding-value/out/v2/price.json. Every entry is [estimate, low, high].
"""
import json
import sys
from multiprocessing import Pool
import numpy as np
import pandas as pd
import build
import v2_base as v2

YEARS = v2.MAIN + v2.LATER
ZONES = ["0-4 ft", "5-9 ft", "10-14 ft", "15-19 ft", "20 ft to line", "corner three", "other three", "free throw"]
STARTS = ["after_live_ball_turnover", "after_def_rebound", "after_made_fg", "after_made_ft", "after_dead_ball_turnover", "after_other_dead_ball", "period_start", "after_jump_ball"]
MARGINS = ["down 10+", "down 4-9", "within 3", "up 4-9", "up 10+"]
build.COLS = build.COLS + ["coordinate_x", "coordinate_y", "is_blocked"]
# coordinates: feet, 0 at mid-court, basket at 41.75, sideline at 25. The three point line is straight up to 14 feet from the baseline.


def season(y):
    """One season's live misses, field goal attempts, last free throws and possessions, one row each, with what A1 to A4 need."""
    d = build.load(v2.DATA, y); n = len(d); T = lambda c: (d[c] == True).to_numpy()   # noqa: E712
    text = d.text.fillna(""); game, per = d.game_id.to_numpy(), d.period_number.to_numpy()
    secs = d.start_quarter_seconds_remaining.fillna(0).to_numpy(float)
    team, home, away = d.team_id.fillna(-1).to_numpy(int), d.home_team_id.to_numpy(int), d.away_team_id.to_numpy(int)
    # shots, points and possessions exactly as in build.py (checked against its tables below)
    made = text.str.contains(r"\bmakes\b", regex=True).to_numpy(); ft = T("is_free_throw") | (made & text.str.contains("makes .*free throw").to_numpy())
    fg = (T("is_field_goal") | made) & ~ft & ~T("is_rebound")
    val = d.score_value.fillna(0).to_numpy(float); val = np.where(val > 0, val, np.where(text.str.contains("makes .*three point", regex=True), 3, 2))
    pts = np.where(T("scoring_play") | made, np.where(ft, 1, val), 0.)
    ph, pa = np.cumsum(pts * (team == home)), np.cumsum(pts * (team == away))
    upto = lambda c, i: np.where(i > 0, c[np.maximum(i - 1, 0)], 0.)
    own = lambda i, j, t: np.where(t == home[i], ph[j] - upto(ph, i), pa[j] - upto(pa, i))
    num = pd.Series(d.possession_number.to_numpy(float)).groupby(game).ffill().fillna(-1).to_numpy()
    start = np.flatnonzero(np.r_[True, (game[1:] != game[:-1]) | (num[1:] != num[:-1])]); end = np.r_[start[1:], n] - 1
    pid = np.repeat(np.arange(len(start)), end - start + 1); off = d.offense_team_id.fillna(-1).to_numpy(int)[start]
    g0 = np.flatnonzero(np.r_[True, game[1:] != game[:-1]]); g0 = np.repeat(g0, np.diff(np.r_[g0, n])); at = np.arange(n)
    lead = np.where(at == g0, 0., own(g0, np.maximum(at - 1, 0), home) - own(g0, np.maximum(at - 1, 0), away))        # home lead before the row
    trash = build.garbage(per, secs, np.abs(lead))
    three = text.str.contains(r"three point|\b3-?pt|three-point", case=False, regex=True).to_numpy(); dist = d.shot_distance.to_numpy(float); three |= fg & (dist >= 24)
    ax, ay = np.abs(d.coordinate_x).to_numpy(), np.abs(d.coordinate_y).to_numpy()
    three |= fg & (y >= 2018) & (dist >= 20) & (ax >= 33) & (ay >= 22)       # corner threes the text doesn't call threes. build.py counts these few as other twos
    corner = three & (ax >= 33) & (ay >= 20)
    zone = np.where(ft, 7, np.where(corner, 5, np.where(three, 6, np.clip(np.nan_to_num(dist) // 5, 0, 4)))).astype(int)
    bad = set(pd.read_csv(v2.DATA / "built/dropped.csv").game_id); good = ~np.isin(game.astype(int), list(bad))

    # live misses
    m = pd.read_parquet(v2.DATA / f"built/miss_{y}.parquet"); assert (game[m.row] == m.game_id).all() and (team[m.row] == m.team).all()
    i, r, O = m.row.to_numpy(), m.reb_row.to_numpy(), m.oreb.to_numpy(); P = pid[r]; nx = np.minimum(P + 1, len(start) - 1); s2 = start[nx]
    same = (game[s2] == game[r]) & (per[end[nx]] == per[r]) & (P + 1 < len(start)); two = O & same & (off[nx] != off[P])
    j = np.where(two, end[nx], end[P]); chk = np.where(O, own(r, j, m.team.to_numpy()) - own(r, j, m.opp.to_numpy()), m.net)
    assert np.allclose(chk, m.net) and (trash[i] == m.garbage).all()
    m["zone"], m["blocked"], m["two"], m["same_side"] = zone[i], T("is_blocked")[i], two, O & same & ~two
    m["lead"] = np.where(m.team == home[i], lead[i], -lead[i])
    m["left"] = np.where(m.period == 4, m.secs, np.where(m.period > 4, m.secs, 9999))                    # clock left in the fourth quarter or overtime
    # the next shot after an offensive rebound: same possession, from 4 feet or less, within 3 seconds
    ns = build.next_true(fg); ns1 = np.minimum(ns[r], n - 1); q = O & (ns[r] < n) & (pid[ns1] == P) & (secs[r] - secs[ns1] <= 3) & (zone[ns1] == 0) & (team[ns1] == m.team)
    m["put"], m["put_made"] = q, q & made[ns1]

    # shots: every field goal attempt, and every last free throw of a trip that a miss of would be live
    live_ft = ft & (d.ft_kind == "regular").to_numpy() & (d.ft_number == d.ft_attempts).to_numpy() & (d.ft_trip_kind != "away_from_play").to_numpy()
    k = np.flatnonzero((fg | live_ft) & (team > 0)); Pk = pid[k]; nk = np.minimum(Pk + 1, len(start) - 1); t = team[k]
    s = pd.DataFrame(dict(season=y, game_id=game[k], team=t, zone=zone[k], garbage=trash[k], good=good[k], pts=np.where(made[k] | (pts[k] > 0), pts[k], 0.), blocked=T("is_blocked")[k]))
    s["made"] = s.pts > 0
    s["has_next"] = s.made & (game[start[nk]] == game[k]) & (per[end[nk]] == per[k]) & (off[nk] == np.where(t == home[k], away[k], home[k])) & (off[Pk] == t)
    s["next_pts"] = np.where(s.has_next, own(start[nk], end[nk], off[nk]), 0.)
    # every regular free throw, for points per attempt
    f = np.flatnonzero(ft & (team > 0) & good & ~trash); fta = pd.DataFrame(dict(season=y, team=team[f], pts=pts[f]))

    # possessions, cut into chances. A new chance starts at each offensive rebound of a live miss
    p = pd.DataFrame(dict(season=y, team=off, opp=np.where(off == home[start], away[start], home[start]), start_type=d.possession_start_type.fillna("none").to_numpy()[start], good=good[start], garbage=trash[start],
                          pts=own(start, end, off), clock=pd.Series(d.seconds_into_possession.to_numpy(float)).groupby(pid).max().to_numpy()))
    el = d.seconds_into_possession.to_numpy(float); mine = team == off[pid]; p["quick"] = np.bincount(pid, pts * mine * (el <= 7), len(start))
    ob = m[O & (pid[r] == pid[i]) & (off[pid[i]] == m.team)]; first = np.full(len(start), n); np.minimum.at(first, pid[ob.row], ob.reb_row.to_numpy())
    p["F1"] = np.where(first < n, own(start, np.maximum(np.minimum(first, end + 1) - 1, start), off) * (first > start), p.pts); p["F2"] = p.pts - p.F1
    b = m[off[pid[i]] == m.team]; c1 = b.row.to_numpy() < first[pid[b.row]]; bp = pid[b.row]; bo = b.index.isin(ob.index)
    for nm, w in (("L1", c1), ("O1", c1 & bo), ("L2", ~c1), ("O2", ~c1 & bo)):
        p[nm] = np.bincount(bp[w], minlength=len(start))
    p["N2"] = p.O1 + p.O2; assert (p.O1 <= 1).all()
    p["lost"] = np.bincount(pid[i], minlength=len(start)) - p.L1 - p.L2                       # misses the chance count can't place
    p = p[(p.team > 0) & (num[start] > 0)]
    built = pd.read_parquet(v2.DATA / f"built/poss_{y}.parquet"); assert len(p) == len(built) and np.allclose(p.pts, built.pts) and (p.garbage.to_numpy() == built.garbage).all()
    p["team_reb"] = built.from_team_reb.to_numpy()
    m = m[~m.game_id.astype(int).isin(bad) & ~m.garbage]; m["k"] = m.kind
    return m.drop(columns=["date"]), s[s.good & ~s.garbage], fta, p[p.good & ~p.garbage]


class Sums:
    """Sums by team and season, (30, seasons, columns). boot() works out any statistic of the totals with its interval."""
    def __init__(self, frame, cols, years, teams):
        a, b = np.searchsorted(teams, frame.team), np.searchsorted(years, frame.season); at = a * len(years) + b
        self.names = {c: i for i, c in enumerate(cols)}
        self.X = np.stack([np.bincount(at, np.asarray(x, float), len(teams) * len(years)) for x in cols.values()], -1).reshape(len(teams), len(years), -1)

    def boot(self, stat, B, seed=4, seasons=True):
        """stat takes a function g(name) giving a total (a number, or one per draw) and returns a number per draw."""
        X = self.X; rng = np.random.default_rng(seed); see = lambda Z: float(np.asarray(stat(lambda c: Z[:, self.names[c]]))[0])
        est = see(X.sum((0, 1))[None]); iv = []
        for axis in ((0, 1) if seasons and X.shape[1] > 1 else (0,)):
            G = X.sum(1 - axis); w = rng.multinomial(len(G), np.ones(len(G)) / len(G), size=B).astype(float)
            with np.errstate(all="ignore"):
                iv.append(np.nanpercentile(stat(lambda c, Z=w @ G: Z[:, self.names[c]]), [2.5, 97.5]))
        lo, hi = max(iv, key=lambda v: v[1] - v[0])
        return [est, float(lo), float(hi)]


def swing_cols(m, key="", w=True):
    """Columns for the split of the swing. a: ours after our rebound. u: theirs in the possession after that (net). b: theirs after their rebound (net)."""
    o, d = m.oreb & w, ~m.oreb & w
    return {key + "nO": o, key + "nD": d, key + "a": m.own_pts * o, key + "net_O": m.net * o, key + "b": -m.net * d, key + "two": m.two & o, key + "wrong_O": m.opp_pts * o, key + "wrong_D": m.own_pts * d}


def swing_stats(key=""):
    k = lambda g, c: g(key + c)
    a, S = (lambda g: k(g, "a") / k(g, "nO")), (lambda g: k(g, "net_O") / k(g, "nO") + k(g, "b") / k(g, "nD"))
    u, b = (lambda g: (k(g, "a") - k(g, "net_O")) / k(g, "nO")), (lambda g: k(g, "b") / k(g, "nD"))
    return dict(S=S, a=a, u=u, b=b, b_minus_u=lambda g: b(g) - u(g), oreb=lambda g: k(g, "nO") / (k(g, "nO") + k(g, "nD")))


def block(years, M, SH, FT, PO, B):
    """All of A1 to A4 for one group of seasons."""
    m, s, f, p = (t[t.season.isin(years)] for t in (M, SH, FT, PO)); teams = np.sort(M.team.unique()); yrs = np.array(years); out = {}
    S = lambda frame, cols: Sums(frame, cols, yrs, teams)
    allof = lambda q, stats: {k: q.boot(f, B) for k, f in stats.items()}
    out["n"] = dict(misses=len(m), shots=len(s), possessions=len(p), games=int(m.game_id.nunique()))
    # A1
    q = S(m, swing_cols(m)); g = lambda c: q.X[..., q.names[c]].sum(); one = allof(q, swing_stats())
    one["adds_up_error"] = one["a"][0] - one["u"][0] + one["b"][0] - one["S"][0]
    one["share_without_second_possession"] = 1 - g("two") / g("nO"); one["of_which_same_team_again"] = float(m.same_side.sum() / g("nO"))
    one["u_when_there_is_one"] = q.boot(lambda g: (g("a") - g("net_O")) / g("two"), B)
    one["other_teams_points_inside_our_second_chance"], one["our_points_inside_their_possession"] = g("wrong_O") / g("nO"), g("wrong_D") / g("nD")
    one["a_over_S"] = q.boot(lambda g: (g("a") / g("nO")) / (g("net_O") / g("nO") + g("b") / g("nD")), B)
    for nm, w in (("b_after_a_players_rebound", m.named), ("b_after_a_team_rebound", ~m.named)):
        one[nm] = S(m, swing_cols(m, w=w)).boot(swing_stats()["b"], B)
    one["share_of_def_rebounds_by_team"] = float((~m.named[~m.oreb]).mean())
    out["A1"] = one; out["A1_by_kind"] = {}
    for j, nm in enumerate(v2.KINDS):
        out["A1_by_kind"][nm] = allof(S(m, swing_cols(m, w=m.k == j)), swing_stats())
    # the recursion
    q = S(p, {c: p[c] for c in ("pts", "F1", "F2", "L1", "O1", "L2", "O2", "N2", "lost")} | {"n": np.ones(len(p))})
    F1, F2 = (lambda g: g("F1") / g("n")), (lambda g: g("F2") / g("N2")); m1, m2 = (lambda g: g("L1") / g("n")), (lambda g: g("L2") / g("N2")); p1, p2 = (lambda g: g("O1") / g("L1")), (lambda g: g("O2") / g("L2"))
    V = lambda g, P1, P2: F1(g) + m1(g) * P1 * F2(g) / (1 - m2(g) * P2)
    same = lambda g: (g("O1") + g("O2")) / (g("L1") + g("L2")); at = lambda x: lambda g: V(g, p1(g) * x / same(g), p2(g) * x / same(g))
    slope = lambda g: (at(same(g) + .005)(g) - at(same(g) - .005)(g))
    rec = dict(V=lambda g: V(g, p1(g), p2(g)), first_chance=F1, later_chance=F2, live_misses_first=m1, live_misses_later=m2, oreb_first=p1, oreb_later=p2, oreb_all=same,
               live_misses_per_possession=lambda g: (g("L1") + g("L2")) / g("n"), later_chances_per_possession=lambda g: g("N2") / g("n"),
               continuation=lambda g: F2(g) / (1 - m2(g) * p2(g)), from_second_chances=lambda g: g("F2") / g("n"), share_from_second_chances=lambda g: g("F2") / g("pts"), multiplier=lambda g: g("pts") / g("F1"),
               V_at_0=F1, V_at_20=at(.20), V_at_40=at(.40), V_at_100=at(1.), per_100_poss_for_1_point_of_oreb=lambda g: 100 * slope(g))
    out["recursion"] = allof(q, rec); t = q.X.sum((0, 1)); out["recursion"]["points_per_possession"] = t[0] / t[-1]; out["recursion"]["misses_not_placed"] = t[q.names["lost"]] / (t[q.names["L1"]] + t[q.names["L2"]])
    # A2
    mk = s.made & s.has_next; h = {}; full = {}; cols = {}
    for z in range(8):
        c = {"n": s.zone == z, "pts": s.pts * (s.zone == z), "made": s.made & (s.zone == z), "mk": mk & (s.zone == z), "nx": s.next_pts * (mk & (s.zone == z))}
        a1, b1 = S(s, c), S(m, swing_cols(m, w=m.zone == z)); cols[z] = (a1, b1)
    tot = Sums.__new__(Sums); tot.X = np.concatenate([x.X for z in range(8) for x in cols[z]], -1); tot.names = {}; i = 0
    for z in range(8):
        for x in cols[z]:
            tot.names.update({(z, c): i + j for c, j in x.names.items()}); i += len(x.names)
    def zone_stats(z):
        k = lambda g, c: g((z, c)); N = lambda g: k(g, "n"); sw = {c: (lambda g, f=f: f(lambda c: g((z, c)))) for c, f in swing_stats().items()}
        after_make = lambda g: sum(g((j, "nx")) for j in range(7)) / sum(g((j, "mk")) for j in range(7))
        live = lambda g: (k(g, "nO") + k(g, "nD")) / N(g); opt = lambda g: k(g, "nO") / N(g) * sw["S"](g); run = lambda g: live(g) * (sw["b"](g) - after_make(g))
        return dict(points=lambda g: k(g, "pts") / N(g), made=lambda g: k(g, "made") / N(g), live_miss=live, oreb=sw["oreb"], S=sw["S"], a=sw["a"], b=sw["b"], rebound_option=opt, full_value=lambda g: k(g, "pts") / N(g) + opt(g),
                    their_points_after_our_make=lambda g: k(g, "nx") / k(g, "mk"), live_ball_cost=run, net_value=lambda g: k(g, "pts") / N(g) + opt(g) - run(g))
    zs = {z: zone_stats(z) for z in range(8)}
    out["A2"] = {ZONES[z]: allof(tot, zs[z]) | dict(share_of_fga=float((s.zone == z).sum() / (s.zone < 7).sum()), misses=int((m.zone == z).sum())) for z in range(8)}
    out["A2"]["free throw"]["points_every_regular_ft"] = float(f.pts.mean()); out["A2"]["free throw"]["n_all_ft"] = len(f)
    gaps = {"rim minus long two": ((0,), (3, 4)), "rim minus three": ((0,), (5, 6)), "three minus long two": ((5, 6), (3, 4)), "three minus 5-14 ft": ((5, 6), (1, 2)), "corner minus other three": ((5,), (6,))}
    def mix(zz, what):                                             # several zones at once, each with its own swing, weighted by attempts
        return lambda g: sum(zs[z][what](g) * g((z, "n")) for z in zz) / sum(g((z, "n")) for z in zz)
    out["A2_gaps"] = {nm: {w: tot.boot(lambda g: mix(x, w)(g) - mix(y, w)(g), B) for w in ("points", "rebound_option", "full_value", "net_value")} for nm, (x, y) in gaps.items()}
    out["A2_groups"] = {nm: {w: tot.boot(mix(z, w), B) for w in ("points", "rebound_option", "full_value", "net_value")} for nm, z in {"long two (15 ft to line)": (3, 4), "three": (5, 6), "all field goals": tuple(range(7))}.items()}
    # by foot, blocked or not, and shots right after the rebound
    fgm = m[m.k != 3]; ft = np.minimum(fgm.dist, 31).to_numpy(int); w = {f"{k}{j}": (ft == j) & e for j in range(32) for k, e in (("n", True), ("o", fgm.oreb))}; q = S(fgm, w)
    out["A2_by_foot"] = {("31+" if j == 31 else str(j)): q.boot(lambda g: g(f"o{j}") / g(f"n{j}"), B) + [int((ft == j).sum())] for j in range(32)}
    late_yrs = fgm.season >= 2011                                  # before 2010-11 many blocked shots have no distance
    out["A2_blocked"] = {}
    for nm, w in {"rim, blocked": (m.zone == 0) & m.blocked, "rim, not blocked": (m.zone == 0) & ~m.blocked, "all, blocked": (m.k != 3) & m.blocked, "all, not blocked": (m.k != 3) & ~m.blocked,
                  "rim from 2010-11, blocked": (m.zone == 0) & m.blocked & (m.season >= 2011), "rim from 2010-11, not blocked": (m.zone == 0) & ~m.blocked & (m.season >= 2011)}.items():
        out["A2_blocked"][nm] = allof(S(m, swing_cols(m, w=w)), swing_stats()) | dict(n=int(w.sum()))
    out["A2_putback"] = {}
    for nm, w in {"all misses": m.oreb, "rim": m.oreb & (m.k == 0), "other two": m.oreb & (m.k == 1), "three": m.oreb & (m.k == 2), "free throw": m.oreb & (m.k == 3)}.items():
        q = S(m, {"n": w, "q": w & m.put, "qm": w & m.put_made, "aq": m.own_pts * (w & m.put), "a": m.own_pts * w})
        out["A2_putback"][nm] = allof(q, dict(share_with_quick_rim_shot=lambda g: g("q") / g("n"), fg=lambda g: g("qm") / g("q"), points_if_quick=lambda g: g("aq") / g("q"), points_if_not=lambda g: (g("a") - g("aq")) / (g("n") - g("q"))))
    # A3
    q = S(p, {f"{c}{j}": x * e for j, st in enumerate(STARTS) for e in [p.start_type == st] for c, x in (("n", 1), ("p", p.pts), ("q", p.quick), ("t", p.clock.fillna(0)), ("f", p.F1))}
          | {f"{c}{j}": x * e for j, e in ((8, ~p.team_reb & (p.start_type == STARTS[1])), (9, p.team_reb)) for c, x in (("n", 1), ("p", p.pts), ("q", p.quick), ("t", p.clock.fillna(0)), ("f", p.F1))})
    out["A3"] = {st: allof(q, {nm: (lambda g, c=c, j=j: g(f"{c}{j}") / g(f"n{j}")) for nm, c in (("points", "p"), ("points_first_7s", "q"), ("seconds", "t"), ("first_chance_points", "f"))}) | dict(n=int(q.X[..., q.names[f"n{j}"]].sum()))
                 for j, st in enumerate(STARTS + ["defensive rebound by a player", "defensive rebound by the team"])}
    df = lambda c, i, j: lambda g: g(f"{c}{i}") / g(f"n{i}") - g(f"{c}{j}") / g(f"n{j}")
    out["A3_premium"] = {"def rebound minus made FG": q.boot(df("p", 1, 2), B), "same, first 7 seconds": q.boot(df("q", 1, 2), B), "same, after 7 seconds": q.boot(lambda g: df("p", 1, 2)(g) - df("q", 1, 2)(g), B),
                         "player def rebound minus made FG": q.boot(df("p", 8, 2), B), "team def rebound minus made FG": q.boot(df("p", 9, 2), B), "steal minus def rebound": q.boot(df("p", 0, 1), B), "steal minus made FG": q.boot(df("p", 0, 2), B)}
    # A4
    mg = np.digitize(m.lead, [-9.5, -3.5, 3.5, 9.5]); close = (m.left <= 120) & (m.lead.abs() <= 5)
    cells = {"quarter 1": m.period == 1, "quarter 2": m.period == 2, "quarter 3": m.period == 3, "quarter 4": m.period == 4, "overtime": m.period > 4} | {nm: mg == j for j, nm in enumerate(MARGINS)}
    cells |= {"last 24 s of a period": m.secs <= 24, "rest of a period": m.secs > 24, "last 2 min, within 5": close, "last 2 min within 5, over 24 s left": close & (m.secs > 24), "last 2 min within 5, 24 s or less": close & (m.secs <= 24), "everything but last 2 min within 5": ~close, "quarter 4 and overtime, over 2 min left": (m.period >= 4) & (m.secs > 120)}
    out["A4"] = {nm: allof(S(m, swing_cols(m, w=w)), swing_stats()) | dict(n=int(w.sum()), no_second=float(1 - m.two[w & m.oreb].mean())) for nm, w in cells.items()}
    q = S(m, swing_cols(m, "x", (mg == 0)) | swing_cols(m, "y", (mg == 4)) | swing_cols(m, "l", m.secs <= 24) | swing_cols(m, "r", m.secs > 24) | swing_cols(m, "c", close) | swing_cols(m, "e", ~close) | swing_cols(m, "1", m.period == 1) | swing_cols(m, "4", m.period == 4))
    d2 = lambda x, y, w="S": q.boot(lambda g: swing_stats(x)[w](g) - swing_stats(y)[w](g), B)
    out["A4_gaps"] = {"last 24 s minus rest": d2("l", "r"), "close and late minus the rest": d2("c", "e"), "down 10+ minus up 10+": d2("x", "y"), "OREB%, down 10+ minus up 10+": d2("x", "y", "oreb"), "quarter 4 minus quarter 1": d2("4", "1")}
    return out


def by_season(M, SH, PO, B):
    """Each season on its own (franchises redrawn), and straight-line trends (franchises or seasons redrawn)."""
    teams = np.sort(M.team.unique()); out = {}
    for y in YEARS:
        m, s, p = M[M.season == y], SH[SH.season == y], PO[PO.season == y]; S = lambda f, c: Sums(f, c, np.array([y]), teams)
        r = {k: S(m, swing_cols(m)).boot(f, B) for k, f in swing_stats().items()}; r["no_second"] = float(1 - m.two[m.oreb].mean())
        r["oreb_by_zone"] = {ZONES[z]: S(m, swing_cols(m, w=m.zone == z)).boot(swing_stats()["oreb"], B) for z in range(8)}
        r["share_of_misses"] = {ZONES[z]: float((m.zone == z).mean()) for z in range(8)}; r["points_by_zone"] = {ZONES[z]: float(s.pts[s.zone == z].mean()) for z in range(8)}
        r["S_by_kind"] = {nm: S(m, swing_cols(m, w=m.k == j)).boot(swing_stats()["S"], B) for j, nm in enumerate(v2.KINDS)}
        q = p.sum(numeric_only=True); r["points_per_possession"], r["first_chance"] = q.pts / len(p), q.F1 / len(p); r["multiplier"] = q.pts / q.F1
        g = p.groupby("start_type").pts.mean(); r["live_ball_premium"] = float(g["after_def_rebound"] - g["after_made_fg"]); r["steal"] = float(g["after_live_ball_turnover"])
        out[str(y)] = r
    trend = {}
    for nm, yrs in (("main", v2.MAIN), ("all", YEARS)):
        X = Sums(M[M.season.isin(yrs)], swing_cols(M[M.season.isin(yrs)]), np.array(yrs), teams); rng = np.random.default_rng(4); g = X.names
        for k, f in swing_stats().items():
            val = lambda Z: f(lambda c: Z[..., g[c]]); t = np.array(yrs, float)
            fit = lambda v, t: ((v - v.mean(-1, keepdims=True)) * (t - t.mean(-1, keepdims=True))).sum(-1) / ((t - t.mean(-1, keepdims=True)) ** 2).sum(-1)
            v = val(X.X.sum(0)); i = rng.integers(0, len(t), (B, len(t))); w = rng.multinomial(30, np.ones(30) / 30, size=B).astype(float)
            iv = [np.percentile(z, [2.5, 97.5]) for z in (fit(v[i], t[i]), fit(val(np.einsum("bt,tyk->byk", w, X.X)), t[None]))]; lo, hi = max(iv, key=lambda q: q[1] - q[0])
            trend[f"{nm}, {k}, per 10 seasons"] = [10 * float(fit(v, t)), 10 * float(lo), 10 * float(hi)]
    return out, trend


def decompose(M, a, b, key, K, B, names, seed=4):
    """Change in OREB% from season a to b: shot mix (shares move, rates at their midpoint) plus rate (the reverse). Exact. Franchises redrawn."""
    teams = np.sort(M.team.unique()); m = M[M.season.isin([a, b])]; X = np.stack([np.bincount((np.searchsorted(teams, m.team) * 2 + (m.season == b)) * K + m[key], w, 60 * K) for w in (None, m.oreb.astype(float))], -1).reshape(30, 2, K, 2)
    w = np.vstack([np.ones(30), np.random.default_rng(seed).multinomial(30, np.ones(30) / 30, size=B)]); Z = np.einsum("bt,tykc->bykc", w, X)
    n, o = Z[..., 0], Z[..., 1]; sh, r = n / n.sum(-1, keepdims=True), o / n; mix = (sh[:, 1] - sh[:, 0]) * (r[:, 1] + r[:, 0]) / 2; rate = (r[:, 1] - r[:, 0]) * (sh[:, 1] + sh[:, 0]) / 2
    f = lambda v: [100 * float(v[0]), *(100 * np.percentile(v[1:], [2.5, 97.5])).tolist()]
    tot = (sh[:, 1] * r[:, 1] - sh[:, 0] * r[:, 0]).sum(-1)
    return dict(change=f(tot), mix=f(mix.sum(-1)), rate=f(rate.sum(-1)), error=float(abs(tot - mix.sum(-1) - rate.sum(-1)).max()), rate_by_zone={names[j]: f(rate[:, j]) for j in range(K)}, share_change={names[j]: 100 * float(sh[0, 1, j] - sh[0, 0, j]) for j in range(K)}, rate_change={names[j]: f(r[:, 1, j] - r[:, 0, j]) for j in range(K)})


if __name__ == "__main__":
    B = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    with Pool(5) as pool:
        parts = pool.map(season, YEARS, chunksize=1)
    M, SH, FT, PO = (pd.concat(t, ignore_index=True) for t in zip(*parts))
    chk, _ = v2.read(YEARS); assert len(chk) == len(M) and np.isclose(chk.net.sum(), M.net.sum())
    out = dict(main=block(v2.MAIN, M, SH, FT, PO, B), later=block(v2.LATER, M, SH, FT, PO, B)); out["seasons"], out["trends"] = by_season(M, SH, PO, B)
    out["decomposition"] = {f"{a} to {b}, {nm}": decompose(M, a, b, key, K, B, names) for a, b in ((2007, 2021), (2021, 2026), (2007, 2026)) for nm, key, K, names in (("8 zones", "zone", 8, ZONES), ("4 kinds", "k", 4, v2.KINDS))}
    f = v2.DATA.parent / "out/v2/price.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(out, indent=1, default=float))
    print("wrote", f)
