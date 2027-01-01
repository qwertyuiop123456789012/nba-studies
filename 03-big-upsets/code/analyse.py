"""Study 03: the two planned tests and every planned secondary check.
python analyse.py <data> <out> build     one table of games, kept outside the repo
python analyse.py <data> <out> run       the results
test_analyse.py puts made-up games through the same functions. Run it first."""
import json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import norm
import count as c

B, SEED = 2000, 20261228
CONTROLS = ['size', 'home', 'fav_missing']

# ---------- the table ----------
def game_scores(folder, y):
    n = ['points', 'field_goals_made', 'field_goals_attempted', 'free_throws_attempted', 'free_throws_made', 'offensive_rebounds', 'defensive_rebounds', 'steals', 'assists', 'blocks', 'fouls', 'turnovers']
    d = pd.read_parquet(folder / f'player_{y}.parquet', columns=['game_id', 'season_type', 'team_id', 'athlete_id'] + n); d = d[(d.season_type == 2) & d.athlete_id.notna()]
    v = d[n].astype(float).fillna(0).to_numpy() @ np.array([1, .4, -.7, -.4, .4, .7, .3, 1, .7, .7, -.4, -1]); out = defaultdict(dict)
    for g, t, p, x in zip(d.game_id.astype('int64'), d.team_id.astype(int), d.athlete_id.astype('int64'), v): out[g, t][p] = x
    return out

def one(job):
    folder, y = job; G, box = c.games(folder, y), c.boxes(folder, y); a = c.missing(G, box, score=game_scores(folder, y))[0]; b = c.missing(G, box, window=5)[0]; P = c.games(folder, y, 3); return a, b, P

def with_ratings(L): return pd.concat([L[0].assign(home_rating=np.nan, away_rating=np.nan)] + [c.ratings(L[i], c.costs(L[:i])) for i in range(1, len(L))], ignore_index=True)

def stamped(folder):
    """Closing lines with a time on them, from 2020 on. Lines stamped after tip-off are dropped."""
    s = pd.read_parquet(folder / 'lines.parquet', columns=['game_id', 'home_team_spread', 'commence_time', 'snapshot']); s = s[pd.to_datetime(s.snapshot, utc=True) <= pd.to_datetime(s.commence_time, utc=True)]
    return s.assign(game_id=s.game_id.astype('int64')).drop_duplicates('game_id').set_index('game_id').home_team_spread

def build(folder, out):
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, [(folder, y) for y in c.SEASONS]))
    line = stamped(folder)
    for i, name in ((0, 'games'), (1, 'games_5')): G = with_ratings([r[i] for r in R]); G.assign(stamped=G.game_id.map(line)).to_parquet(out / f'{name}.parquet')
    pd.concat([r[2] for r in R], ignore_index=True).to_parquet(out / 'playoffs.parquet')

# ---------- question 1 ----------
def chance(b, s, kind): return norm.cdf(b * s) if kind == 'bell' else 1 / (1 + np.exp(-b * s))

def fit(s, n, w, kind):
    """One number per row, fitted to wins: n games and w wins by the favourite at each spread s."""
    b = np.full(n.shape[:-1] + (1,), .08 if kind == 'bell' else .14)
    for _ in range(8):
        e = b * s; p = np.clip(chance(b, s, kind), 1e-9, 1 - 1e-9); f = norm.pdf(e) if kind == 'bell' else p * (1 - p); v = p * (1 - p)
        b = b + (s * f * (w - n * p) / v).sum(-1, keepdims=True) / (n * (s * f) ** 2 / v).sum(-1, keepdims=True)
    return b

def draws(G, rng, B=B):
    """How many times each game appears in each redraw. Games are redrawn within every season, fitting seasons included."""
    W = np.zeros((B, len(G)), np.float32)
    for y in G.season.unique(): i = np.flatnonzero(G.season == y); n = len(i); W[:, i] = np.bincount((rng.integers(0, n, (B, n)) + n * np.arange(B)[:, None]).ravel(), minlength=B * n).reshape(B, n)
    return W

