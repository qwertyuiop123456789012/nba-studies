"""Second build of the lead-collapse study. Usage: build.py test | build.py real"""
import json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SEASONS = range(2013, 2027)
SEED, N_BOOT = 20261228, 2000
CHECKS = ['half', 'mid3', 'end3']


def checkpoints(p):
    """One row per game: home and away score at each checkpoint and at the end."""
    p = p.sort_values(['game_id', 'order_index'])
    clock = p.clock_minutes * 60 + p.clock_seconds
    keep = {'half': p.qtr <= 2,
            'mid3': (p.qtr < 3) | ((p.qtr == 3) & (clock >= 360)),
            'end3': p.qtr <= 3,
            'last': p.qtr > 0}
    out = p.groupby('game_id').agg(periods=('qtr', 'max'), spread=('home_team_spread', 'first'))
    for name, mask in keep.items():
        g = p[mask].groupby('game_id')
        # tail(1), not last(): last() would skip over missing values
        t = g.tail(1).set_index('game_id')
        out[name + '_h'], out[name + '_a'] = t.home_score, t.away_score
        out[name + '_lead'] = t.home_score - t.away_score
        m = g[['home_score', 'away_score']].max()
        out[name + '_maxlead'] = m.home_score - m.away_score
    return out


def fit(y, X, season, w=None):
    """Weighted least squares with one constant per season. Returns the slopes."""
    w = np.ones(len(y)) if w is None else w
    M = np.column_stack([y, X])
    n = season.max() + 1
    tot = np.maximum(np.bincount(season, w, n), 1e-12)
    means = np.column_stack([np.bincount(season, w * c, n) / tot for c in M.T])
    M = M - means[season]
    A = M[:, 1:]
    return np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (M[:, 0] * w))


def weights_within(season, rng):
    w = np.zeros(len(season))
    for s in np.unique(season):
        i = np.flatnonzero(season == s)
        w[i] = np.bincount(rng.integers(0, len(i), len(i)), minlength=len(i))
    return w


def weights_seasons(season, rng):
    n = season.max() + 1
    return np.bincount(rng.integers(0, n, n), minlength=n)[season].astype(float)


def interval(stat, season, draw, seed):
    rng = np.random.default_rng(seed)
    b = [stat(draw(season, rng)) for _ in range(N_BOOT)]
    return [float(x) for x in np.percentile(b, [2.5, 97.5])]


def slope(d, check, draw=weights_within):
    y = d.margin.to_numpy(float)
    X = d[[check + '_lead', 'spread']].to_numpy(float)
    s = pd.factorize(d.season, sort=True)[0]
    f = lambda w=None: fit(y, X, s, w)[0]
    lo, hi = interval(f, s, draw, SEED)
    return {'value': float(f()), 'low': lo, 'high': hi}


def up20(d):
    e = d[d.half_lead.abs().between(16, 24)]
    side = np.sign(e.half_lead.to_numpy(float))
    y = side * e.margin.to_numpy(float)
    X = np.column_stack([e.half_lead.abs() - 20, side * e.spread.to_numpy(float)])
    s = pd.factorize(e.season, sort=True)[0]

    def const(w=None):
        # with season terms centred on their average, the constant is
        # average(y) minus slopes times average(X)
        return np.average(y, weights=w) - np.average(X, axis=0, weights=w) @ fit(y, X, s, w)
    lo, hi = interval(const, s, weights_within, SEED)
    return {'value': float(const()), 'low': lo, 'high': hi}, float(y.mean()), len(e)


def load():
    cols = ['game_id', 'order_index', 'qtr', 'clock_minutes', 'clock_seconds',
            'home_score', 'away_score', 'home_team_spread']
    games = []
    for y in SEASONS:
        s = pd.read_parquet(HERE / f'data/sched_{y}.parquet')
        s = s[s.season_type == 2].copy()
        for c in ['home_id', 'away_id', 'home_score', 'away_score']:
            s[c] = pd.to_numeric(s[c])
        s['season'] = y
        for c in ['home_linescores', 'away_linescores']:
            if c not in s:
                s[c] = None
        s = s[['game_id', 'season', 'type_abbreviation', 'status_type_completed', 'home_id', 'away_id',
               'home_score', 'away_score', 'home_linescores', 'away_linescores']].set_index('game_id')
        p = checkpoints(pd.read_parquet(HERE / f'data/pbp_{y}.parquet', columns=cols))
        games.append(s.join(p))
    return pd.concat(games)


def exclude(g):
    why = pd.Series('', index=g.index)
    rules = [('not completed', g.status_type_completed != True),
             ('All-Star sides', ~g.home_id.between(1, 30) | ~g.away_id.between(1, 30) | (g.type_abbreviation == 'ALLSTAR')),
             ('no play-by-play', g.periods.isna()),
             ('fewer than four periods', g.periods < 4),
             ('final score disagrees', (g.last_h != g.home_score) | (g.last_a != g.away_score)),
             ('no spread', g.spread.isna())]
    for name, bad in rules:
        why[(why == '') & bad] = name
    d = g[why == ''].copy()
    d['margin'] = d.home_score - d.away_score
    return d, why


def quarter_points(v):
    if v is None or isinstance(v, float):
        return None
    # stored as text such as "[{'value': 26.0} {'value': 21.0}]"
    q = [float(x) for x in re.findall(r"'value': ([\d.]+)", str(v))]
    return q if len(q) >= 4 else None


