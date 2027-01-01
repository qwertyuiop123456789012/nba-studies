"""Study 03: does analyse.py find nothing when there is nothing, and find what is planted? MADE-UP OUTCOMES ONLY.
Real schedules, spreads and absences are used, but every margin here is made up. Run: python test_analyse.py <data> <out> sums | q1 | q2 | rout"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import norm
import analyse as a, count as c

folder, out = (Path(x).expanduser() for x in sys.argv[1:3]); H, L, NOISE = 2.5, 18., 12.7
KEEP = ['game_id', 'season', 'when', 'home_id', 'away_id', 'neutral', 'spread', 'why', 'home_before', 'away_before', 'home_share', 'away_share', 'home_has_box', 'away_has_box', 'home_left', 'away_left']
def table(): return pd.read_parquet(out / 'games.parquet', columns=KEEP)          # the real margins are not even loaded

def sums():
    """The arithmetic, against separate slow versions."""
    g = np.random.default_rng(1); A = table(); G = A[A.why == 'used'].reset_index(drop=True); s = G.spread.abs().to_numpy(); fav = g.random(len(G)) < norm.cdf(s / 12.4); G['margin'] = np.where(fav == (G.spread > 0), 5, -5); G['q3'] = 0; ok = {}
    W = np.ones((3, len(G)), np.float32); r = a.q1(G, W, g, G.spread.abs() >= 12)
    for kind in ('logistic', 'bell'):
        tot = exp = n = 0
        for y in range(2016, 2027):
            f = (G.season < y) & (G.season >= y - 5) & (s < 12) & (s > 0); x, w = s[f], fav[f]; q = lambda b: np.clip(a.chance(b, x, kind), 1e-12, 1 - 1e-12); b = minimize_scalar(lambda b: -(np.log(q(b)) * w + np.log(1 - q(b)) * ~w).sum(), bounds=(.01, .5), method='bounded', options={'xatol': 1e-9}).x
            t = (G.season == y) & (s >= 12); tot += (~fav[t]).sum(); exp += (1 - a.chance(b, s[t], kind)).sum(); n += t.sum()
        ok[f'question 1 matches a slow version, {kind}'] = abs(r[kind]['gap'] - 100 * (tot - exp) / n) < 1e-3 and r['games'] == n and r['upsets'] == tot
    ok['favourites win more than half'] = ((G.margin > 0) == (G.spread > 0))[s > 0].mean() > .5
    G['margin'] = np.round(g.normal(0, 13, len(G))) + .25; U = a.results(c.underdogs(G.assign(home_rating=g.normal(0, 4, len(G)), away_rating=g.normal(0, 4, len(G)))), G); Q, *_ = c.groups(U); k = Q[Q.group.isin(['better and short-handed', 'worse and whole'])]
    X = np.column_stack([(k.group == 'better and short-handed'), k['size'], k.home, k.fav_missing] + [k.season == y for y in sorted(k.season.unique())]).astype(float); ok['question 2 matches ordinary least squares'] = abs(np.linalg.lstsq(X, k.surprise, rcond=None)[0][0] - a.headline(Q, g, B=50)['effect']) < 1e-8
    e = G[G.spread == -14].iloc[0]; f = G[G.spread == 14].iloc[0]; z = U.set_index('game_id'); ok['home underdog of 14: surprise is home margin + 14'] = z.surprise[e.game_id] == e.margin + 14 and z.home[e.game_id] == 1; ok['away underdog of 14: surprise is 14 - home margin'] = z.surprise[f.game_id] == 14 - f.margin and z.home[f.game_id] == 0
    W = a.draws(G, g, 400); ok['each redraw keeps the number of games per season'] = all((W[:, (G.season == y).to_numpy()].sum(1) == (G.season == y).sum()).all() for y in c.SEASONS)
    for k, v in ok.items(): print('pass' if v else 'FAIL', '|', k)
    return all(ok.values())

def q1_study(job):
    seed, kind, gap = job; g = np.random.default_rng(seed); A = table(); G = A[A.why == 'used'].reset_index(drop=True); s = G.spread.abs().to_numpy(); p = norm.cdf(s / 12.4) if kind == 'bell' else 1 / (1 + np.exp(-1.72 * s / 12.4)); fav = g.random(len(G)) < np.where(s >= 12, p - gap, p)
    G['margin'] = np.where(fav == (G.spread > 0), 1, -1); r = a.q1(G, a.draws(G, g, 200), g, s >= 12); return r['logistic']['gap'], r['bell']['gap'], r['verdict'] == 'more upsets', r['verdict'] == 'fewer upsets', r['verdict'] == 'depends on the curve'

def world(S, g):
    """Made-up team strengths. As in the trap, weaker teams also miss more players late in the season."""
    A = table(); N = [A[A.season == y].reset_index(drop=True) for y in c.SEASONS]; W = []
    for G in N:
        G['margin'] = 0.; late = G.iloc[len(G) // 2:]; m = pd.concat([late.groupby('home_id').home_share.mean(), late.groupby('away_id').away_share.mean()], axis=1).mean(axis=1).reindex(range(31)).fillna(0).to_numpy(); z = (m - m[1:].mean()) / m[1:].std()
        r = np.clip(3.85 * (-.4 * z[:, None] + .92 * g.normal(size=(31, S))), -11, 11); T, X = c.design(G); fair = T @ r + (X @ np.array([H, L]))[:, None]; W.append((G, r, np.round((fair + g.normal(0, 1.2, fair.shape)) * 2) / 2))
    return W

def planted(W, plant, size, g):
    """Margins, with an edge for some underdogs on top of the line."""
    out = []; mid = np.median(np.concatenate([np.where(line < 0, r[G.home_id], r[G.away_id])[np.abs(line) >= 12] for G, r, line in W]))   # the usual massive underdog's true strength
    for G, r, line in W:
        dog_home = line < 0; me = np.where(dog_home, r[G.home_id], r[G.away_id]); m = np.where(dog_home, np.nan_to_num(G.home_share.to_numpy())[:, None], np.nan_to_num(G.away_share.to_numpy())[:, None])
        e = size * {'nothing': 0 * m, 'every short-handed team': 10 * m, 'only the better ones': 10 * m * (me > mid), 'only the worse ones': 10 * m * (me <= mid)}[plant] * (np.abs(line) >= 12); y = line + np.where(dog_home, 1, -1) * e + g.normal(0, NOISE, line.shape); out.append(np.where(y == 0, .5, y))
    return out

def q2_batch(job):
    seed, plant, size, S = job; g = np.random.default_rng(seed); W = world(S, g); Y = planted(W, plant, size, g); A, b, seasons, err = 0, 0, [], []
    for (G, r, line), y in zip(W, Y):                               # the real code for home court, L and the ratings, many studies at once
        if G.season[0] > 2013:
            cost = np.linalg.solve(A, b); home, away = c.rate(G, y - c.design(G)[1] @ cost); seasons.append((G, line, y, home, away)); k = (G.home_before >= 10).to_numpy(); err.append((home[k] - r[G.home_id[k]]).ravel())
        P = c.cost_parts(G, y); A, b = A + P[0], b + P[1]
    rows = []
    for j in range(S):
        G = pd.concat([G.assign(spread=line[:, j], margin=y[:, j], home_rating=h[:, j], away_rating=v[:, j], why='used', q3=0) for G, line, y, h, v in seasons], ignore_index=True); G = G[(G.spread.abs() >= 12)]; Q, mm, mr = c.groups(a.results(c.underdogs(G), G)); r = a.headline(Q, g, B=200)
        k = Q.group.value_counts(); rows.append((r['effect'], r['verdict'] == 'better', r['verdict'] == 'worse', len(Q), k['better and short-handed'], k['worse and whole'], mr, mm))
    e = np.concatenate(err); return np.array(rows, float), float((e ** 2).sum()), len(e), cost.mean(1)

def rout_study(job):
    """Three healthy bench players a team who get in only when the game is a rout. Nothing is planted. Counted as the plan says, and the wrong way, against the same games without those three."""
    seed = job; g = np.random.default_rng(seed); W = world(1, g); Y = planted(W, 'nothing', 0, g); none, right, wrong = [], [], []
    for (G, r, line), y in zip(W, Y):
        G = G.assign(margin=y[:, 0], spread=line[:, 0], why='used', q3=0); box = c.boxes(folder, int(G.season[0])); rout = dict(zip(G.game_id, np.abs(y[:, 0]) >= 18))
        for (game, team), v in box.items():
            if game in rout: v.update({9_000_000 + 10 * team + i: 14. if rout[game] else 'coach' for i in range(3)})
        base = G.drop(columns=[k for k in G if k.split('_')[0] in ('home', 'away') and k[5:] in ('before', 'share', 'has_box', 'left')])
        none.append(G.drop(columns=['home_rating', 'away_rating'], errors='ignore')); right.append(c.missing(base, box)[0]); wrong.append(c.missing(base, box, absent=('out', 'not listed', 'coach'))[0])
    ans = []
    for X in (none, right, wrong): G = a.with_ratings(X); ans.append(a.headline(c.groups(a.results(c.underdogs(G), G))[0], g, B=200)['effect'])
    return ans

if __name__ == '__main__':
    what = sys.argv[3]
    if what == 'sums': sys.exit(not sums())
    if what == 'q1':
        N = 150; J = [('bell', 0), ('logistic', 0), ('bell', .05), ('logistic', .05), ('bell', -.05), ('logistic', -.05)]
        with ProcessPoolExecutor(3) as ex: R = np.array(list(ex.map(q1_study, [(7000 + 1000 * i + n, *j) for i, j in enumerate(J) for n in range(N)], chunksize=10)), float).reshape(len(J), N, 5)
        for (k, gap), r in zip(J, R): m = r.mean(0); print(f'Q1 | {k} curve true, planted {100*gap:+.0f} | measured {m[0]:+.1f} (logistic) and {m[1]:+.1f} (bell) | more upsets {100*m[2]:.0f}%, fewer {100*m[3]:.0f}%, depends on the curve {100*m[4]:.0f}%')
    if what == 'q2':
        J = [('nothing', 0), ('every short-handed team', 1.1), ('only the better ones', 1.1), ('only the worse ones', 1.1)]
        with ProcessPoolExecutor(3) as ex: R = list(ex.map(q2_batch, [(50 + 10 * i + b, *j, 60) for i, j in enumerate(J) for b in range(5)]))
        for i, (p, s) in enumerate(J):
            r = np.vstack([x[0] for x in R[5*i:5*i+5]]); m = r.mean(0); print(f'Q2 | planted: {p}, {s} points per 10% missing | measured {m[0]:+.2f}, standard error {r[:, 0].std():.2f} | U2 holds {100*m[1]:.0f}%, opposite {100*m[2]:.0f}% | {m[3]:.0f} games, groups {m[4]:.0f} and {m[5]:.0f}, middles {m[6]:.1f} and {100*m[7]:.0f}%')
        print('usual rating error: %.2f points' % np.sqrt(sum(x[1] for x in R) / sum(x[2] for x in R)), '| home court and L found: %.2f and %.1f (planted %.1f and %.0f)' % (*np.mean([x[3] for x in R], 0), H, L))
    if what == 'rout':
        with ProcessPoolExecutor(3) as ex: R = np.array(list(ex.map(rout_study, range(300, 318))))
        for n, v in zip(('as the plan says, benched is not missing', 'the wrong way, benched is missing'), (R[:, 1:] - R[:, :1]).T): print(f'rout trap, nothing planted | {n}: moves the answer by {v.mean():+.2f}, give or take {1.96*v.std(ddof=1)/np.sqrt(len(v)):.2f}')