def wider(*runs):
    v = [np.percentile(x, (2.5, 97.5)) for x in runs]; k = int(np.argmax([b - a for a, b in v])); return {'low': float(v[k][0]), 'high': float(v[k][1]), 'by': ('games', 'seasons')[k], 'games': [float(z) for z in v[0]], 'seasons': [float(z) for z in v[1]]}

def q1(G, W, rng, test, line=None, window=5, P=None):
    """Upsets minus expected, in points per 100 games. G: used games. test: which of them are tested. line: the spread to test with, if not the main one. P: playoff games to test in place of G's."""
    season, s, won = G.season.to_numpy(), G.spread.to_numpy(float), G.margin.to_numpy() > 0; small = (np.abs(s) < c.BIG) & (s != 0); cells, k = np.unique(np.abs(s[small]), return_inverse=True)
    hot = np.zeros((len(G), len(cells)), np.float32); hot[np.flatnonzero(small), k] = 1; fav = hot * (won == (s > 0))[:, None]; one = np.ones((1, len(G)), np.float32); years = sorted(set(season)); F = {}
    for y in years: i = np.flatnonzero(season == y); F[y] = [(w[:, i] @ hot[i], w[:, i] @ fav[i]) for w in (one, W)]
    X = G if P is None else P; line = X.spread.to_numpy(float) if line is None else np.asarray(line, float); xs, upset = X.season.to_numpy(), (X.margin.to_numpy() > 0) != (line > 0); test = np.asarray(test) & (line != 0); T = [y for y in years if y >= 2016 and (test & (xs == y)).any()]
    n = np.array([(test & (xs == y)).sum() for y in T]); up = np.array([upset[test & (xs == y)].sum() for y in T]); pick = rng.integers(0, len(T), (len(W), len(T))); out = {'games': int(n.sum()), 'upsets': int(up.sum())}; expected = {}
    if P is None: Wn = np.stack([W[:, test & (xs == y)].sum(1) for y in T], 1); Wu = np.stack([W[:, test & (xs == y)] @ upset[test & (xs == y)].astype(np.float32) for y in T], 1)
    for kind in ('logistic', 'bell'):
        base, kept, redrawn = [], [], []
        for y in T:
            back = [z for z in years if y - window <= z < y]; b1, bB = (fit(cells, sum(F[z][j][0] for z in back).astype(float), sum(F[z][j][1] for z in back).astype(float), kind) for j in (0, 1)); i = np.flatnonzero(test & (xs == y)); a = np.abs(line[i])
            base.append((1 - chance(b1, a, kind)).sum()); e = 1 - chance(bB, a, kind); kept.append(e.sum(1)); redrawn.append((e * W[:, i]).sum(1) if P is None else e.sum(1))
        base, kept, redrawn = np.array(base), np.stack(kept, 1), np.stack(redrawn, 1); take = lambda v: np.take_along_axis(np.broadcast_to(v, pick.shape), pick, 1).sum(1)
        seasons = 100 * take(up - kept) / take(n); games = 100 * (Wu - redrawn).sum(1) / Wn.sum(1) if P is None else seasons
        out[kind] = {'expected': float(100 * base.sum() / n.sum()), 'gap': float(100 * (up - base).sum() / n.sum()), **wider(games, seasons)}; expected[kind] = base
    out['rate'] = {'rate': float(100 * up.sum() / n.sum()), **(wider(100 * Wu.sum(1) / Wn.sum(1), 100 * take(up) / take(n)) if P is None else {})}
    out['by_season'] = [{'season': int(y), 'games': int(a), 'upsets': int(u), 'logistic': float(l), 'bell': float(b)} for y, a, u, l, b in zip(T, n, up, expected['logistic'], expected['bell'])]
    side = lambda r: 1 if r['low'] > 0 else -1 if r['high'] < 0 else 0; x, z = side(out['logistic']), side(out['bell']); out['verdict'] = 'more upsets' if x == z == 1 else 'fewer upsets' if x == z == -1 else 'no detectable difference' if x == z == 0 else 'depends on the curve'
    return out

