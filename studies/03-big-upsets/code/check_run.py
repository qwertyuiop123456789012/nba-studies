"""Study 03: the headline numbers a second way. Run: python check_run.py <data> <out> raw | seeds
raw: from the raw files, sharing no code with count.py or analyse.py. Question 2's groups are read from count.py's file, not rebuilt.
seeds: the main intervals again with other random redraws. A check on the redraws, not a new result."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm
folder, out = (Path(x).expanduser() for x in sys.argv[1:3])

def season(y):
    s = pd.read_parquet(folder / f'sched_{y}.parquet', columns=['game_id', 'season_type', 'status_type_completed', 'home_id', 'away_id', 'home_score', 'away_score', 'neutral_site']).query('season_type == 2').drop_duplicates('game_id'); s = s[s.status_type_completed.astype(bool)]
    for k in ('game_id', 'home_id', 'away_id', 'home_score', 'away_score'): s[k] = s[k].astype(int)
    s = s[(s.home_id <= 30) & (s.away_id <= 30) & ~s.game_id.isin([401607495, 401734908, 401809839])]                    # the three NBA Cup finals, by number
    p = pd.read_parquet(folder / f'pbp_{y}.parquet', columns=['game_id', 'period_number', 'home_score', 'away_score', 'home_team_spread', 'order_index']).sort_values('order_index'); p['game_id'] = p.game_id.astype(int); rows = []
    for g, d in p.groupby('game_id'): rows.append((g, {1, 2, 3, 4} <= set(d.period_number), d.home_score.max(), d.away_score.max(), d.home_team_spread.dropna().iloc[0] if d.home_team_spread.notna().any() else np.nan))
    m = s.merge(pd.DataFrame(rows, columns=['game_id', 'full', 'h', 'a', 'line']), on='game_id'); m = m[m.full & (m.h == m.home_score) & (m.a == m.away_score) & m.line.notna()]; return m.assign(season=y, margin=m.home_score - m.away_score)

def raw():
    with ProcessPoolExecutor(4) as ex: G = pd.concat(ex.map(season, range(2013, 2027)), ignore_index=True)
    G['s'] = G.line.abs(); G['fav'] = np.where(G.line > 0, G.margin > 0, G.margin < 0); R = json.loads((out / 'results.json').read_text()); T = G[(G.season >= 2016) & (G.s >= 12)]; print('games', len(G), '| tested', len(T), '| upsets', int((~T.fav.astype(bool)).sum()), f'| {100*(1-T.fav.mean()):.2f}%, first way {R["Q1"]["rate"]["rate"]:.2f}%')
    for kind, F, f in (('logistic', lambda z: 1 / (1 + np.exp(-z)), None), ('bell', norm.cdf, norm.pdf)):
        e = 0
        for y in range(2016, 2027):
            d = G[(G.season < y) & (G.season >= y - 5) & (G.s < 12) & (G.s > 0)]; x, w = d.s.to_numpy(), d.fav.to_numpy(float)
            score = (lambda b: ((w - F(b * x)) * x).sum()) if f is None else (lambda b: ((w - F(b * x)) * x * f(b * x) / (F(b * x) * (1 - F(b * x)))).sum())
            b = brentq(score, .01, .5); e += (1 - F(b * T[T.season == y].s)).sum()
        print(f'question 1, {kind}: gap {100*((1-T.fav.mean()) - e/len(T)):+.3f}, first way {R["Q1"][kind]["gap"]:+.3f}')
    Q = pd.read_parquet(out / 'q2_groups.parquet').merge(G[['game_id', 'margin', 'line']], on='game_id'); Q['y'] = np.where(Q.line < 0, Q.margin, -Q.margin) + Q.line.abs(); k = Q[Q.group.isin(['better and short-handed', 'worse and whole'])]
    X = pd.concat([(k.group == 'better and short-handed').astype(float), k.line.abs(), k.home, k.fav_missing, pd.get_dummies(k.season).astype(float)], axis=1).to_numpy(float); print(f'question 2: {np.linalg.lstsq(X, k.y, rcond=None)[0][0]:+.3f}, first way {R["Q2"]["effect"]:+.3f}')
    for g, v in Q.groupby('group').y.mean().items(): print('  ', g, f'{v:+.2f}, first way {R["groups"][g]["surprise"]["average"]:+.2f}')
    c12 = G[(G.s >= 12)]; y = np.where(c12.line < 0, c12.margin, -c12.margin) + c12.s; print(f'beat the spread at 12 or more: {100*(y[y != 0] > 0).mean():.2f}%, first way {R["beat the spread, 12 or more"]["average"]:.2f}%')

def seed(k):
    import analyse as a, count as c
    A = pd.read_parquet(out / 'games.parquet'); G = A[A.why == 'used'].reset_index(drop=True); g = np.random.default_rng(k); r = a.q1(G, a.draws(G, g), g, G.spread.abs() >= 12); q = a.headline(c.groups(a.results(c.underdogs(G), G))[0], g); return [r['logistic']['low'], r['logistic']['high'], r['bell']['low'], r['bell']['high'], q['low'], q['high']]

if __name__ == '__main__':
    if sys.argv[3] == 'raw': raw()
    else:
        with ProcessPoolExecutor(3) as ex: S = np.array(list(ex.map(seed, range(1, 16))))
        print('15 other sets of 2,000 redraws, middle of the limits (smallest to largest)')
        for i, n in enumerate(('logistic, low', 'logistic, high', 'bell, low', 'bell, high', 'question 2, low', 'question 2, high')): print(f'{n}: {np.median(S[:, i]):+.2f} ({S[:, i].min():+.2f} to {S[:, i].max():+.2f})')
        print('bell curve range excludes zero in', int((S[:, 3] < 0).sum()), 'of 15')