def made_up(b, g, check, n_season=1230, seed=1):
    """Fake play-by-play. The truth: margin = season constant + b*lead(check) + g*spread + noise."""
    rng = np.random.default_rng(seed)
    n = n_season * len(SEASONS)
    season = np.repeat(list(SEASONS), n_season)
    spread = np.round(rng.normal(2.5, 6.5, n) * 2) / 2
    true = {}
    prev = np.zeros(n)
    for c, sd in zip(CHECKS, [10, 5, 5]):
        prev = np.round(prev + 0.2 * spread + rng.normal(0, sd, n))
        true[c] = prev
    const = rng.normal(0, 1, len(SEASONS))[season - 2013]
    margin = np.round(const + b * true[check] + g * spread + rng.normal(0, 10, n))
    # (period, minutes, seconds, home margin); junk rows check nothing later leaks in
    rows = [(1, 5, 0, 0 * prev), (2, 0, 0, true['half']), (3, 11, 59, true['half'] + 3), (3, 6, 0, true['mid3']),
            (3, 5, 59, true['mid3'] - 4), (3, 0, 0, true['end3']), (4, 11, 50, true['end3'] + 2), (4, 0, 0, margin)]
    ids = np.arange(n)
    p = pd.concat([pd.DataFrame({'game_id': ids, 'order_index': k, 'qtr': q, 'clock_minutes': m, 'clock_seconds': float(sec),
                                 'home_score': 200 + lead, 'away_score': 200, 'home_team_spread': spread})
                   for k, (q, m, sec, lead) in enumerate(rows)]).sample(frac=1, random_state=2)
    d = pd.DataFrame({'season': season, 'type_abbreviation': 'STD', 'status_type_completed': True, 'home_id': 1, 'away_id': 2,
                      'home_score': 200 + margin, 'away_score': 200}, index=ids).join(checkpoints(p))
    d, why = exclude(d)
    assert (why == '').all()
    for c in CHECKS:
        assert (d[c + '_lead'].to_numpy() == true[c]).all()
    return d, const


def test():
    for b, g in [(1.0, 0.5), (0.85, 0.6)]:
        for c in CHECKS:
            d, _ = made_up(b, g, c)
            print(f'true b {b}  {c}', slope(d, c))
    print('whole seasons', slope(d, 'end3', weights_seasons))
    d, const = made_up(0.85, 0.6, 'half', n_season=20000)
    # The leader's side flips the season constant with the lead, so the truth is about 20*b
    print('up 20: truth about 17.0 ->', up20(d))
    est = [slope_only(made_up(0.85, 0.6, 'half', seed=k)[0]) for k in range(100, 160)]
    print('60 fake studies: mean b', np.mean(est), 'spread of estimates', np.std(est))


def slope_only(d):
    return fit(d.margin.to_numpy(float), d[['half_lead', 'spread']].to_numpy(float), pd.factorize(d.season)[0])[0]


def real():
    g = load()
    d, why = exclude(g)
    print('schedule rows', len(g)); print(why.replace('', 'KEPT').value_counts().to_string())
    print(pd.crosstab(d.season, 'games').T.to_string())
    print('missing checkpoint scores', d[[c + '_lead' for c in CHECKS]].isna().sum().to_dict())
    for c in CHECKS:
        x = d[d[c + '_lead'] != d[c + '_maxlead']]
        print(c, 'last row differs from highest score so far:', len(x), x.season.value_counts().sort_index().to_dict())
    print('no spread among all non-All-Star games:', int(g[(why != 'All-Star sides') & (why != 'not completed')].spread.isna().sum()))
    print(why[why == 'final score disagrees'].groupby(g.season).size().to_dict(), why[why == 'no play-by-play'].groupby(g.season).size().to_dict())
    # The plan's quarter-score check
    q = d.assign(hq=d.home_linescores.map(quarter_points), aq=d.away_linescores.map(quarter_points))
    q = q[q.hq.notna() & q.aq.notna()]
    for c, k in [('half', 2), ('end3', 3)]:
        ok = (q.hq.map(lambda v: sum(v[:k])) == q[c + '_h']) & (q.aq.map(lambda v: sum(v[:k])) == q[c + '_a'])
        print('quarter check', c, 'games', len(q), 'disagree', int((~ok).sum()), q[~ok].season.value_counts().to_dict())
    u, raw, n = up20(d)
    ans = {'games': {'value': len(d)},
           'halftime_slope': slope(d, 'half'),
           'halftime_slope_seasons': slope(d, 'half', weights_seasons),
           'mid_q3_slope': slope(d, 'mid3'),
           'end_q3_slope': slope(d, 'end3'),
           'up_20_halftime': u, 'up_20_raw': {'value': raw}}
    (HERE / 'answers.json').write_text(json.dumps(ans, indent=1))
    print(json.dumps(ans, indent=1)); print('games in up-20 set', n)
    # Side runs: how much do my choices matter? Not part of the answers.
    l = pd.read_parquet(HERE / 'data/lines.parquet').set_index('game_id').home_team_spread
    e = d.assign(spread=l.reindex(d.index).fillna(d.spread))
    print('side: lines.parquet spread where available', slope_only(e), up20(e)[0]['value'])
    e = d.assign(half_lead=d.half_maxlead)
    print('side: highest score so far', slope_only(e), up20(e)[0]['value'], up20(e)[1])
    e = d[d.type_abbreviation != 'CC']
    print('side: without Cup finals', len(e), slope_only(e))
    e = d[d.half_lead.abs().between(16, 24)]
    s = np.sign(e.half_lead); X = np.column_stack([e.half_lead.abs() - 20, s * e.spread]).astype(float)
    Z = pd.get_dummies(e.season).to_numpy(float); co = np.linalg.lstsq(np.column_stack([X, Z]), (s * e.margin).to_numpy(float), rcond=None)[0]
    print('side: up 20 with every season counted equally', co[2:].mean())


if __name__ == '__main__':
    {'test': test, 'real': real}[sys.argv[1]]()