# ---------- question 2 ----------
def results(U, G, line='spread'):
    """Joins what happened to a table of underdogs, from the underdog's side."""
    g = G.set_index('game_id').loc[U.game_id]; side = np.where(g[line] < 0, 1, -1); m = side * g.margin.to_numpy(); return U.assign(margin=m, won=(m > 0).astype(float), surprise=m + U['size'].to_numpy(), surprise_q3=side * g.q3.to_numpy() + .75 * U['size'].to_numpy(), month=(g.when - pd.Timedelta(hours=10)).dt.month.to_numpy())

def slope(C): return (np.linalg.pinv(C[..., :-1, :-1], hermitian=True) @ C[..., :-1, -1:])[..., 0, 0]
def cross(z): z = z - z.mean(-2, keepdims=True); return np.einsum('...ni,...nj->...ij', z, z)         # season constants removed

def effect(Q, x, rng, y='surprise', controls=CONTROLS, B=B):
    """How y moves with x, with season constants and the controls held fixed."""
    M = np.column_stack([np.asarray(x, float)] + [Q[k].to_numpy(float) for k in controls] + [Q[y].to_numpy(float)]); s = Q.season.to_numpy(); Z = [M[s == v] for v in np.unique(s)]; C = np.array([cross(z) for z in Z]); k = len(Z)
    seasons = slope(np.einsum('by,yij->bij', rng.multinomial(k, np.full(k, 1 / k), B).astype(float), C)); games = slope(sum(cross(z[rng.integers(0, len(z), (B, len(z)))]) for z in Z)); return {'games_used': len(Q), 'effect': float(slope(C.sum(0))), **wider(games, seasons)}

def average(v, season, rng, B=B):
    v, s = np.asarray(v, float), np.asarray(season); I = [v[s == y] for y in np.unique(s)]; n, t = np.array([len(i) for i in I]), np.array([i.sum() for i in I]); k = len(I); pick = rng.integers(0, k, (B, k))
    return {'games_used': len(v), 'average': float(v.mean()), **wider(sum(i[rng.integers(0, len(i), (B, len(i)))].sum(1) for i in I) / n.sum(), t[pick].sum(1) / n[pick].sum(1))}

def headline(Q, rng, y='surprise', B=B):
    """The plan's test: better and short-handed against worse and whole."""
    k = Q[Q.group.isin(['better and short-handed', 'worse and whole'])]; good = k.group == 'better and short-handed'; r = effect(k, good, rng, y, B=B); r.update(better=int(good.sum()), worse=int((~good).sum()), verdict='better' if r['low'] > 0 else 'worse' if r['high'] < 0 else 'no detectable difference'); return r

def run(out):
    rng = np.random.default_rng(SEED); A, A5, P = (pd.read_parquet(out / f'{n}.parquet') for n in ('games', 'games_5', 'playoffs')); G = A[A.why == 'used'].reset_index(drop=True); size = G.spread.abs(); R = {}; W = draws(G, rng)
    early = G[(G.season <= 2015) & (G.spread != 0) & (size < 12)]; R['favourites_win_in_fitting_seasons'] = float(100 * ((early.margin > 0) == (early.spread > 0)).mean())
    R['Q1'] = q1(G, W, rng, size >= 12)
    for name, w in (('Q1, curves from the last 3 seasons', 3), ('Q1, curves from all earlier seasons', 99)): R[name] = q1(G, W, rng, size >= 12, window=w)
    for name, k in (('Q1, spreads 10 to 11.5', (size >= 10) & (size < 12)), ('Q1, spreads 12 to 14.5', (size >= 12) & (size < 15)), ('Q1, spreads 15 or more', size >= 15), ('Q1, home underdogs', (G.spread <= -12) & ~G.neutral), ('Q1, away underdogs', (G.spread >= 12) & ~G.neutral)): R[name] = q1(G, W, rng, k)
    st = G.stamped.fillna(0); R['Q1, stamped lines'] = q1(G, W, rng, st.abs() >= 12, line=st); both = G[G.stamped.notna()]; R['stamped lines'] = {'games': len(both), 'same as the main spread': int((both.stamped == both.spread).sum()), 'main spread is 12 or more': int((both.spread.abs() >= 12).sum()), 'stamped is 12 or more': int((both.stamped.abs() >= 12).sum()), 'both': int(((both.spread.abs() >= 12) & (both.stamped.abs() >= 12)).sum()), 'by season': both.season.value_counts().sort_index().to_dict()}
    P = P[P.why == 'used'].reset_index(drop=True); R['Q1, playoffs'] = q1(G, W, rng, P.spread.abs() >= 12, P=P)
    U = results(c.underdogs(G), G); R['all 14 seasons, win rate'] = average(100 * U.won, U.season, rng)
    U10 = results(c.underdogs(G, 10), G)
    for name, k in (('10 or more', U10['size'] >= 10), ('12 or more', U10['size'] >= 12), ('10 or more, at home', U10.home == 1), ('12 or more, at home', (U10['size'] >= 12) & (U10.home == 1))): v = U10[k & (U10.surprise != 0)]; R[f'beat the spread, {name}'] = {**average(100 * (v.surprise > 0), v.season, rng), 'ties': int((k & (U10.surprise == 0)).sum())}
    Q, mm, mr = c.groups(U); R['Q2'] = headline(Q, rng); R['middles'] = {'missing': float(mm), 'rating': float(mr)}
    R['groups'] = {g: {'missing': float(100 * q.missing.mean()), 'rating': float(q.rating.mean()), 'above average': int((q.rating > 0).sum()), 'spread': float(q['size'].mean()), 'surprise': average(q.surprise, q.season, rng), 'wins': average(100 * q.won, q.season, rng)} for g, q in Q.groupby('group')}
    Q10 = c.groups(U10, (mm, mr))[0]
    for name, q in (('Q2, spreads 10 to 11.5', Q10[Q10['size'] < 12]), ('Q2, spreads 12 to 14.5', Q[Q['size'] < 15]), ('Q2, spreads 15 or more', Q[Q['size'] >= 15]), ('Q2, home underdogs', Q[Q.home == 1]), ('Q2, away underdogs', Q[(Q.home == 0) & (Q.neutral == 0)]), ('Q2, without April', Q[Q.month != 4])): R[name] = headline(q, rng)
    R['Q2, after three quarters'] = headline(Q[Q.surprise_q3.notna()], rng, 'surprise_q3')
    S = G[G.stamped.notna()].assign(spread=lambda d: d.stamped); R['Q2, stamped lines'] = headline(c.groups(results(c.underdogs(S), S), (mm, mr))[0], rng); g5 = A5[A5.why == 'used']; Q5, m5, r5 = c.groups(results(c.underdogs(g5), g5)); R['Q2, played in the last 5 games'] = {**headline(Q5, rng), 'middle missing': float(m5)}
    d = Q[(Q.missing >= .2) & Q.left.notna()]; R['depth, per usual step in quality'] = {**effect(d, d.left / d.left.std(), rng), 'usual step': float(d.left.std()), 'average': float(d.left.mean())}
    R['missing share alone, per 10 points'] = effect(Q, 10 * Q.missing, rng, controls=CONTROLS + ['rating'])
    return R

if __name__ == '__main__':
    folder, out = (Path(a).expanduser() for a in sys.argv[1:3])
    if sys.argv[3] == 'build': build(folder, out); print('table built. No result shown.')
    else: R = run(out); (out / 'results.json').write_text(json.dumps(R, indent=1)); print(json.dumps(R, indent=1))
